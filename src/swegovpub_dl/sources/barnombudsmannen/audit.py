"""Flag additional document-search results without publishing unclassified files."""

import re
from urllib.parse import parse_qs, unquote, urlsplit

import scrapy

from .._pdf import pdf_url, text


def path_key(url):
    return unquote(urlsplit(url).path).casefold()


class DocumentAudit(scrapy.Spider):
    name = "barnombudsmannen.audit"
    allowed_domains = ("barnombudsmannen.se",)
    start_urls = ("https://www.barnombudsmannen.se/sok/?q=*&c=Dokument",)

    def parse(self, response, page=1):
        total = re.search(r"gav (\d+) träff", text(response, ".search-result__summary"))
        links = response.css("a.search-result__results__item__link[href]")
        if not total or not links:
            raise ValueError("Missing document search results")
        if page == 1:
            self.count = int(total[1])
            self.seen = set()
        if int(total[1]) != self.count:
            raise ValueError("Search count changed")
        for link in links:
            href = response.urljoin(link.attrib["href"])
            if href in self.seen:
                raise ValueError(f"Repeated document {href}")
            self.seen.add(href)
            if url := pdf_url(response, link):
                path = path_key(url)
                if (
                    path.startswith("/globalassets/dokument/publikationer/")
                    and path not in self.known
                ):
                    yield {"candidate": url}
        if len(self.seen) == self.count:
            self.finished = True
            return
        for href in response.css("main a[href]::attr(href)").getall():
            if parse_qs(urlsplit(href).query).get("pageindex") == [str(page + 1)]:
                yield response.follow(href, cb_kwargs={"page": page + 1})
                return
        raise ValueError("Incomplete document search")
