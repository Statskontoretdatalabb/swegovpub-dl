"""Watch the publications section for newly added subsections."""

from urllib.parse import urlsplit

import scrapy

from . import BASE, COLLECTIONS

OTHER_SECTIONS = {
    "nyheter",
    "vanliga-fragor-och-svar",
    "remissyttranden",
    "manadsstatistik",
    "marknadsandel-for-revision-av-foretag-av-allmant-intresse",
    "oppna-data",
    "internationellt",
    "information-med-anledning-av-coronaviruset-covid-19",
    "utbildningsplan",
    "yttranden",
}


class SectionAudit(scrapy.Spider):
    name = "revisorsinspektionen.audit"
    allowed_domains = ("revisorsinspektionen.se",)
    start_urls = ("https://www.revisorsinspektionen.se/sitemap.xml",)

    def parse(self, response):
        known = {cls.start_urls[0] for cls in COLLECTIONS.values()}
        sections = {
            url
            for url in response.xpath('//*[local-name()="loc"]/text()').getall()
            if url.startswith(BASE) and len(urlsplit(url).path.strip("/").split("/")) == 2
        }
        if not known <= sections:
            raise ValueError(f"Missing publication sections: {sorted(known - sections)}")
        for url in sorted(sections - known):
            if url.removeprefix(BASE).strip("/") not in OTHER_SECTIONS:
                yield {"candidate": url}
        self.finished = True
