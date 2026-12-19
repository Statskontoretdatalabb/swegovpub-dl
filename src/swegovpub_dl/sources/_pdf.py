"""Helpers for ordered lists of direct PDF links."""

import re
from collections.abc import Iterator
from datetime import UTC, datetime
from hashlib import sha256
from urllib.parse import urldefrag, urlsplit

import scrapy
from scrapy.http import HtmlResponse
from scrapy.selector import Selector

from ..models import Publication, Resource


def text(node: Selector, selector: str | None = None) -> str:
    selected = node.css(selector) if selector else node
    return " ".join(selected.xpath("string(.)").get(default="").split())


def pdf_url(response: HtmlResponse, link: Selector) -> str | None:
    url, _ = urldefrag(response.urljoin(link.attrib["href"]))
    return url if urlsplit(url).path.lower().endswith(".pdf") else None


def file_size(label: str) -> str | None:
    match = re.search(r"\b\d+(?:[.,]\d+)?\s*[kmg]b\b", label, re.IGNORECASE)
    return match[0] if match else None


class PdfListSpider(scrapy.Spider):
    links: str
    minimum: int
    markers: tuple[str, ...] = ()
    publisher: str | None = None

    def parse(self, response: HtmlResponse) -> Iterator[Publication]:
        for link in response.css(self.links):
            if url := pdf_url(response, link):
                yield self.record(response, link, url)

    def record(self, response, link, url):
        return self.publication(response, url, text(link))

    def publication(self, response, url, title, *, key=None, label=None, size=None, **metadata):
        if not title:
            raise ValueError(f"Missing title for {url}")
        source, collection = self.name.split(".")
        key = key or sha256(url.encode()).hexdigest()
        return Publication(
            id=f"{source}:{collection}:{key}",
            source=source,
            collection=collection,
            title=title,
            context_url=response.url,
            publisher=self.publisher,
            resources=(Resource(url, label or title, reported_size=size),),
            **metadata,
        )

    @classmethod
    def check(cls, records: list[Publication]) -> None:
        if len(records) < cls.minimum:
            raise ValueError(f"Too few publications in {cls.name}")
        for marker in cls.markers:
            if not any(marker.casefold() in r.title.casefold() for r in records):
                raise ValueError(f"Missing {marker} in {cls.name}")


def sitevision_modified(url: str) -> str | None:
    """The file version in a Sitevision download path is Unix milliseconds."""
    match = re.match(r"/download/[^/]+/(\d{13})/", urlsplit(url).path)
    if match:
        return datetime.fromtimestamp(int(match[1]) // 1000, UTC).isoformat()
    return None


class SitevisionSpider(PdfListSpider):
    include_file_timestamp = False

    def record(self, response, link, url):
        label = " ".join(" ".join(link.xpath("./text()").getall()).split())
        match = re.match(r"/download/([^/]+)/", urlsplit(url).path)
        return self.publication(
            response,
            url,
            label,
            key=match[1] if match else None,
            size=file_size(text(link, ".env-assistive-text")),
            raw_source_metadata={"file_modified": stamp}
            if self.include_file_timestamp and (stamp := sitevision_modified(url))
            else {},
        )
