"""Decisions ordered by docket number to prevent repeated hits on relevance ties."""

import re
from math import ceil
from typing import ClassVar

from w3lib.url import add_or_replace_parameter

from .._pdf import PdfListSpider, pdf_url, text


class Praxis(PdfListSpider):
    name = "revisorsinspektionen.praxis"
    allowed_domains = ("revisorsinspektionen.se",)
    start_urls = ("https://www.revisorsinspektionen.se/praxissok/?q=&submit=%20alphabetic&filter=",)
    minimum = 1500
    custom_settings: ClassVar = {"AUTOTHROTTLE_TARGET_CONCURRENCY": 2}

    def parse(self, response, page=1):
        total = re.search(r"([\d ]+) träff", text(response, "p.searchresult__text"))
        # The pager sometimes advances its visible range before the current page.
        current = text(response, "nav.paging .active")
        hits = response.css(".searchresult__hit")
        if not total or not hits or (current and current != str(page)):
            raise ValueError(f"Unexpected Praxissök page {page}")
        count = int(total[1].replace(" ", ""))
        if page == 1:
            self.expected = count
            self.pages = {}
            self.last = ceil(count / len(hits))
            if self.last > 1:
                href = response.css('nav.paging a[href$="p=2"]::attr(href)').get()
                if not href:
                    raise ValueError("Missing next decision page")
                for n in range(2, self.last + 1):
                    yield response.follow(
                        add_or_replace_parameter(href, "p", str(n)),
                        self.parse,
                        cb_kwargs={"page": n},
                    )
        if count != self.expected or page in self.pages:
            raise ValueError("Repeated page or changed Praxissök count")
        rows = []
        for hit in hits:
            link = hit.css("h2 a[href]")[0]
            url = pdf_url(response, link)
            if not url:
                raise ValueError("Missing decision PDF")
            title = text(link)
            rows.append(
                self.publication(
                    response,
                    url,
                    title,
                    identifier=title,
                    issued=hit.css("time::attr(datetime)").get(),
                )
            )
        self.pages[page] = rows
        if len(self.pages) == self.last:
            records = [r for n in sorted(self.pages) for r in self.pages[n]]
            if len(records) != count or len({r.id for r in records}) != count:
                raise ValueError("Incomplete or repeated Praxissök decisions")
            yield from sorted(records, key=lambda r: r.issued or "", reverse=True)
