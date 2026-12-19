import pytest
from scrapy.http import HtmlResponse

from swegovpub_dl.sources import SOURCES
from swegovpub_dl.sources._pdf import PdfListSpider


def parse(source, body, collection="reports"):
    spider = SOURCES[source][collection]()
    response = HtmlResponse(spider.start_urls[0], body=body.encode(), encoding="utf-8")
    return list(spider.parse(response))


@pytest.mark.parametrize(
    ("source", "collection", "container", "title"),
    [
        ("arn", "annual-accounts", '<div class="t-rte"><p>', "ARN Årsredovisning 2014"),
        ("barnombudsmannen", "accounts", "<main><p>", "Barnombudsmannens budgetunderlag 2020-2022"),
        ("revisorsinspektionen", "annual-accounts", "<main><p>", "Årsredovisning 2013"),
    ],
)
def test_direct_links(source, collection, container, title):
    body = f"""
    <nav><a href="/unrelated.pdf">Privacy</a></nav>
    {container}
    <a href="detail/">Web page</a>
    <a href="/report.PDF?edition=2#page=1">{title}</a>
    """
    (item,) = parse(source, body, collection)
    assert item.title == title
    assert item.resources[0].url.endswith("/report.PDF?edition=2")
    assert item.issued is None  # The reporting period is not a publication date.
    if source == "arn":
        assert item.id == "arn:annual-accounts:2014"


def test_revisorsinspektionen_publication_month():
    (item,) = parse(
        "revisorsinspektionen",
        """
        <main><p><a href="report.pdf">Verksamhetsrapport 2022–2024 (publicerad april 2025)</a>
    """,
    )
    assert item.issued == "2025-04"
    assert item.title == "Verksamhetsrapport 2022–2024"
    assert "publicerad" in item.resources[0].label


def test_prosecutor_report():
    (item,) = parse(
        "aklagarmyndigheten",
        """
        <ul class="documents js-documents-list"><li><a class="group" href="report.pdf">
        <article><h2>Tillsynsrapport 2025:01 Kontaktförbud</h2>
        <p>Storlek: 1,17 MB</p><p>Publicerad: <time datetime="2026-05-28">28 maj 2026</time></p>
        <span>Läs mer</span></article></a></li></ul>
    """,
    )
    assert (item.identifier, item.issued) == ("Tillsynsrapport 2025:01", "2026-05-28")
    assert item.resources[0].reported_size == "1,17 MB"
    assert item.title.endswith("Kontaktförbud")


def test_fund_cards_and_archive():
    card, archive = parse(
        "ap2",
        """
        <main><a href="new.pdf"><article><h3>Halvårsrapport 2026</h3>
        <p>Fondens utveckling</p><span>Ladda ner PDF</span></article></a>
        <ul><li><a href="old.pdf">Årsredovisning 2000</a></li></ul></main>
    """,
    )
    assert card.title == "Halvårsrapport 2026"
    assert card.description == "Fondens utveckling"
    assert archive.title == "Årsredovisning 2000"


@pytest.mark.parametrize("collection", ["reports", "guides", "memoranda"])
def test_economic_crime_downloads(collection):
    label = "Åklagarväsendets rapport 1997:6 – Trolöshet mot huvudman"
    (item,) = parse(
        "ekobrottsmyndigheten",
        f"""
        <a href="old.pdf" class="download__file">
        <span class="file-item-title">{label}{label}</span>
        <span class="download__filesize">0.9 <abbr>MB</abbr></span></a>
    """,
        collection,
    )
    assert item.title == label
    assert item.identifier == "Åklagarväsendets rapport 1997:6"
    assert item.resources[0].reported_size == "0.9 MB"
    assert item.resources[0].label == label * 2


def test_spelinspektionen_excludes_footer_and_icons():
    (item,) = parse(
        "spelinspektionen",
        """
        <div><a href="response.pdf" class="sp-documentlist__item-link">
        <span>pdf</span><span class="sp-documentlist__item-link-text">Remissvar SOU 2020:64</span>
        <span>east</span></a><span class="sp-documentlist__item-info">PDF 214kB</span></div>
        <footer><a class="sp-footer__linkitem" href="personal.pdf">Om personuppgifter</a></footer>
    """,
    )
    assert item.title == "Remissvar SOU 2020:64"
    assert item.resources[0].reported_size == "214kB"


def test_mfof_keeps_sitevision_id_and_excludes_assistive_text():
    (item,) = parse(
        "mfof",
        """
        <div class="sv-collapsible-content"><p>
        <a href="/download/18.12a/1234/r.pdf">Samarbetssamtal
        <span class="env-assistive-text"> pdf, 634.4 kB.</span></a></p></div>
    """,
    )
    assert item.id == "mfof:reports:18.12a"
    assert item.title == "Samarbetssamtal"
    assert item.resources[0].reported_size == "634.4 kB"


def test_fra_distinguishes_parts_and_ignores_cover_links():
    first, second = parse(
        "fra",
        """
        <main><h2>Cybersäkerhet i Sverige</h2><p>- Del 1: Hot</p>
        <p class="normal"><a href="/a.pdf">Ladda ned Cybersäkerhet i Sverige</a></p>
        <a href="/b.pdf"><img src="cover.jpg"></a>
        <h2>Cybersäkerhet i Sverige</h2><p>- Del 2: Åtgärder</p>
        <p class="normal"><a href="/b.pdf">Ladda ned Cybersäkerhet i Sverige</a></p></main>
    """,
        "publications",
    )
    assert first.title.endswith("Del 1: Hot")
    assert second.title.endswith("Del 2: Åtgärder")


def test_fra_alternate_layouts_and_repeated_url():
    (item,) = parse(
        "fra",
        """
        <main><p class="normal">
        <a href="a.pdf">Ladda ned årsrapporten för 2025 uppslag</a>
        <a href="b.pdf">Ladda ned tillgänglighetsanpassad årsrapport för 2025</a>
        <a href="b.pdf">Ladda ned årsrapporten för 2025</a></p></main>
    """,
        "annual-reports",
    )
    assert item.id == "fra:annual-reports:2025"
    assert [r.url.rsplit("/", 1)[1] for r in item.resources] == ["a.pdf", "b.pdf"]
    assert "tillgänglighetsanpassad" in item.resources[1].label


@pytest.mark.parametrize(
    "spider",
    [cls for parts in SOURCES.values() for cls in parts.values() if issubclass(cls, PdfListSpider)],
)
def test_reject_truncated_listing(spider):
    with pytest.raises(ValueError, match="Too few"):
        spider.check([])


def test_reject_missing_historical_marker():
    spider = SOURCES["arn"]["annual-accounts"]
    rows = parse("arn", '<div class="t-rte"><p><a href="r.pdf">ARN 2025</a>', "annual-accounts")
    with pytest.raises(ValueError, match="2014"):
        spider.check(rows * spider.minimum)


def test_sitevision_modification_is_not_an_issue_date():
    (item,) = parse(
        "mfof",
        """
        <div class="sv-collapsible-content"><a href="/download/18.ab/1787210099239/report.pdf">
        Rapport 2024</a></div>""",
    )
    assert item.raw_source_metadata["file_modified"] == "2026-08-20T07:14:59+00:00"
    assert item.issued is item.modified is None
    assert "file_modified" not in str(item.to_dict(minimal=True))


def test_ebm_consultations_with_shared_file_and_machine_dates():
    first, second = parse(
        "ekobrottsmyndigheten",
        """
        <a href="/a.pdf" class="download__file"><span class="file-item-title">
        2023-10-02 Yttrande om förslaget</span></a>
        <a href="/a.pdf" class="download__file"><span class="file-item-title">Yttrande om SOU 2025:96</span>
        <time class="download__date" datetime="2026-02-05"></time></a>""",
        "consultations",
    )
    assert first.issued == "2026-02-05"
    assert second.issued == "2023-10-02"
    assert first.id != second.id
    assert second.title == "Yttrande om förslaget"


def test_ebm_undated_items_keep_order_and_reporting_periods():
    period, undated = parse(
        "ekobrottsmyndigheten",
        """
        <a href="/wp-content/uploads/2026/01/a.pdf" class="download__file">
        <span class="file-item-title">Budgetunderlag 2027–2029</span></a>
        <a href="/b.pdf" class="download__file"><span class="file-item-title">Årsredovisning 2025</span></a>
    """,
        "accounts",
    )
    assert period.title.startswith("Budget")
    assert period.issued is undated.issued is None


def test_ebm_printed_date_takes_priority_over_conflicting_listing_date():
    (row,) = parse(
        "ekobrottsmyndigheten",
        """
        <a href="/a.pdf" class="download__file"><span class="file-item-title">
        2025-04-10 Yttrande</span><time class="download__date" datetime="2025-04-01"></time></a>""",
        "consultations",
    )
    assert row.issued == "2025-04-10"
    assert row.raw_source_metadata == {"listing_date": "2025-04-01"}
