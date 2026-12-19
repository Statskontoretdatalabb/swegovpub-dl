"""Shared discovery and validation for the CLI and the asyncio API."""

from collections.abc import Sequence
from urllib.parse import urlsplit

from scrapy import signals
from scrapy.crawler import AsyncCrawlerRunner

from .models import Publication
from .sources import SOURCES, available, select_records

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
    records = list(unique.values())
    available(source)[collection].check(records)
    return records


async def _crawl(
    source: str,
    collection: str,
    previous: Sequence[Publication],
    empty_pages: dict[str, str] | None,
) -> list[Publication]:
    """Reuse the caller's event loop without installing a process-wide reactor."""
    runner = AsyncCrawlerRunner(SETTINGS)
    crawler = runner.create_crawler(available(source)[collection])
    items: list[Publication] = []

    def collect(item):
        items.append(item)

    crawler.signals.connect(collect, signal=signals.item_scraped)
    options = {}
    empty = dict(empty_pages or {})
    if getattr(available(source)[collection], "incremental", False):
        options["empty_pages"] = empty
        options["previous"] = [
            r for r in previous if r.source == source and r.collection == collection
        ]
    await runner.crawl(crawler, **options)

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
    records = checked_records(source, items, collection)
    if empty_pages is not None:
        empty_pages.clear()
        empty_pages.update(empty)
    return records


async def discover(
    source: str,
    collection: str | None = None,
    *,
    previous: Sequence[Publication] = (),
    empty_pages: dict[str, str] | None = None,
) -> list[Publication]:
    """Reuse unchanged pages from a full snapshot.

    For one collection, pass a mutable empty_pages mapping to also remember
    checked pages without PDFs. Only a successful crawl updates the mapping.
    """
    if source not in SOURCES:
        raise ValueError(f"Unknown source: {source}")
    if collection is not None:
        if collection not in available(source):
            raise ValueError(f"Unknown collection for {source}: {collection}")
        return await _crawl(source, collection, previous, empty_pages)

    if empty_pages is not None:
        raise ValueError("empty_pages requires a collection")
    records = []
    for name in SOURCES[source]:
        current = await _crawl(source, name, previous, None)
        records.extend(select_records(source, records, current))
    if len({r.id for r in records}) != len(records):
        raise ValueError(f"Overlapping collection IDs for {source}")
    return records
