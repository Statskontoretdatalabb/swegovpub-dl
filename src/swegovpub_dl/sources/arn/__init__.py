import re

from .._pdf import PdfListSpider, text


class AnnualAccounts(PdfListSpider):
    name = "arn.annual-accounts"
    publisher = "Allmänna reklamationsnämnden"
    start_urls = ("https://www.arn.se/om-arn/arsredovisning/",)
    links = "div.t-rte p a[href]"
    minimum = 10
    markers = ("Årsredovisning 2014",)

    def record(self, response, link, url):
        title = text(link)
        year = re.search(r"årsredovisning (\d{4})$", title, re.IGNORECASE)
        return self.publication(response, url, title, key=year[1] if year else None)


COLLECTIONS = {"annual-accounts": AnnualAccounts}
