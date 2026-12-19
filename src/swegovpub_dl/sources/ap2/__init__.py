from .._pdf import PdfListSpider, text


class Reports(PdfListSpider):
    name = "ap2.reports"
    start_urls = ("https://ap2.se/nyheter-rapporter/rapporter/",)
    links = "main a[href]"
    minimum = 65
    markers = ("Årsredovisning 2000", "Halvårsrapport")

    def record(self, response, link, url):
        title = text(link, "h3") or link.attrib.get("aria-label") or text(link)
        return self.publication(
            response,
            url,
            title.removesuffix(" (PDF)"),
            label=title,
            description=text(link, "p") or None,
        )


COLLECTIONS = {"reports": Reports}
