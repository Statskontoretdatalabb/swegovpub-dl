import re
from urllib.parse import parse_qs, urlsplit

import scrapy

from ...models import Publication, Resource
from .._pdf import PdfListSpider, file_size, pdf_url, text

BASE = "https://www.barnombudsmannen.se/om-oss/"


class Accounts(PdfListSpider):
    name = "barnombudsmannen.accounts"
    publisher = "Barnombudsmannen"
    start_urls = (BASE + "sa-har-styrs-verksamheten/arsredovisningar-och-budgetunderlag/",)
    links = "main p a[href]"
    minimum = 12
    markers = ("Årsredovisning 2018", "budgetunderlag 2020")


class AnnualReports(scrapy.Spider):
    name = "barnombudsmannen.annual-reports"
    allowed_domains = ("barnombudsmannen.se",)
    start_urls = (BASE + "vart-uppdrag/arsrapporter/",)

    def parse(self, response, page=1, last=None):
        summary = text(response, ".pagination__summary")
        match = re.fullmatch(r"Visar sida (\d+) av (\d+)", summary)
        if not match or int(match[1]) != page or (last and int(match[2]) != last):
            raise ValueError(f"Unexpected pagination: {summary}")
        last = int(match[2])
        if page == 1:
            self.urls = {}
        rows = response.css(".publication-list__results > li")
        if not rows:
            raise ValueError("Missing annual reports")
        for row in rows:
            url = response.urljoin(
                row.css(".publication-list__results__item__content__link::attr(href)").get()
            )
            if url in self.urls:
                raise ValueError(f"Repeated report {url}")
            self.urls[url] = None
        if page < last:
            for href in response.css("main a[href]::attr(href)").getall():
                if parse_qs(urlsplit(href).query).get("pageindex") == [str(page + 1)]:
                    yield response.follow(href, cb_kwargs={"page": page + 1, "last": last})
                    return
            raise ValueError("Missing next annual reports page")
        for url in self.urls:
            yield scrapy.Request(url, self.detail, cb_kwargs={"url": url})

    def detail(self, response, url):
        year = text(response, ".publication-page__content__category__label")
        if not re.fullmatch(r"\d{4}", year):
            raise ValueError(f"Missing report year for {url}")
        primary = response.css("main a.download[href]")
        if not primary or not pdf_url(response, primary[0]):
            raise ValueError(f"Missing annual report for {url}")
        resources = []
        attachments = response.css("main .info-box__inner__link__list__item__element[href]")
        for link in [*primary, *attachments]:
            if pdf := pdf_url(response, link):
                label = text(link)
                resources.append(Resource(pdf, label, reported_size=file_size(label)))
        self.urls[url] = Publication(
            id=f"barnombudsmannen:annual-reports:{year}",
            source="barnombudsmannen",
            collection="annual-reports",
            title=text(response, "main h1"),
            context_url=response.url,
            issued=year,
            publisher="Barnombudsmannen",
            description=text(response, ".preamble") or None,
            resources=tuple(resources),
        )
        # Requests can complete out of order. Emit only a complete, ordered listing.
        if all(self.urls.values()):
            yield from self.urls.values()

    @staticmethod
    def check(records):
        if len(records) < 15 or not any(r.issued == "2010" for r in records):
            raise ValueError("Incomplete annual reports archive")


COLLECTIONS = {"annual-reports": AnnualReports, "accounts": Accounts}
