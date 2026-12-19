import json
import re
from pathlib import PurePosixPath
from urllib.parse import urlencode, urlsplit

import scrapy

from ...models import Publication, Resource
from .._dates import publication_date
from .._pdf import pdf_url, text

BASE = "https://www.iaf.se/granskning/rapporter/"


def total(response):
    return json.loads(response.css(".responseData::text").get())["totalMatching"]


def report(response, item):
    badge = text(item, ".c-calendarlist__badge")
    number = re.match(r"(\d{4})[:.](\d+)\b", badge)
    if not number:
        raise ValueError(f"Unrecognised report number {badge!r}")
    key = f"{number[1]}:{int(number[2]):02}"
    revision = re.search(r"Reviderad (?:i )?(.+)$", badge)
    resources = []
    for link in item.css(".report-files a[href]"):
        url = pdf_url(response, link)
        if not url:
            # Six 2016 reports are served as application/pdf without an extension.
            href = response.urljoin(link.attrib["href"])
            path = urlsplit(href).path
            if not (
                key.startswith("2016:")
                and "/rapporter/2015-2016/" in path
                and not PurePosixPath(path).suffix
            ):
                continue
            url = href
        resources.append(Resource(url, text(link)))
    if not resources:
        raise ValueError(f"No report PDF for {badge}")
    return Publication(
        id=f"iaf:reports:{key}",
        source="iaf",
        collection="reports",
        title=text(item, "h3"),
        identifier=key,
        context_url=response.urljoin(item.css("h3 a::attr(href)").get()),
        issued=item.css("time::attr(datetime)").get(),
        resources=tuple(resources),
        modified=publication_date(revision[1]) if revision else None,
        publisher="Inspektionen för arbetslöshetsförsäkringen",
        raw_source_metadata={"badge": badge} if badge != key else {},
    )


class Reports(scrapy.Spider):
    name = "iaf.reports"
    start_urls = (BASE,)
    allowed_domains = ("iaf.se",)

    def parse(self, response):
        # Unfiltered pagination can skip one of two reports issued on the same day.
        self.expected = total(response)
        self.records = {}
        self.years = iter(
            y
            for y in response.css('select[name="Criteria.Year"] option::attr(value)').getall()
            if y.isdecimal()
        )
        yield from self.next_year()

    def next_year(self):
        year = next(self.years, None)
        if year is None:
            if len(self.records) != self.expected:
                raise ValueError(f"Expected {self.expected} reports, got {len(self.records)}")
            yield from self.records.values()
            return
        query = urlencode({"Criteria.Year": year, "Criteria.SortOrder": "PublishDate"})
        yield scrapy.Request(f"{BASE}?{query}", callback=self.parse_year)

    def parse_year(self, response, page=1, seen=0, expected=None):
        count = total(response)
        current = response.css('ul.pagination a[aria-current="page"]::text').get(default="1")
        if int(current) != page or (expected is not None and count != expected):
            raise ValueError("Unexpected IAF page or result count")
        items = response.css(".c-calendarlist__item")
        if not items:
            raise ValueError("Empty IAF page")
        for item in items:
            record = report(response, item)
            if record.id in self.records:
                raise ValueError(f"Repeated report {record.id}")
            self.records[record.id] = record
        seen += len(items)
        href = response.css('ul.pagination a[aria-label="Nästa sida"]::attr(href)').get()
        if seen < count and href:
            yield response.follow(
                href,
                self.parse_year,
                cb_kwargs={"page": page + 1, "seen": seen, "expected": count},
                dont_filter=True,
            )
        elif seen != count or href:
            raise ValueError("Incomplete IAF pagination")
        else:
            yield from self.next_year()

    @staticmethod
    def check(records):
        if len(records) < 180 or not any(r.identifier == "2015:01" for r in records):
            raise ValueError("Incomplete IAF archive")


COLLECTIONS = {"reports": Reports}
