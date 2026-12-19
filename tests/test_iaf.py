import pytest
from scrapy.http import HtmlResponse

from swegovpub_dl.sources.iaf import BASE, Reports


def response(body):
    return HtmlResponse(BASE, body=body.encode(), encoding="utf-8")


def start(total=2):
    spider = Reports()
    (request,) = spider.parse(
        response(f"""
        <span class="responseData">{{"totalMatching":{total}}}</span>
        <select name="Criteria.Year"><option value="">Alla</option><option value="2016">2016</option></select>
    """)
    )
    assert "Criteria.Year=2016&Criteria.SortOrder=PublishDate" in request.url
    return spider


def page(number, badge, *, more=False, count=2):
    next_link = '<a aria-label="Nästa sida" href="?Criteria.Page=2"></a>' if more else ""
    return response(f"""
        <span class="responseData">{{"totalMatching":{count}}}</span>
        <div class="c-calendarlist__item">
        <time datetime="2016-01-05"></time><span class="c-calendarlist__badge">{badge}</span>
        <h3><a href="/details/{number}/">Granskning</a></h3>
        <ul class="report-files">
          <li><a href="/globalassets/dokument/rapporter/2015-2016/report-{number}">Rapport</a></li>
          <li><a href="/short-{number}.pdf">Kort rapport</a></li>
          <li><a href="/tables.xlsx">Tabellbilaga</a></li>
        </ul></div>
        <ul class="pagination"><li><a aria-current="page">{number}</a>{next_link}</li></ul>
    """)


def test_pagination_retains_report_order_and_revision():
    spider = start()
    (request,) = spider.parse_year(page(1, "2016:9 - Reviderad i juni 2021", more=True))
    assert request.url.endswith("?Criteria.Page=2")
    first, second = request.callback(page(2, "2016.8"), **request.cb_kwargs)
    assert [first.identifier, second.identifier] == ["2016:09", "2016:08"]
    assert first.issued == "2016-01-05"
    assert first.modified == "2021-06"
    assert first.raw_source_metadata["badge"].startswith("2016:9")
    assert first.context_url == "https://www.iaf.se/details/1/"
    assert [r.label for r in first.resources] == ["Rapport", "Kort rapport"]


@pytest.mark.parametrize(
    ("result", "message"),
    [
        (page(1, "2016:8"), "Unexpected"),
        (page(2, "2016:9"), "Repeated"),
        (page(2, "2016:8", count=3), "Unexpected"),
    ],
)
def test_inconsistent_second_page(result, message):
    (request,) = start().parse_year(page(1, "2016:9", more=True))
    with pytest.raises(ValueError, match=message):
        list(request.callback(result, **request.cb_kwargs))


def test_missing_page_and_incomplete_year_filter():
    with pytest.raises(ValueError, match="Incomplete"):
        list(start().parse_year(page(1, "2016:5")))
    with pytest.raises(ValueError, match="Expected 2"):
        list(start().parse_year(page(1, "2016:5", count=1)))
