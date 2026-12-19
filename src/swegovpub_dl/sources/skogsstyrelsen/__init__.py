"""One source with independently checked website and shop collections."""

from .series import ReportId, parse_report_id
from .webshop import WebshopSpider
from .website import WebsiteSpider, parse_listing

__all__ = ["COLLECTIONS", "ReportId", "parse_listing", "parse_report_id"]

COLLECTIONS = {"website": WebsiteSpider, "webshop": WebshopSpider}
