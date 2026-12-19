"""Each source owns one or more independent discovery paths."""

from . import (
    aklagarmyndigheten,
    ap2,
    arn,
    barnombudsmannen,
    ekobrottsmyndigheten,
    fra,
    iaf,
    mfof,
    revisorsinspektionen,
    skogsstyrelsen,
    spelinspektionen,
)

SOURCES = {
    "aklagarmyndigheten": aklagarmyndigheten.COLLECTIONS,
    "ap2": ap2.COLLECTIONS,
    "arn": arn.COLLECTIONS,
    "barnombudsmannen": barnombudsmannen.COLLECTIONS,
    "ekobrottsmyndigheten": ekobrottsmyndigheten.COLLECTIONS,
    "fra": fra.COLLECTIONS,
    "iaf": iaf.COLLECTIONS,
    "mfof": mfof.COLLECTIONS,
    "revisorsinspektionen": revisorsinspektionen.COLLECTIONS,
    "skogsstyrelsen": skogsstyrelsen.COLLECTIONS,
    "spelinspektionen": spelinspektionen.COLLECTIONS,
}


def available(source):
    """Include collections that require explicit selection."""
    return {**SOURCES[source], **OPTIONAL.get(source, {})}


OPTIONAL = {"revisorsinspektionen": {"praxis": revisorsinspektionen.Praxis}}


def select_records(source, earlier, current):
    """Apply source-specific cross-listing rules in registry order."""
    if source == "barnombudsmannen":
        return barnombudsmannen.select_records(earlier, current)
    return current
