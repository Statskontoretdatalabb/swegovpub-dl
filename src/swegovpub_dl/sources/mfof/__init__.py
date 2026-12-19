from .._pdf import SitevisionSpider


class Reports(SitevisionSpider):
    name = "mfof.reports"
    start_urls = ("https://www.mfof.se/publikationer/rapporter-och-kunskapsunderlag",)
    links = ".sv-collapsible-content a[href]"
    minimum = 12
    markers = ("Samarbetssamtal", "Nationell kontaktpunkt")


COLLECTIONS = {"reports": Reports}
