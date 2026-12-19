import re

from .._pdf import PdfListSpider, text

BASE = "https://www.ekobrottsmyndigheten.se/om-oss/publikationer/"


class Downloads(PdfListSpider):
    links = "a.download__file[href]"

    def record(self, response, link, url):
        label = text(link, ".file-item-title")
        # The archive sometimes prints the entire caption twice without a space.
        title = re.sub(r"^(.+)\1$", r"\1", label)
        number = re.match(r"(?:Rätts-PM |Åklagarväsendets rapport |ARF \()\d{4}:\d+\)?", title)
        return self.publication(
            response,
            url,
            title,
            label=label,
            size=text(link, ".download__filesize") or None,
            identifier=number[0] if number else None,
        )


class Reports(Downloads):
    name = "ekobrottsmyndigheten.reports"
    start_urls = (BASE + "rapporter/",)
    minimum = 24
    markers = ("2016-2018",)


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


COLLECTIONS = {"reports": Reports, "guides": Guides, "memoranda": Memoranda}
