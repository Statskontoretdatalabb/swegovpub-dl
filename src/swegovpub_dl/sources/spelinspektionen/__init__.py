from .._pdf import PdfListSpider, file_size, text


class Reports(PdfListSpider):
    name = "spelinspektionen.reports"
    start_urls = ("https://www.spelinspektionen.se/om-oss/rapporter--remissvar/",)
    links = "a.sp-documentlist__item-link[href]"
    minimum = 40
    markers = ("Remissvar", "SOU 2020:64")

    def record(self, response, link, url):
        return self.publication(
            response,
            url,
            text(link, ".sp-documentlist__item-link-text"),
            size=file_size(text(link.xpath("..")[0], ".sp-documentlist__item-info")),
        )


COLLECTIONS = {"reports": Reports}
