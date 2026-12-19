from pathlib import Path

import pytest
from scrapy.http import HtmlResponse

from swegovpub_dl.discovery import checked_records
from swegovpub_dl.sources.skogsstyrelsen import COLLECTIONS, ReportId, parse_report_id
from swegovpub_dl.sources.skogsstyrelsen.website import LISTING, WebsiteSpider, parse_listing

FIXTURE = Path(__file__).parent / "fixtures" / "skogsstyrelsen.html"


def response(body: bytes) -> HtmlResponse:
    return HtmlResponse(url=LISTING, body=body, encoding="utf-8")


@pytest.mark.parametrize("label", ["2026:2", "Rapport 2026-02", "Meddelande 2026 2"])
def test_report_id(label):
    parsed = parse_report_id(label)
    assert parsed == ReportId(2026, 2, "")
    assert str(parsed) == "2026:02"
    assert parsed < parse_report_id("2026:10")


def test_historical_ids():
    assert str(parse_report_id("Rapport 1988:1")) == "1988:01"
    assert str(parse_report_id("Rappport 2001:8O")) == "2001:08o"
    assert parse_report_id("1997-2000") is None
    assert parse_report_id("Skog 2026:15") is None
    assert parse_report_id(None) is None


def test_listing():
    items = list(parse_listing(response(FIXTURE.read_bytes())))
    assert len(items) == 7
    records = checked_records("skogsstyrelsen", items)
    assert len(records) == 6
    assert [p.identifier for p in records] == [
        "Meddelande 2017:03",
        "Rapport 2017:06",
        "Rapport 2022:20",
        "Rapport 2023:01",
        "Rapport 2023:10",
        "Rapport 2023:10",
    ]
    assert all(p.context_url == LISTING for p in records)
    pair = [p for p in records if p.identifier == "Rapport 2023:10"]
    assert len({p.id for p in pair}) == 2
    assert [p.language for p in pair] == ["en", None]
    assert "Effektanalys av några skogliga åtgärder" in {p.title for p in pair}
    by_number = {p.identifier: p for p in records}
    assert by_number["Meddelande 2017:03"].title == "Regeringsuppdrag"
    assert by_number["Rapport 2017:06"].title == "Skogsstyrelsens återväxtuppföljning"
    assert by_number["Rapport 2023:01"].title == "Utvärdering"
    report = by_number["Rapport 2022:20"]
    assert report.issued == "2022"
    assert report.resources[0].label.startswith("Rapport 2022 20 ")
    assert report.to_dict(minimal=True)["identifier"] == "Rapport 2022:20"
    assert report.resources[0].url == "https://www.skogsstyrelsen.se/reports/2022-20.PDF?v=3"
    assert report.resources[0].label.endswith("1,17 MB")


def test_backfilled_report_inserts_before_later_number():
    assert list(COLLECTIONS) == ["webshop", "website"]
    links = "".join(
        f'<li><a href="{number}.pdf">Rapport {number} Test</a></li>'
        for number in ["2026-16", "2026-2", "2025-20", "2026-12", "2026-15"]
    )
    html = f'<main><ul class="file-list">{links}</ul></main>'
    assert [p.identifier for p in parse_listing(response(html.encode()))] == [
        "Rapport 2025:20",
        "Rapport 2026:02",
        "Rapport 2026:12",
        "Rapport 2026:15",
        "Rapport 2026:16",
    ]


def test_keep_unrecognised_label():
    html = b'<main><ul class="file-list"><li><a href="new.pdf">New series</a></li></ul></main>'
    (item,) = parse_listing(response(html))
    assert item.title == "New series"
    assert item.issued is item.identifier is None


def test_challenge_page_is_not_a_valid_snapshot():
    challenge = response(b"<main>Verifying your browser</main>")
    with pytest.raises(ValueError, match="no publications"):
        checked_records("skogsstyrelsen", list(parse_listing(challenge)))


def test_partial_page():
    items = list(parse_listing(response(FIXTURE.read_bytes())))
    with pytest.raises(ValueError, match="both editions"):
        WebsiteSpider.check([p for p in items if p.language != "en"])
    with pytest.raises(ValueError, match="Older reports"):
        WebsiteSpider.check([p for p in items if p.issued != "2017"])
