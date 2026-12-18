# Working on swegovpub-dl

Keep the root README short and focused on reusing data and the package. Put
implementation details in docs/ and a few lines of coverage and caveats in each
source's README.md. Keep discovery independent of publishing. PDF acquisition,
bytes, content hashes, duplicate and failure ledgers, and text extraction belong downstream.

## Source work

Use [add-source](.agents/skills/swegovpub-add-source/SKILL.md) or
[fix-source](.agents/skills/swegovpub-fix-source/SKILL.md). Follow the
[Skogsstyrelsen example](src/swegovpub_dl/sources/skogsstyrelsen/).

- Register each agency's package under src/swegovpub_dl/sources/ in SOURCES.
  Its COLLECTIONS maps stable names to spiders. Separate independently failing
  catalogues within an agency. Keep selectors, navigation and checks local.
- Schedule requests through Scrapy. Prefer public feeds or APIs to browsers.
  Keep TLS verification, throttling and robots enabled. The only approved robots
  exception is the public Skogsstyrelsen shop count/list POST, without redirects.
- Yield typed Publication objects. Prefer stable source IDs. Preserve editions,
  printed identifiers, file labels and meaningful query parameters. Require absolute
  HTTP(S) URLs. Keep unknown fields empty and distinguish page metadata from publication metadata.
- Keep imports side-effect free and parsers testable offline. Each spider's
  check(records) raises ValueError on suspect coverage. Fail incomplete pagination,
  request errors, challenge pages and conflicting IDs. Never silently truncate.
- Keep Git fields explicitly allowlisted. Update the Parquet schema and round-trip
  tests with model changes. See [publishing](docs/publishing.md) for recovery.

## Verification

```sh
uv run --locked --group publishing ruff check
uv run --locked --group publishing ruff format --check
uv run --locked --group publishing pytest -q
uv build
```

Keep tests offline. Run `uv run --locked swegovpub-dl SOURCE --check` separately
for live verification. Use `--collection NAME` to isolate a failure. Report counts
and any limits. Use fresh paths under ignored catalogue/ for candidate exports.
