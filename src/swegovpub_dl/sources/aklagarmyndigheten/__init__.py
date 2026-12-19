import re

from .._pdf import PdfListSpider, file_size, text


class Reports(PdfListSpider):
    name = "aklagarmyndigheten.reports"
    start_urls = ("https://www.aklagare.se/om-oss/dokument/rapporter/",)
    links = "ul.js-documents-list li a.group[href]"
    minimum = 95
    markers = ("riksenheten för polismål 2011", "Tillsynsrapport 2013:02")

    def record(self, response, link, url):
        title = text(link, "h2")
        number = re.match(r"Tillsynsrapport \d{4}:\d+", title)
        return self.publication(
            response,
            url,
            title,
            issued=link.css("time::attr(datetime)").get(),
            identifier=number[0] if number else None,
            size=file_size(text(link, "p")),
        )


COLLECTIONS = {"reports": Reports}
