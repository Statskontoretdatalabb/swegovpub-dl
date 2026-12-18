"""Shared catalogue records. File acquisition happens downstream."""

from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class Resource:
    url: str
    label: str | None = None
    format: str = "application/pdf"
    reported_size: str | None = None


@dataclass(frozen=True)
class Publication:
    id: str
    source: str
    title: str
    context_url: str
    resources: tuple[Resource, ...]
    collection: str = "website"
    issued: str | None = None
    identifier: str | None = None
    language: str | None = None
    schema_version: int = 1
    creators: tuple[str, ...] = ()
    publisher: str | None = None
    description: str | None = None
    subjects: tuple[str, ...] = ()
    modified: str | None = None
    isbn: str | None = None
    issn: str | None = None
    article_number: str | None = None
    pages: int | None = None
    rights: str | None = None
    license: str | None = None
    raw_source_metadata: dict[str, str] = field(default_factory=dict)

    def to_dict(self, *, minimal: bool = False) -> dict:
        """Keep the public Git fields in a stable, human-readable order."""
        if not minimal:
            return asdict(self)
        fields = {
            "schema_version": self.schema_version,
            "id": self.id,
            "source": self.source,
            "collection": self.collection,
            "title": self.title,
            "identifier": self.identifier,
            "issued": self.issued,
            "language": self.language,
            "context_url": self.context_url,
            "resources": [{"url": r.url} for r in self.resources],
        }
        return {k: v for k, v in fields.items() if v}
