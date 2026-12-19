import asyncio
import json
import logging
import sys
from dataclasses import replace

import pytest
from scrapy import Spider

from swegovpub_dl import Publication, Resource, cli, discover
from swegovpub_dl.discovery import checked_records
from swegovpub_dl.sources import SOURCES


def publication(key):
    return Publication(
        id=f"sample:{key}",
        source="sample",
        title=f"Årsrapport {key}",
        context_url="https://example.org/",
        resources=(Resource(url=f"https://example.org/{key}.pdf", label="Rapport"),),
    )


class OfflineSpider(Spider):
    name = "sample"

    async def start(self):
        yield publication("b")
        yield publication("a")

    @staticmethod
    def check(records):
        assert len(records) == 2


@pytest.fixture(autouse=True)
def sample_source(monkeypatch):
    monkeypatch.setitem(SOURCES, "sample", {"website": OfflineSpider})


def test_reusable_runner():
    async def run():
        first = await discover("sample")
        second = await discover("sample")
        assert first == second == [publication("b"), publication("a")]

    asyncio.run(run())


def test_conflicting_id():
    item = publication("a")
    with pytest.raises(ValueError, match="Conflicting"):
        checked_records("sample", [item, replace(item, title="Different")])


class BrokenSpider(OfflineSpider):
    name = "sample"

    async def start(self):
        yield publication("a")
        yield publication("b")
        raise ValueError("page 2 failed")


def test_snapshot(tmp_path, monkeypatch):
    path = tmp_path / "catalogue" / "sample.jsonl"
    monkeypatch.setattr(sys, "argv", ["swegovpub-dl", "sample", "-o", str(path)])
    assert cli.main() == 0
    data = path.read_bytes()
    rows = [json.loads(line) for line in data.splitlines()]
    assert [row["id"] for row in rows] == ["sample:b", "sample:a"]
    assert rows[0]["source"] == "sample"
    assert "schema_version" not in rows[0]
    assert rows[0]["resources"][0]["url"] == "https://example.org/b.pdf"
    assert "Årsrapport" in data.decode()
    assert cli.main() == 0
    assert path.read_bytes() == data


def test_parser_error_preserves_snapshot(tmp_path, monkeypatch, caplog):
    path = tmp_path / "previous.jsonl"
    path.write_text("previous\n")
    monkeypatch.setitem(SOURCES, "sample", {"website": BrokenSpider})
    monkeypatch.setattr(sys, "argv", ["swegovpub-dl", "sample", "-o", str(path)])
    assert cli.main() == 1
    assert "page 2 failed" in caplog.text
    assert path.read_text() == "previous\n"


def test_check_filters_only_handler_notice(monkeypatch, capsys, caplog):
    logger = logging.getLogger("scrapy.core.downloader.handlers._base_streaming")
    notice = "AiohttpDownloadHandler is experimental and is not recommended for production use."

    async def noisy_discover(source, collection):
        logger.warning(notice)
        logger.warning("Unrelated warning")
        logger.error(notice)
        return await discover(source, collection)

    monkeypatch.setattr(cli, "discover", noisy_discover)
    monkeypatch.setattr(sys, "argv", ["swegovpub-dl", "sample", "--check"])
    assert cli.main() == 0
    assert capsys.readouterr().out == "sample/website: 2 publications\n"
    assert (logger.name, logging.WARNING, notice) not in caplog.record_tuples
    assert (logger.name, logging.WARNING, "Unrelated warning") in caplog.record_tuples
    assert (logger.name, logging.ERROR, notice) in caplog.record_tuples

    logger.warning(notice)
    assert (logger.name, logging.WARNING, notice) in caplog.record_tuples


class ArchiveSpider(Spider):
    name = "sample.archive"

    async def start(self):
        yield replace(publication("0"), collection="archive", description="Long description")

    @staticmethod
    def check(records):
        assert len(records) == 1


def test_combined_and_single_collection(tmp_path, monkeypatch):
    monkeypatch.setitem(SOURCES["sample"], "archive", ArchiveSpider)
    combined = asyncio.run(discover("sample"))
    assert [r.id for r in combined] == ["sample:b", "sample:a", "sample:0"]
    assert combined[2].description == "Long description"
    path = tmp_path / "sample.json"
    monkeypatch.setattr(
        sys,
        "argv",
        ["swegovpub-dl", "sample", "--collection", "archive", "--minimal", "-o", str(path)],
    )
    assert cli.main() == 0
    data = path.read_text()
    assert data.startswith('[\n  {\n    "id"')
    assert "Årsrapport" in data
    (row,) = json.loads(data)
    assert row["collection"] == "archive"
    assert "schema_version" not in row and "source" not in row
    assert "description" not in row and "issued" not in row
    assert row["resources"] == [{"url": "https://example.org/0.pdf"}]


def test_check_all_continues_after_errors(monkeypatch, capsys):
    monkeypatch.setattr(
        cli, "SOURCES", {"sample": {"website": BrokenSpider, "archive": ArchiveSpider}}
    )
    monkeypatch.setitem(SOURCES, "sample", cli.SOURCES["sample"])
    monkeypatch.setattr(sys, "argv", ["swegovpub-dl", "--check"])
    assert cli.main() == 1
    out, err = capsys.readouterr()
    assert "sample/website" in err
    assert "sample/archive: 1 publications" in out


@pytest.mark.parametrize(("timeouts", "error"), [(3, TimeoutError), (2, ValueError)])
def test_only_classify_complete_timeouts(monkeypatch, timeouts, error):
    from unittest.mock import AsyncMock, Mock

    runner = Mock()
    runner.crawl = AsyncMock()
    runner.create_crawler.return_value.stats.get_stats.return_value = {
        "finish_reason": "finished",
        "retry/max_reached": 1,
        "downloader/request_count": 3,
        "downloader/exception_type_count/scrapy.exceptions.DownloadTimeoutError": timeouts,
    }
    monkeypatch.setattr("swegovpub_dl.discovery.AsyncCrawlerRunner", lambda settings: runner)
    with pytest.raises(error):
        asyncio.run(discover("sample"))


def test_known_timeout_requires_explicit_opt_in_and_a_healthy_collection(monkeypatch, capsys):
    monkeypatch.setattr(
        cli, "SOURCES", {"sample": {"website": OfflineSpider, "archive": ArchiveSpider}}
    )
    error = TimeoutError("No response")

    async def fetch(source, collection):
        if collection == "website":
            raise error
        return [publication("a")]

    monkeypatch.setattr(cli, "discover", fetch)
    args = ["swegovpub-dl", "--check"]
    monkeypatch.setattr(sys, "argv", args)
    assert cli.main() == 1
    args.extend(["--warn-on-timeout", "sample/website"])
    assert cli.main() == 0
    assert "::warning::sample/website" in capsys.readouterr().err
    error = ValueError("Bad listing")
    assert cli.main() == 1
    error = TimeoutError("No response")
    args.extend(["sample", "--collection", "website"])
    assert cli.main() == 1


def test_incremental_state_is_scoped_and_only_saved_after_validation(monkeypatch):
    class Incremental(Spider):
        name = "sample.website"
        incremental = True
        valid = True

        async def start(self):
            assert self.previous == [publication("a")]
            self.empty_pages.clear()
            self.empty_pages["fresh"] = "2026-01-01"
            yield publication("b")

        @classmethod
        def check(cls, records):
            if not cls.valid:
                raise ValueError("bad snapshot")

    monkeypatch.setitem(SOURCES["sample"], "website", Incremental)
    prior = [publication("a"), replace(publication("b"), collection="other")]
    state = {"old": "2025-01-01"}
    Incremental.valid = False
    with pytest.raises(ValueError, match="bad snapshot"):
        asyncio.run(discover("sample", "website", previous=prior, empty_pages=state))
    assert state == {"old": "2025-01-01"}
    Incremental.valid = True
    assert asyncio.run(discover("sample", "website", previous=prior, empty_pages=state)) == [
        publication("b")
    ]
    assert state == {"fresh": "2026-01-01"}
