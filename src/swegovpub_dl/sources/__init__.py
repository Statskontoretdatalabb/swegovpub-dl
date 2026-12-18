"""Each source owns one or more independent discovery paths."""

from . import skogsstyrelsen

SOURCES = {"skogsstyrelsen": skogsstyrelsen.COLLECTIONS}
