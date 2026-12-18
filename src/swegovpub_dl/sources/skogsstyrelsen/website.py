"""Reports listed directly on Skogsstyrelsen's publications page."""

import re
from collections.abc import Iterator
from hashlib import sha256
from typing import ClassVar
from urllib.parse import urldefrag, urlsplit

import scrapy
from scrapy.http import HtmlResponse

from ...models import Publication, Resource
from .series import NUMBER, series_order

LISTING = "https://www.skogsstyrelsen.se/om-oss/rapporter-bocker-och-broschyrer/"
SERIES = re.compile(rf"^((?:Rapport|Meddelande) {NUMBER})\.?\s+", re.IGNORECASE)
SUFFIX = re.compile(r"(?:\.\s*pdf)?(?:\s+-\s+([\d.,]+\s*[KMG]B))?$", re.IGNORECASE)


def parse_listing(response: HtmlResponse) -> Iterator[Publication]:
    yield from sorted(_entries(response), key=series_order)


def _entries(response: HtmlResponse) -> Iterator[Publication]:
    for link in response.css("main ul.file-list a[href]"):
        url, _ = urldefrag(response.urljoin(link.attrib["href"]))
        if not urlsplit(url).path.lower().endswith(".pdf"):
            continue

        label = link.xpath("normalize-space(.)").get()
        suffix = SUFFIX.search(label)
        text = label[: suffix.start()].strip()
        match = SERIES.match(text)
        title = text[match.end() :] if match else text
        if not title:
            raise ValueError(f"Missing report title for {url}")

        # Translations share a report number and all entries share a landing page.
        key = sha256(url.encode()).hexdigest()
        yield Publication(
            id=f"skogsstyrelsen:{key}",
            source="skogsstyrelsen",
            title=title,
            context_url=response.url,
            resources=(Resource(url=url, label=label, reported_size=suffix[1]),),
            publisher="Skogsstyrelsen",
            identifier=match[1] if match else None,
            issued=match[2] if match else None,
            language="en" if title.endswith(("(EN)", "English summary")) else None,
        )


class WebsiteSpider(scrapy.Spider):
    name = "skogsstyrelsen.website"
    custom_settings: ClassVar = {"DOWNLOAD_TIMEOUT": 10}
    allowed_domains = ("skogsstyrelsen.se",)
    start_urls = (LISTING,)

    def parse(self, response: HtmlResponse) -> Iterator[Publication]:
        yield from parse_listing(response)

    @staticmethod
    def check(records: list[Publication]) -> None:
        # Guard against a partial listing and accidental merging of translations.
        pair = [r for r in records if r.identifier == "Rapport 2023-10"]
        if len(pair) < 2 or not any(r.language == "en" for r in pair):
            raise ValueError("Expected both editions of Rapport 2023-10")
        if not any(r.issued == "2017" for r in records):
            raise ValueError("Older reports (2017) missing from the listing")
