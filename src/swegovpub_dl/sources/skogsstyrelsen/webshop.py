"""Read the public Abicart catalogue, including publications listed outside Rapporter."""

import re
from collections.abc import Iterator
from urllib.parse import urlsplit

import scrapy
from scrapy.http import JsonRequest, TextResponse
from w3lib.html import remove_tags, replace_entities

from ...models import Publication, Resource
from .series import NUMBER, series_order

API = "https://shop.skogsstyrelsen.se/backend/jsonrpc/v1?webshop=9098&auth=&session=&language=sv"
FIELDS = {
    "uid": True,
    "name": "sv",
    "url": "sv",
    "articleNumber": True,
    "attachments": True,
    "description": "sv",
    "introductionText": "sv",
}
# Some older entries end in the series number, including lettered subreports.
SERIES = re.compile(rf"\b(?:Rappp?ort|Meddelande)\s+{NUMBER}\b", re.IGNORECASE)


def clean(value: str) -> str:
    return " ".join(replace_entities(remove_tags(value)).split())


def parse_article(article: dict) -> Publication | None:
    files = {}
    for attachment in article["attachments"]:
        url = attachment["url"]
        if urlsplit(url).path.lower().endswith(".pdf"):
            files.setdefault(url, Resource(url, attachment.get("title", {}).get("sv") or None))
    if not files:
        return None

    label = clean(article["name"]["sv"])
    match = SERIES.search(label)
    title = label
    if match and match.start() == 0:
        # A few 2009 articles repeat the same series number at both ends.
        title = label[match.end() :].removesuffix(" " + match[0]).strip(" .,–-") or label
    elif match and not label[match.end() :].strip(" ."):
        title = label[: match.start()].rstrip(" .,–-") or label

    description = clean(article["description"].get("sv", ""))
    intro = clean(article["introductionText"].get("sv", ""))
    pages = re.search(r"\b(\d+)\s+sidor\b", description, re.IGNORECASE)
    return Publication(
        id=f"skogsstyrelsen:9098:{article['uid']}",
        source="skogsstyrelsen",
        collection="webshop",
        title=title,
        identifier=match[0] if match else None,
        issued=match[1] if match else None,
        article_number=article.get("articleNumber") or None,
        context_url=article["url"]["sv"],
        resources=tuple(files.values()),
        description=description or intro or None,
        pages=int(pages[1]) if pages else None,
        raw_source_metadata={"name": label, **({"introduction": intro} if intro else {})},
    )


class WebshopSpider(scrapy.Spider):
    name = "skogsstyrelsen.webshop"
    allowed_domains = ("shop.skogsstyrelsen.se",)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.seen: set[int] = set()
        self.total: int | None = None
        self.records: list[Publication] = []

    async def start(self):
        yield self.request_page()

    def request_page(self) -> JsonRequest:
        options = {"sort": "created", "descending": True, "limit": 500, "offset": len(self.seen)}
        batch = [
            {"jsonrpc": "2.0", "id": 1, "method": "Article.count", "params": [{}]},
            {"jsonrpc": "2.0", "id": 2, "method": "Article.list", "params": [FIELDS, options]},
        ]
        # This shop disallows /backend/ generally. Only query its public read API.
        return JsonRequest(
            API, data=batch, meta={"dont_obey_robotstxt": True, "dont_redirect": True}
        )

    def parse(self, response: TextResponse) -> Iterator[Publication | JsonRequest]:
        batch = response.json()
        if not isinstance(batch, list) or len(batch) != 2 or any("error" in r for r in batch):
            raise ValueError("Invalid Abicart count/list response")
        results = {r["id"]: r["result"] for r in batch}
        total, articles = results[1], results[2]
        if self.total is not None and total != self.total:
            raise ValueError("Article count changed during discovery")
        self.total = total
        if not articles:
            raise ValueError("Empty Abicart page before expected count")
        for article in articles:
            uid = article["uid"]
            if not isinstance(uid, int) or uid in self.seen:
                raise ValueError(f"Invalid or repeated Abicart UID: {uid}")
            self.seen.add(uid)
            if record := parse_article(article):
                self.records.append(record)

        if len(self.seen) > total:
            raise ValueError("Abicart returned more articles than advertised")
        if len(self.seen) < total:
            yield self.request_page()
        else:
            yield from sorted(self.records, key=series_order)

    @staticmethod
    def check(records: list[Publication]) -> None:
        by_id = {r.id: r for r in records}
        bilingual = by_id.get("skogsstyrelsen:9098:4645978")
        if not bilingual or len(bilingual.resources) < 2:
            raise ValueError("Expected both attachments for Meddelande 2008:2")
        if "skogsstyrelsen:9098:4646069" not in by_id:
            raise ValueError("Missing cross-listed Rapport 2002:10")
