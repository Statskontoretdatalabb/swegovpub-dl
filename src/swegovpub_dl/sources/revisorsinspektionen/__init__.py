import re

from .._dates import publication_date
from .._pdf import PdfListSpider, text
from .praxis import Praxis as Praxis

BASE = "https://www.revisorsinspektionen.se/publikationer/"


class Reports(PdfListSpider):
    name = "revisorsinspektionen.reports"
    start_urls = (BASE + "arlig-rapport/",)
    links = "main p a[href]"
    minimum = 4
    markers = ("Årlig rapport 2018",)

    def record(self, response, link, url):
        label = text(link)
        date = re.search(r" \(publicerad (\w+ \d{4})\)$", label)
        if date and (issued := publication_date(date[1])):
            return self.publication(
                response,
                url,
                label[: date.start()],
                label=label,
                issued=issued,
            )
        return self.publication(response, url, label)


class AnnualAccounts(PdfListSpider):
    name = "revisorsinspektionen.annual-accounts"
    start_urls = (BASE + "arsredovisningar/",)
    links = "main p a[href]"
    minimum = 10
    markers = ("Årsredovisning 2013",)


class Plans(PdfListSpider):
    name = "revisorsinspektionen.plans"
    start_urls = (BASE + "strategisk-plan/",)
    links = "main a[href]"
    minimum = 2
    markers = ("2017-2021",)


class DatedReports(PdfListSpider):
    links = "main p a[href]"

    def record(self, response, link, url):
        label = text(link)
        date = re.search(r" \((\d{4}(?:-\d{2}-\d{2})?)\)\.?$", label)
        if date:
            return self.publication(
                response, url, label[: date.start()], label=label, issued=date[1]
            )
        return self.publication(response, url, label)

    def parse(self, response):
        yield from sorted(super().parse(response), key=lambda r: r.issued or "", reverse=True)


class Supervision(DatedReports):
    name = "revisorsinspektionen.supervision"
    start_urls = (BASE + "tematillsyn/",)
    minimum = 5
    markers = ("kommunala revisionen",)


class Statements(DatedReports):
    name = "revisorsinspektionen.statements"
    start_urls = (BASE + "allmanna-uttalanden/",)
    minimum = 4
    markers = ("Efterutdelning",)


class Responsibilities(PdfListSpider):
    name = "revisorsinspektionen.responsibilities"
    start_urls = (BASE + "revisornsansvar/",)
    links = "main .linklistblock__item a[href]"
    minimum = 4
    markers = ("20170101",)


class QualityReviews(PdfListSpider):
    name = "revisorsinspektionen.quality-reviews"
    start_urls = (BASE + "rapporter-fran-kvalitetskontroller/",)
    links = "main .linklistblock__item a[href]"
    minimum = 60
    markers = ("2010", "2024")

    def parse(self, response, archive=False):
        rows = list(super().parse(response))
        if not rows:
            raise ValueError(f"Missing quality reviews on {response.url}")
        if archive:
            yield from self.recent
            yield from rows
        else:
            self.recent = rows
            link = response.css('main a[href$="tidigare-ar/"]::attr(href)').get()
            if not link:
                raise ValueError("Missing quality review archive link")
            yield response.follow(link, self.parse, cb_kwargs={"archive": True})

    def record(self, response, link, url):
        label = text(link)
        year = link.xpath("normalize-space(preceding::h2[1])").get()
        if not re.fullmatch(r"\d{4}", year) or not label:
            raise ValueError(f"Missing quality review year or firm for {url}")
        firm = label if year in label else f"{label} {year}"
        return self.publication(
            response, url, f"Kvalitetskontroll – {firm}", label=label, issued=year
        )


COLLECTIONS = {
    "reports": Reports,
    "annual-accounts": AnnualAccounts,
    "plans": Plans,
    "supervision": Supervision,
    "quality-reviews": QualityReviews,
    "responsibilities": Responsibilities,
    "statements": Statements,
}
