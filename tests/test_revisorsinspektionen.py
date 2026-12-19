import pytest
from scrapy.http import HtmlResponse, XmlResponse

from swegovpub_dl.sources import SOURCES, available
from swegovpub_dl.sources.revisorsinspektionen import (
    COLLECTIONS,
    Plans,
    Praxis,
    QualityReviews,
    Responsibilities,
    Statements,
    Supervision,
)
from swegovpub_dl.sources.revisorsinspektionen.audit import SectionAudit


def page(body, spider):
    return HtmlResponse(spider.start_urls[0], body=body.encode(), encoding="utf-8")


def test_archive_follows_current_reviews_and_uses_year_headings():
    spider = QualityReviews()
    current = page(
        """<main><h2>2025</h2><ul><li class="linklistblock__item">
        <a href="/2025.pdf">EY 2025</a></li></ul>
        <a href="tidigare-ar/">Tidigare år</a></main>""",
        spider,
    )
    archive = page(
        """<main><h2>2011</h2><ul><li class="linklistblock__item">
        <a href="/2011.pdf">EY</a></li></ul></main>""",
        spider,
    )
    (request,) = spider.parse(current)
    recent, old = request.callback(archive.replace(url=request.url), **request.cb_kwargs)
    assert [recent.title, old.title] == [
        "Kvalitetskontroll – EY 2025",
        "Kvalitetskontroll – EY 2011",
    ]
    assert old.issued == "2011" and old.resources[0].label == "EY"
    assert old.context_url.endswith("/tidigare-ar/")
    with pytest.raises(ValueError, match="archive link"):
        list(spider.parse(archive))


@pytest.mark.parametrize(
    ("cls", "label", "date"),
    [
        (Plans, "Strategisk plan 2017-2021", None),
        (Supervision, "Tematillsyn (2020-01-10).", "2020-01-10"),
        (Responsibilities, "20170101 Redogörelse", None),
        (Statements, "Efterutdelning (2015)", "2015"),
    ],
)
def test_other_sections(cls, label, date):
    spider = cls()
    (row,) = spider.parse(
        page(
            f'<main><div class="linklistblock__item"><p><a href="/a.pdf">{label}</a></p></div></main>',
            spider,
        )
    )
    assert row.issued == date
    assert row.resources[0].label == label


def decisions(page_no, year, count=3):
    return page(
        f"""
        <p class="searchresult__text">{count} träff/träffar</p>
        <div class="searchresult__hit"><time datetime="{year}-06-01"></time>
        <h2><a href="/dnr-{year}.pdf">Dnr {year}-1234</a></h2>
        <a href="/dnr-{year}.pdf">Ladda ner</a></div>
        <nav class="paging"><span class="active">{page_no}</span>
        <a href="/praxissok/?submit=%20alphabetic&amp;p=2">2</a></nav>
    """,
        Praxis,
    )


def test_decisions_are_optional_and_ordered_by_decision_date():
    assert "praxis" not in SOURCES["revisorsinspektionen"]
    assert available("revisorsinspektionen")["praxis"] is Praxis
    spider = Praxis()
    second, third = spider.parse(decisions(1, 2024))
    assert "alphabetic" in third.url and "p=3" in third.url
    assert list(third.callback(decisions(3, 2025), **third.cb_kwargs)) == []
    results = list(second.callback(decisions(2, 2022), **second.cb_kwargs))
    assert [r.issued for r in results] == ["2025-06-01", "2024-06-01", "2022-06-01"]
    assert results[0].identifier == "Dnr 2025-1234"


def test_decisions_reject_changed_counts_and_repeated_hits():
    spider = Praxis()
    (second,) = spider.parse(decisions(1, 2024, 2))
    with pytest.raises(ValueError, match="count"):
        list(second.callback(decisions(2, 2025), **second.cb_kwargs))
    with pytest.raises(ValueError, match="repeated"):
        list(second.callback(decisions(2, 2024, 2), **second.cb_kwargs))


def test_audit_reports_only_new_sections():
    urls = [spider.start_urls[0] for spider in COLLECTIONS.values()]
    new = "https://www.revisorsinspektionen.se/publikationer/ny-serie/"
    urls.extend(
        [new, new + "artikel/", "https://www.revisorsinspektionen.se/publikationer/nyheter/"]
    )
    body = "<urlset>" + "".join(f"<url><loc>{url}</loc></url>" for url in urls) + "</urlset>"
    assert list(
        SectionAudit().parse(XmlResponse(SectionAudit.start_urls[0], body=body.encode()))
    ) == [{"candidate": new}]
