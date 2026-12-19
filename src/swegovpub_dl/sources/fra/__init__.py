import re
from dataclasses import replace

from .._pdf import SitevisionSpider, text

BASE = "https://www.fra.se/nyheter/"


class Publications(SitevisionSpider):
    name = "fra.publications"
    start_urls = (BASE + "publikationer.4.55af049f184e92956c42da2.html",)
    links = "main p.normal a[href]"
    minimum = 7
    markers = ("FRA:s historia", "A Brief History", "Del 2")

    def record(self, response, link, url):
        item = super().record(response, link, url)
        title = text(link.xpath("preceding::h2[1]")[0])
        subtitle = link.xpath("normalize-space(../preceding-sibling::p[1])").get()
        if subtitle.startswith("- "):
            title += " " + subtitle
        return replace(item, title=title)


class AnnualReports(SitevisionSpider):
    name = "fra.annual-reports"
    publisher = "Försvarets radioanstalt"
    start_urls = (BASE + "arsrapporter.4.55af049f184e92956c42a87.html",)
    links = "main p.normal a[href]"
    minimum = 14
    markers = ("2010", "2020")

    def parse(self, response):
        reports = {}
        for item in super().parse(response):
            resource = item.resources[0]
            match = re.search(r"för (\d{4})", resource.label)
            if not match:
                raise ValueError(f"Missing annual report year for {resource.url}")
            year = match[1]
            if year not in reports:
                reports[year] = replace(
                    item, id=f"fra:annual-reports:{year}", title=f"Årsrapport för {year}"
                )
            else:
                report = reports[year]
                # Both 2024 labels currently point to the same file.
                if all(r.url != resource.url for r in report.resources):
                    reports[year] = replace(report, resources=report.resources + (resource,))
        yield from reports.values()


COLLECTIONS = {"publications": Publications, "annual-reports": AnnualReports}
