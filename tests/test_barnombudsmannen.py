from dataclasses import replace

import pytest
from scrapy.http import HtmlResponse, XmlResponse

from swegovpub_dl.sources.barnombudsmannen import Assignments, Publications, select_records
from swegovpub_dl.sources.barnombudsmannen.audit import DocumentAudit


def html(body, url=Publications.start_urls[0]):
    return HtmlResponse(url, body=body.encode(), encoding="utf-8")


def listing(page, more=False):
    link = '<a href="?pageindex=2">sida 2</a>' if more else ""
    return html(f"""
        <main><div class="publication-list__head__count">Antal: 2</div>
        <ul class="publication-list__results"><li>
        <a class="publication-list__results__item__image" href="/report-{page}"></a>
        <a class="publication-list__results__item__content__link" href="/report-{page}">Titel</a>
        </li></ul><h2 class="pagination__summary">Visar sida {page} av 2</h2>{link}</main>
    """)


def sitemap(urls, date="2026-01-03"):
    entries = "".join(f"<url><loc>{url}</loc><lastmod>{date}</lastmod></url>" for url in urls)
    return XmlResponse(
        "https://www.barnombudsmannen.se/sitemap.xml",
        body=f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{entries}</urlset>'.encode(),
    )


def details(previous=(), date="2026-01-03"):
    spider = Publications(previous=previous)
    (request,) = spider.parse(listing(1, more=True))
    assert request.url.endswith("?pageindex=2")
    (index,) = spider.parse(listing(2), **request.cb_kwargs)
    return list(index.callback(sitemap(spider.pages, date)))


def answer(request, year, suffix="pdf"):
    response = html(
        f"""
        <main><span class="publication-page__content__category__label">{year}</span>
        <span class="publication-page__content__category__label">Årsrapport</span>
        <h1>Rapport {year}</h1><div class="preamble"><p>Sammanfattning</p></div>
        <a class="listen" href="/reader?url=report.pdf">Lyssna</a>
        <a class="download" href="/report.{suffix}">Ladda ner (1,9 MB, PDF)</a>
        <a class="info-box__inner__link__list__item__element" href="/method.pdf">Metod</a>
        <p><a href="/extra.pdf">Frågor</a></p></main>
    """,
        request.url,
    )
    return list(request.callback(response, **request.cb_kwargs))


def test_out_of_order_and_incremental():
    first, second = details()
    assert answer(second, 2010) == []
    new, old = answer(first, 2011)
    assert [new.issued, old.issued] == ["2011", "2010"]
    assert new.description == "Sammanfattning"
    assert new.context_url == first.url
    assert new.id == "barnombudsmannen:annual-reports:2011"
    assert new.subjects == ("Årsrapport",)
    assert len(new.resources) == 3
    assert new.resources[0].reported_size == "1,9 MB"
    assert new.resources[1].label == "Metod"
    assert details([old, new]) == [new, old]
    (changed,) = details([old, replace(new, raw_source_metadata={})])
    assert answer(changed, 2011) == [new, old]
    assert [r.url for r in details([new, old], "2026-01-04")] == [first.url, second.url]


def test_reject_attachment_without_report():
    with pytest.raises(ValueError, match="Missing publication PDF"):
        answer(details()[0], 2011, "html")


def test_missing_or_repeated_page():
    spider = Publications()
    with pytest.raises(ValueError, match="Missing next"):
        list(spider.parse(listing(1)))
    (request,) = spider.parse(listing(1, more=True))
    with pytest.raises(ValueError, match="Unexpected pagination"):
        list(spider.parse(listing(1), **request.cb_kwargs))


def assignment(body):
    return html(f"""<main><h1 class="commission-page__headline">Uppdrag</h1>
        <span class="commission-page__category__name">Pågående</span>
        <span>Dnr:</span><span>BO 2025-0123</span>{body}</main>""")


def test_assignment_parts_and_overlap():
    first, second = details()
    answer(second, 2010)
    publication, _ = answer(first, 2011)
    rows = list(
        Assignments().extract(
            assignment("""
        <a href="/report.pdf">Slutredovisning</a>
        <a href="/interim.pdf">Delrapport (1 MB, PDF)</a>
        <a href="/appendix.pdf">Bilaga 1</a>
        <a href="/consent.pdf">Samtyckesblankett</a>
        <a href="/letter.pdf">Brev till pedagoger</a>""")
        )
    )
    assert len(rows) == 2
    (report,) = select_records([publication], rows)
    assert report.title == "Delrapport"
    assert len(report.resources) == 2
    assert report.raw_source_metadata["dnr"] == "BO 2025-0123"
    assert report.issued is None


def test_empty_assignment_requires_a_valid_page_and_is_invalidated_on_change():
    url = Assignments.start_urls[0]
    spider = Assignments()
    spider.pages = {url: None}
    (request,) = spider.sitemap(sitemap([url]))
    with pytest.raises(ValueError, match="Missing assignment"):
        list(request.callback(html("Blocked"), **request.cb_kwargs))
    assert list(request.callback(assignment(""), **request.cb_kwargs)) == []
    fresh = Assignments(empty_pages=spider.empty_pages)
    fresh.pages = {url: None}
    assert list(fresh.sitemap(sitemap([url]))) == []
    (changed,) = fresh.sitemap(sitemap([url], "2026-04-01"))
    assert changed.url == url


def test_audit_filters_known_documents_and_requires_pagination():
    page = html("""<main><p class="search-result__summary">gav 3 träffar</p>
        <a class="search-result__results__item__link" href="/globalassets/dokument/publikationer/a.pdf">A</a>
        <a class="search-result__results__item__link" href="/globalassets/dokument/publikationer/b.pdf">B</a>
        <a href="?pageindex=2">sida 2</a></main>""")
    audit = DocumentAudit(known={"/globalassets/dokument/publikationer/a.pdf"})
    candidate, request = audit.parse(page)
    assert candidate["candidate"].endswith("/b.pdf")
    with pytest.raises(ValueError, match="Repeated"):
        list(audit.parse(page, **request.cb_kwargs))


def test_preserve_annual_id_when_category_is_missing():
    page = html(
        """<main><span class="publication-page__content__category__label">2023</span>
        <h1>Jag hade vitt hjärta</h1><a class="download" href="/a.pdf">Ladda ner</a></main>""",
        Publications.start_urls[0] + "arsrapport-2023/",
    )
    (row,) = Publications().extract(page)
    assert row.id == "barnombudsmannen:annual-reports:2023"
    assert row.subjects == ("Årsrapport",)


def test_missing_sitemap_timestamp_never_reuses_prior_detail():
    first, second = details()
    answer(second, 2010)
    rows = answer(first, 2011)
    spider = Publications(previous=rows)
    spider.pages = {first.url: None}
    (request,) = spider.sitemap(sitemap([second.url]))
    assert request.url == first.url
