import pytest
from scrapy.http import HtmlResponse

from swegovpub_dl.sources.barnombudsmannen import AnnualReports


def listing(page, more=False):
    link = '<a href="?pageindex=2">sida 2</a>' if more else ""
    body = f"""
        <main><ul class="publication-list__results"><li>
        <a class="publication-list__results__item__image" href="/report-{page}"></a>
        <a class="publication-list__results__item__content__link" href="/report-{page}">Titel</a>
        </li></ul><h2 class="pagination__summary">Visar sida {page} av 2</h2>{link}</main>
    """
    return HtmlResponse(AnnualReports.start_urls[0], body=body.encode(), encoding="utf-8")


def details():
    spider = AnnualReports()
    (request,) = spider.parse(listing(1, more=True))
    assert request.url.endswith("?pageindex=2")
    return list(spider.parse(listing(2), **request.cb_kwargs))


def answer(request, year, suffix="pdf"):
    body = f"""
        <main><span class="publication-page__content__category__label">{year}</span>
        <h1>Rapport {year}</h1><div class="preamble"><p>Sammanfattning</p></div>
        <a class="listen" href="/reader?url=report.pdf">Lyssna</a>
        <a class="download" href="/report.{suffix}">Ladda ner (1,9 MB, PDF)</a>
        <a class="info-box__inner__link__list__item__element" href="/method.pdf">Metod</a></main>
    """
    response = HtmlResponse(request.url, body=body.encode(), encoding="utf-8")
    return list(request.callback(response, **request.cb_kwargs))


def test_out_of_order_details_and_attachments():
    first, second = details()
    assert answer(second, 2010) == []
    new, old = answer(first, 2011)
    assert [new.issued, old.issued] == ["2011", "2010"]
    assert new.description == "Sammanfattning"
    assert new.context_url == first.url
    assert len(new.resources) == 2
    assert new.resources[0].reported_size == "1,9 MB"
    assert new.resources[1].label == "Metod"


def test_reject_attachment_without_report():
    with pytest.raises(ValueError, match="Missing annual report"):
        answer(details()[0], 2011, "html")


def test_missing_or_repeated_page():
    spider = AnnualReports()
    with pytest.raises(ValueError, match="Missing next"):
        list(spider.parse(listing(1)))
    (request,) = spider.parse(listing(1, more=True))
    with pytest.raises(ValueError, match="Unexpected pagination"):
        list(spider.parse(listing(1), **request.cb_kwargs))
