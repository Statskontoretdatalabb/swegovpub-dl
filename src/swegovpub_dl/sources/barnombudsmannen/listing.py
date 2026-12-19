"""Use the listing for membership and order, the sitemap for change detection."""

import re
from collections import defaultdict
from dataclasses import replace
from datetime import datetime
from urllib.parse import parse_qs, urlsplit

import scrapy

from .._pdf import text


class Listing(scrapy.Spider):
    allowed_domains = ("barnombudsmannen.se",)
    list_class: str
    incremental = True
    cache_version = "1"

    def parse(self, response, page=1):
        summary = text(response, ".pagination__summary")
        match = re.fullmatch(r"Visar sida (\d+) av (\d+)", summary)
        count = text(response, f".{self.list_class}__head__count")
        total = re.fullmatch(r"Antal: (\d+)", count)
        if not match or not total or int(match[1]) != page:
            raise ValueError(f"Unexpected pagination: {summary}, {count}")
        if page == 1:
            self.last = int(match[2])
            self.expected = int(total[1])
            self.pages = {}
        if int(match[2]) != self.last or int(total[1]) != self.expected:
            raise ValueError("Listing changed during discovery")
        rows = response.css(f".{self.list_class}__results > li")
        if not rows:
            raise ValueError("Missing listing rows")
        for row in rows:
            href = row.css(f".{self.list_class}__results__item__content__link::attr(href)").get()
            if not href:
                raise ValueError("Missing detail link")
            url = response.urljoin(href)
            if url in self.pages:
                raise ValueError(f"Repeated page {url}")
            self.pages[url] = None
        if page < self.last:
            for href in response.css("main a[href]::attr(href)").getall():
                if parse_qs(urlsplit(href).query).get("pageindex") == [str(page + 1)]:
                    yield response.follow(href, cb_kwargs={"page": page + 1})
                    return
            raise ValueError("Missing next listing page")
        if len(self.pages) != self.expected:
            raise ValueError("Incomplete listing")
        yield response.follow("/sitemap.xml", self.sitemap)

    def sitemap(self, response):
        entries = response.xpath('//*[local-name()="url"]')
        if not entries:
            raise ValueError("Missing sitemap entries")
        stamps = {}
        for entry in entries:
            url = entry.xpath('./*[local-name()="loc"]/text()').get()
            stamp = entry.xpath('./*[local-name()="lastmod"]/text()').get()
            if url in self.pages and stamp:
                datetime.fromisoformat(stamp)
                stamps[url] = stamp

        previous = defaultdict(list)
        for item in getattr(self, "previous", ()):
            previous[item.context_url].append(item)
        self.empty_pages = getattr(self, "empty_pages", {})
        old_empty = self.empty_pages.copy()
        self.empty_pages.clear()
        requests = []
        for url in self.pages:
            stamp = stamps.get(url)
            rows = previous[url]
            if stamp and not rows and old_empty.get(url) == f"{self.cache_version}:{stamp}":
                self.pages[url] = []
                self.empty_pages[url] = old_empty[url]
            elif (
                stamp
                and rows
                and all(
                    r.raw_source_metadata.get("lastmod") == stamp
                    and r.raw_source_metadata.get("parser") == self.cache_version
                    and r.raw_source_metadata.get("page_records") == str(len(rows))
                    for r in rows
                )
            ):
                self.pages[url] = rows
            else:
                requests.append(
                    scrapy.Request(url, self.detail, cb_kwargs={"url": url, "stamp": stamp})
                )
        if requests:
            yield from requests
        else:
            yield from self.complete()

    def detail(self, response, url, stamp):
        rows = list(self.extract(response))
        if not rows and stamp:
            self.empty_pages[url] = f"{self.cache_version}:{stamp}"
        self.pages[url] = [
            replace(
                row,
                raw_source_metadata={
                    **row.raw_source_metadata,
                    "parser": self.cache_version,
                    "page_records": str(len(rows)),
                    **({"lastmod": stamp} if stamp else {}),
                },
            )
            for row in rows
        ]
        yield from self.complete()

    def complete(self):
        if all(rows is not None for rows in self.pages.values()):
            for rows in self.pages.values():
                yield from rows
