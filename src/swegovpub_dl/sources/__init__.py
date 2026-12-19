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
