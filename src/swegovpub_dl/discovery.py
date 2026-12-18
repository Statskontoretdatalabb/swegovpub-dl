"""Shared discovery and validation for the CLI and the asyncio API."""

from urllib.parse import urlsplit

from scrapy import signals
from scrapy.crawler import AsyncCrawlerRunner

from .models import Publication
from .sources import SOURCES

SETTINGS = {
    "DOWNLOAD_VERIFY_CERTIFICATES": True,
    "TWISTED_REACTOR_ENABLED": False,
    "REMOTE_CONTROL_ENABLED": False,
    "TELNETCONSOLE_ENABLED": False,
    "ROBOTSTXT_OBEY": True,
    "USER_AGENT": "swegovpub-dl/0.1 (Swedish public sector publication discovery)",
    "CONCURRENT_REQUESTS_PER_DOMAIN": 2,
    "DOWNLOAD_DELAY": 1,
    "DOWNLOAD_TIMEOUT": 30,
    "AUTOTHROTTLE_ENABLED": True,
    "AUTOTHROTTLE_START_DELAY": 1,
}


def checked_records(
    source: str, items: list[Publication], collection: str = "website"
) -> list[Publication]:
    """Refuse empty, invalid or conflicting snapshots before replacing any file."""
    if not items:
        raise ValueError(f"{source} returned no publications")
    unique = {}
    for item in items:
        if (
            item.source != source
            or item.collection != collection
            or not item.id
            or not item.title.strip()
            or not item.resources
        ):
            raise ValueError(f"Invalid publication from {source}: {item.id}")
        for url in [item.context_url, *(resource.url for resource in item.resources)]:
            parts = urlsplit(url)
            if parts.scheme not in {"http", "https"} or not parts.hostname:
                raise ValueError(f"Invalid URL for {item.id}: {url}")
        if unique.setdefault(item.id, item) != item:
            raise ValueError(f"Conflicting records for {item.id}")
    records = sorted(unique.values(), key=lambda item: item.id)
    SOURCES[source][collection].check(records)
    return records


async def _crawl(source: str, collection: str) -> list[Publication]:
    """Reuse the caller's event loop without installing a process-wide reactor."""
    runner = AsyncCrawlerRunner(SETTINGS)
    crawler = runner.create_crawler(SOURCES[source][collection])
    items: list[Publication] = []

    def collect(item):
        items.append(item)

    crawler.signals.connect(collect, signal=signals.item_scraped)
    await runner.crawl(crawler)

    stats = crawler.stats.get_stats()
    requests = stats.get("downloader/request_count", 0)
    timeouts = stats.get("downloader/exception_type_count/scrapy.exceptions.DownloadTimeoutError")
    if requests and timeouts == requests and not items and not stats.get("spider_exceptions/count"):
        raise TimeoutError(f"All {requests} requests to {source}/{collection} timed out")
    if stats.get("finish_reason") != "finished" or any(
        stats.get(key)
        for key in (
            "finish_reason_error",
            "retry/max_reached",
            "spider_exceptions/count",
            "httperror/response_ignored_count",
        )
    ):
        raise ValueError(f"{source} crawl incomplete. Check the request and parser errors.")
    return checked_records(source, items, collection)


async def discover(source: str, collection: str | None = None) -> list[Publication]:
    """Fetch a complete source or a single independently validated collection."""
    if source not in SOURCES:
        raise ValueError(f"Unknown source: {source}")
    if collection is not None:
        if collection not in SOURCES[source]:
            raise ValueError(f"Unknown collection for {source}: {collection}")
        return await _crawl(source, collection)

    records = []
    for name in SOURCES[source]:
        records.extend(await _crawl(source, name))
    if len({r.id for r in records}) != len(records):
        raise ValueError(f"Overlapping collection IDs for {source}")
    return sorted(records, key=lambda r: r.id)
