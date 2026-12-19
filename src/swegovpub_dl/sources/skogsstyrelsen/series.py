"""Printed series numbers use 2026-01, 2022 01 and 2001:8a formats."""

import re
from typing import NamedTuple

from ...models import Publication

NUMBER = r"(?P<year>\d{4})[-: ](?P<number>\d{1,3})(?P<part>[a-z]?)"
# The webshop spells one series label "Rappport".
SERIES = re.compile(rf"\b(?P<series>Rappp?ort|Meddelande)\s+{NUMBER}\b", re.IGNORECASE)


class ReportId(NamedTuple):
    year: int
    number: int
    part: str

    @classmethod
    def from_match(cls, match: re.Match[str]) -> "ReportId":
        return cls(int(match["year"]), int(match["number"]), match["part"].casefold())

    def __str__(self) -> str:
        return f"{self.year}:{self.number:02d}{self.part}"


def parse_report_id(identifier: str | None) -> ReportId | None:
    """Parse a printed designation or bare number, independently of the edition."""
    if not identifier:
        return None
    match = SERIES.fullmatch(identifier) or re.fullmatch(NUMBER, identifier, re.IGNORECASE)
    return ReportId.from_match(match) if match else None


def normalized_identifier(match: re.Match[str] | None) -> str | None:
    if not match:
        return None
    series = "Meddelande" if match["series"].casefold() == "meddelande" else "Rapport"
    return f"{series} {ReportId.from_match(match)}"


def series_order(record: Publication) -> tuple[bool, ReportId | None]:
    # Stable sorting keeps ties and unnumbered entries in their original relative order.
    number = parse_report_id(record.identifier)
    return number is not None, number
