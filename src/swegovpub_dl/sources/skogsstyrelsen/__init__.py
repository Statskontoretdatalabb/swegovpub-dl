"""Discover Skogsstyrelsen publications."""

from .website import WebsiteSpider, parse_listing

__all__ = ["COLLECTIONS", "parse_listing"]

COLLECTIONS = {"website": WebsiteSpider}
