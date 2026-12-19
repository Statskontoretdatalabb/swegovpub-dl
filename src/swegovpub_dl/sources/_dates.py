import re

MONTHS = [
    "januari",
    "februari",
    "mars",
    "april",
    "maj",
    "juni",
    "juli",
    "augusti",
    "september",
    "oktober",
    "november",
    "december",
]


def publication_date(value: str) -> str | None:
    """Preserve the precision of a Swedish publication or revision date."""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return value
    month, _, year = value.partition(" ")
    if month in MONTHS and re.fullmatch(r"\d{4}", year):
        return f"{year}-{MONTHS.index(month) + 1:02}"
    return None
