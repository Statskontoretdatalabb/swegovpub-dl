import json

import pytest
from scrapy.http import TextResponse

from swegovpub_dl.discovery import checked_records
from swegovpub_dl.sources.skogsstyrelsen.webshop import API, WebshopSpider, parse_article


def response(batch):
    return TextResponse(url=API, body=json.dumps(batch).encode(), encoding="utf-8")


def page(total, *articles):
    # Batch responses need not arrive in request order.
    return response([{"id": 2, "result": articles}, {"id": 1, "result": total}])


def article(uid, label, *urls):
    return {
        "uid": uid,
        "articleNumber": "AB-001",
        "url": {"sv": f"https://shop.skogsstyrelsen.se/sv/publications/{uid}"},
        "name": {"sv": label},
        "introductionText": {"sv": "Inledning"},
        "description": {"sv": "<p>Skog &amp; mark. 22 sidor</p>"},
        "attachments": [
            {"url": f"https://example.org/{url}", "title": {"sv": "Fil"}} for url in urls
        ],
    }


def test_webshop_paginates_by_articles_and_keeps_all_pdfs():
    spider = WebshopSpider()
    first = spider.request_page()
    assert first.url == API
    assert first.meta["dont_obey_robotstxt"] and first.meta["dont_redirect"]
    count, listing = json.loads(first.body)
    assert count["method"] == "Article.count"
    assert listing["method"] == "Article.list"
    assert listing["params"][1]["limit"] == 500
    pair = article(4645978, "Meddelande 2008:2 Rekommendationer", "sv.pdf", "en.PDF?q=1", "sv.pdf")
    (more,) = spider.parse(page(4, pair, article(1, "Trycksak", "cover.jpg")))
    assert json.loads(more.body)[1]["params"][1]["offset"] == 2

    report = article(4646069, "A comparison Rapport 2002:10", "report.pdf")
    other = article(2, "Broschyr", "booklet.pdf")
    records = checked_records(
        "skogsstyrelsen", list(spider.parse(page(4, report, other))), "webshop"
    )
    notice, comparison, booklet = records
    assert booklet.identifier is booklet.issued is None
    assert notice.identifier == "Meddelande 2008:02"
    assert notice.title == "Rekommendationer"
    assert notice.raw_source_metadata["name"] == pair["name"]["sv"]
    assert notice.description == "Skog & mark. 22 sidor"
    assert notice.article_number == "AB-001"
    assert notice.pages == 22
    assert len(notice.resources) == 2
    assert notice.resources[1].url.endswith("en.PDF?q=1")
    assert comparison.title == "A comparison"
    assert comparison.identifier == "Rapport 2002:10"
    assert comparison.issued == "2002"
    with pytest.raises(ValueError, match="cross-listed"):
        spider.check([notice])
    with pytest.raises(ValueError, match="both attachments"):
        spider.check([comparison])


@pytest.mark.parametrize(
    ("next_page", "reason"),
    [
        (page(2), "Empty"),
        (page(3), "count changed"),
        (page(2, {"uid": 1}), "repeated"),
        (page(2, article(2, "Two"), article(3, "Three")), "more articles"),
        (response([{"id": 1, "error": {}}, {"id": 2, "result": []}]), "Invalid Abicart"),
    ],
)
def test_never_yields_partial_catalogue(next_page, reason):
    spider = WebshopSpider()
    (more,) = spider.parse(page(2, article(1, "First", "file.pdf")))
    assert more.url == API
    with pytest.raises(ValueError, match=reason):
        list(spider.parse(next_page))


def test_webshop_orders_lettered_reports_and_preserves_unnumbered_order():
    names = [
        "Broschyr",
        "Rapport 2001:11G Skog",
        "Rapport 2001:8B Skog",
        "Folder",
        "Rapport 2001:8a Skog",
        "Rapport 2001:8 Skog",
        "Meddelande 1999:10 Skog",
    ]
    articles = [article(i, name, f"{i}.pdf") for i, name in enumerate(names)]
    records = list(WebshopSpider().parse(page(len(names), *articles)))
    assert [r.raw_source_metadata["name"] for r in records] == [
        names[i] for i in [1, 2, 4, 5, 6, 0, 3]
    ]


def test_missing_attachments_field_is_a_schema_error():
    with pytest.raises(KeyError):
        parse_article({"uid": 1})


def test_repeated_series_number_in_original_title():
    label = "Rapport 2009:8 Produktionsanalys i Gävleborgs län Rapport 2009:8"
    item = parse_article(article(4646174, label, "report.pdf"))
    assert item.identifier == "Rapport 2009:08"
    assert item.title == "Produktionsanalys i Gävleborgs län"
    assert item.raw_source_metadata["name"] == label


def test_normalize_lettered_number_without_changing_original():
    label = "Skador på skog Rappport 2001:8O"
    item = parse_article(article(1, label, "file.pdf"))
    assert item.identifier == "Rapport 2001:08o"
    assert item.raw_source_metadata["name"] == label
    assert item.title == "Skador på skog"
