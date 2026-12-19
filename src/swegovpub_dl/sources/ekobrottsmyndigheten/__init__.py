import re
from hashlib import sha256

from .._pdf import PdfListSpider, text

BASE = "https://www.ekobrottsmyndigheten.se/om-oss/publikationer/"


class Downloads(PdfListSpider):
    links = "a.download__file[href]"

    @staticmethod
    def order(record):
        return record.issued or ""

    def parse(self, response):
        yield from sorted(super().parse(response), key=self.order, reverse=True)

    def record(self, response, link, url):
        label = text(link, ".file-item-title")
        # The archive sometimes prints the entire caption twice without a space.
        title = re.sub(r"^(.+)\1$", r"\1", label)
        number = re.match(r"(?:Rätts-PM |Åklagarväsendets rapport |ARF \()\d{4}:\d+\)?", title)
        issued = None
        if number:
            issued = re.search(r"\d{4}", number[0])[0]
        elif year := re.search(
            r"(?:, |lägesbild |rapport )((?:19|20)\d{2})$", title, re.IGNORECASE
        ):
            issued = year[1]
        return self.publication(
            response,
            url,
            title,
            label=label,
            issued=issued,
            size=text(link, ".download__filesize") or None,
            identifier=number[0] if number else None,
        )


class Reports(Downloads):
    name = "ekobrottsmyndigheten.reports"
    start_urls = (BASE + "rapporter/",)
    minimum = 24
    markers = ("2016-2018",)

    @staticmethod
    def order(record):
        # The reporting period is useful for sorting even if the release date is unknown.
        if record.issued:
            return record.issued
        year = re.search(r"^Årsrapport (\d{4})\b| ((?:19|20)\d{2})$", record.title)
        return (year[1] or year[2]) if year else ""


class Guides(Downloads):
    name = "ekobrottsmyndigheten.guides"
    start_urls = (BASE + "guider-och-vagledningar/",)
    minimum = 10
    markers = ("Bokföringsnämndens vägledning",)


class Memoranda(Downloads):
    name = "ekobrottsmyndigheten.memoranda"
    start_urls = (BASE + "arfar-promemorier/",)
    minimum = 8
    markers = ("rapport 1997:6",)


class Accounts(Downloads):
    name = "ekobrottsmyndigheten.accounts"
    start_urls = ("https://www.ekobrottsmyndigheten.se/om-oss/vart-uppdrag/",)
    minimum = 4
    markers = ("Årsredovisning", "Budgetunderlag")


class Consultations(Downloads):
    name = "ekobrottsmyndigheten.consultations"
    start_urls = (BASE + "remisser-och-yttranden/",)
    minimum = 150
    markers = ("Yttrande",)

    def record(self, response, link, url):
        label = text(link, ".file-item-title")
        date = link.css("time.download__date::attr(datetime)").get()
        prefix = re.match(r"(\d{4}-\d{2}-\d{2})\s+", label)
        issued = prefix[1] if prefix else date
        # Two distinct responses point to the same PDF on the agency site.
        key = sha256(f"{url}\n{label}".encode()).hexdigest()
        return self.publication(
            response,
            url,
            label[prefix.end() :] if prefix else label,
            key=key,
            label=label,
            issued=issued,
            size=text(link, ".download__filesize") or None,
            raw_source_metadata={"listing_date": date} if date and date != issued else {},
        )


COLLECTIONS = {
    "reports": Reports,
    "guides": Guides,
    "memoranda": Memoranda,
    "accounts": Accounts,
    "consultations": Consultations,
}
