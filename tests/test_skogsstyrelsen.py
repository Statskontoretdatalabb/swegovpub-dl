from pathlib import Path

import pytest
from scrapy.http import HtmlResponse

from swegovpub_dl.discovery import checked_records
from swegovpub_dl.sources.skogsstyrelsen.website import LISTING, WebsiteSpider, parse_listing

FIXTURE = Path(__file__).parent / "fixtures" / "skogsstyrelsen.html"


def response(body: bytes) -> HtmlResponse:
    return HtmlResponse(url=LISTING, body=body, encoding="utf-8")


def test_listing():
    items = list(parse_listing(response(FIXTURE.read_bytes())))
    assert len(items) == 7
    records = checked_records("skogsstyrelsen", items)
    assert len(records) == 6
    assert records == items[:4] + items[5:]  # Keep the first occurrence in listing order.
    assert all(p.context_url == LISTING for p in records)
    pair = [p for p in records if p.identifier == "Rapport 2023-10"]
    assert len({p.id for p in pair}) == 2
    assert {p.language for p in pair} == {"en", None}
    assert "Effektanalys av några skogliga åtgärder" in {p.title for p in pair}
    by_number = {p.identifier: p for p in records}
    assert by_number["Meddelande 2017:03"].title == "Regeringsuppdrag"
    assert by_number["Rapport 2017:06"].title == "Skogsstyrelsens återväxtuppföljning"
    assert by_number["Rapport 2023-01"].title == "Utvärdering"
    report = by_number["Rapport 2022 20"]
    assert report.issued == "2022"
    assert report.resources[0].url == "https://www.skogsstyrelsen.se/reports/2022-20.PDF?v=3"
    assert report.resources[0].label.endswith("1,17 MB")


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
