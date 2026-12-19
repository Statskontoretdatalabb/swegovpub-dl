"""Compare the published catalogue with independent discovery paths."""

import asyncio
import json
import sys
from pathlib import Path

from scrapy import signals
from scrapy.crawler import AsyncCrawlerRunner

from swegovpub_dl.discovery import SETTINGS
from swegovpub_dl.sources.barnombudsmannen.audit import DocumentAudit, path_key
from swegovpub_dl.sources.revisorsinspektionen.audit import SectionAudit


async def audit(spider, **kwargs):
    runner = AsyncCrawlerRunner(SETTINGS)
    crawler = runner.create_crawler(spider)
    candidates = []

    def collect(item):
        candidates.append(item["candidate"])

    crawler.signals.connect(collect, signal=signals.item_scraped)
    await runner.crawl(crawler, **kwargs)
    if not getattr(crawler.spider, "finished", False) or crawler.stats.get_value(
        "spider_exceptions/count"
    ):
        raise ValueError(f"Incomplete audit for {spider.name}")
    print(f"{spider.name} found {len(candidates)} candidates for review")
    for url in candidates:
        print(url)


async def main(snapshot):
    rows = json.loads(snapshot.read_text(encoding="utf-8"))
    known = {path_key(f["url"]) for row in rows for f in row["resources"]}
    await asyncio.gather(audit(DocumentAudit, known=known), audit(SectionAudit))


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1])))
