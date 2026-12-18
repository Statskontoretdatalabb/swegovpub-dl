"""Printed series numbers use 2026-01, 2022 01 and 2001:8a formats."""

import re

from ...models import Publication

NUMBER = r"(\d{4})[-: ](\d+)([a-z]?)"


def series_order(record: Publication) -> tuple[int, int, str]:
    match = re.search(NUMBER, record.identifier or "", re.IGNORECASE)
    if not match:
        # Stable sorting keeps unnumbered items in listing order after this collection.
        return 10_000, 0, ""
    year, number, suffix = match.groups()
    return int(year), int(number), suffix.casefold()
