import re
from hashlib import sha256
from urllib.parse import urlsplit

from ...models import Publication, Resource
from .._pdf import PdfListSpider, file_size, pdf_url, text
from .listing import Listing

BASE = "https://www.barnombudsmannen.se/om-oss/"


class Accounts(PdfListSpider):
    name = "barnombudsmannen.accounts"
    publisher = "Barnombudsmannen"
    start_urls = (BASE + "sa-har-styrs-verksamheten/arsredovisningar-och-budgetunderlag/",)
    links = "main p a[href]"
    minimum = 12
    markers = ("Årsredovisning 2018", "budgetunderlag 2020")


def files(response):
    seen = set()
    for link in response.css("main a[href]"):
        url = pdf_url(response, link)
        if url and url not in seen:
            seen.add(url)
            label = text(link)
            yield Resource(url, label, reported_size=file_size(label))


class Publications(Listing):
    name = "barnombudsmannen.publications"
    start_urls = ("https://www.barnombudsmannen.se/stallningstaganden/publikationer/",)
    list_class = "publication-list"
    supersedes = ("annual-reports",)

    def extract(self, response):
        labels = [text(n) for n in response.css(".publication-page__content__category__label")]
        if not labels or not re.fullmatch(r"\d{4}", labels[0]):
            raise ValueError(f"Missing publication year for {response.url}")
        year, *categories = labels
        primary = response.css("main a.download[href]")
        if not primary or not (url := pdf_url(response, primary[0])):
            raise ValueError(f"Missing publication PDF for {response.url}")
        resources = sorted(files(response), key=lambda r: r.url != url)
        slug = urlsplit(response.url).path.rstrip("/").split("/")[-1]
        # The 2023 annual report is missing the category on its detail page.
        if "Årsrapport" in categories or slug == f"arsrapport-{year}":
            key = f"annual-reports:{year}"
            categories = ["Årsrapport"]
        else:
            key = f"publications:{slug}"
        yield Publication(
            id=f"barnombudsmannen:{key}",
            source="barnombudsmannen",
            collection="publications",
            title=text(response, "main h1"),
            context_url=response.url,
            issued=year,
            publisher="Barnombudsmannen",
            subjects=tuple(categories),
            description=text(response, ".preamble") or None,
            resources=tuple(resources),
        )

    @staticmethod
    def check(records):
        annual = {r.issued for r in records if "Årsrapport" in r.subjects}
        if len(records) < 75 or len(annual) < 17 or not {"2010", "2023"} <= annual:
            raise ValueError("Incomplete publications archive")


class Assignments(Listing):
    name = "barnombudsmannen.assignments"
    start_urls = (BASE + "regeringsuppdrag/",)
    list_class = "article-list"

    def extract(self, response):
        heading = text(response, "h1.commission-page__headline")
        status = text(response, ".commission-page__category__name")
        if not heading or not status:
            raise ValueError(f"Missing assignment details for {response.url}")
        docket = response.xpath(
            '//span[normalize-space(.)="Dnr:"]/following-sibling::span[1]/text()'
        ).get()
        reports = []
        for resource in files(response):
            label = resource.label
            if re.match(r"(Samtyckesblankett|Brev till |Anmälningsblankett)", label, re.IGNORECASE):
                continue
            if re.match(r"Bilaga", label, re.IGNORECASE) and reports:
                reports[-1].append(resource)
            else:
                reports.append([resource])
        for report in reports:
            first = report[0]
            title = re.sub(r"\s*\([^()]*PDF\)$", "", first.label, flags=re.IGNORECASE)
            if not title or title.startswith("Läs "):
                title = heading
            yield Publication(
                id="barnombudsmannen:assignments:" + sha256(first.url.encode()).hexdigest(),
                source="barnombudsmannen",
                collection="assignments",
                title=title,
                publisher="Barnombudsmannen",
                context_url=response.url,
                resources=tuple(report),
                raw_source_metadata={
                    "assignment": heading,
                    "status": status,
                    **({"dnr": docket.strip()} if docket else {}),
                },
            )

    @staticmethod
    def check(records):
        if len(records) < 14 or not any("förskolan" in r.title for r in records):
            raise ValueError("Incomplete assignment reports")


def select_records(earlier, records):
    """Prefer the publication page when an assignment links to the same report."""
    known = {f.url for r in earlier if r.collection == "publications" for f in r.resources}
    return [
        r
        for r in records
        if r.collection != "assignments" or any(f.url not in known for f in r.resources)
    ]


COLLECTIONS = {"publications": Publications, "assignments": Assignments, "accounts": Accounts}
