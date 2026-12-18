"""One source with independently checked website and shop collections."""

from .webshop import WebshopSpider
from .website import WebsiteSpider, parse_listing

__all__ = ["COLLECTIONS", "parse_listing"]

COLLECTIONS = {"webshop": WebshopSpider, "website": WebsiteSpider}
