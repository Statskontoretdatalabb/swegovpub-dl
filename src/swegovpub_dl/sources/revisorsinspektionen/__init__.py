import re

from .._dates import publication_date
from .._pdf import PdfListSpider, text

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


COLLECTIONS = {"reports": Reports, "annual-accounts": AnnualAccounts}
