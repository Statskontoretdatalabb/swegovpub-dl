# Working on swegovpub-dl

## Documentation limits

Write the minimum needed to use the result. Stay below these limits.

- Root `README.md` — 60 words of prose maximum. One pitch, data links, one CLI
  example and one Python example. No internals, setup guides or source list.
  Leave it alone when adding or fixing a source.
- `src/swegovpub_dl/sources/<source>/README.md` — the only place for source
  documentation. Agency name, then one linked bullet per collection, at most
  15 words each. Say what users can find. Mention a gap only if it affects coverage.
- `docs/` — shared implementation or operation instructions only, at most
  150 words per topic. Never put agency notes, comparisons or crawl studies here.
- Keep parser details, robots rules, API calls and pagination in code and tests.
  Report investigation notes and counts in chat. Never add a separate write-up.

Before committing, check the changed Markdown against these limits. Count visible
text, excluding headings, URLs and code blocks. Remove repetition.

## Source work

Use [add-source](.agents/skills/swegovpub-add-source/SKILL.md) or
[fix-source](.agents/skills/swegovpub-fix-source/SKILL.md). Follow the
[Skogsstyrelsen example](src/swegovpub_dl/sources/skogsstyrelsen/).

- Register each agency's package under src/swegovpub_dl/sources/ in SOURCES.
  Its COLLECTIONS maps stable names to spiders. Separate independently failing
  catalogues within an agency. Register opt-in collections in OPTIONAL instead.
  Keep selectors, navigation, audits and checks local.
- Emit records in listing order, even when detail requests complete out of order.
  Preserve collection order and use stable IDs for matching only. For dated
  series, sort newest first with stable ties. Keep undated entries in source order.
- Schedule requests through Scrapy. Prefer public feeds or APIs to browsers.
  Keep TLS verification, throttling and robots enabled. Never broaden exceptions.
- Keep discovery independent of publishing. Leave PDF acquisition, hashing,
  deduplication and text extraction downstream.
- Yield typed Publication objects. Prefer stable source IDs. Preserve editions,
  printed identifiers, file labels and meaningful query parameters. Require absolute
  HTTP(S) URLs. Keep unknown fields empty and distinguish page metadata from publication metadata.
- Keep imports side-effect free and parsers testable offline. Each spider's
  check(records) raises ValueError on suspect coverage. Fail incomplete pagination,
  request errors, challenge pages and conflicting IDs. Never silently truncate.
- Keep minimal JSON fields explicitly allowlisted. Coordinate model changes with
  [swegovpub-catalogue](https://github.com/Statskontoretdatalabb/swegovpub-catalogue),
  which owns the Parquet schema, publication tests and daily refresh.
- Incremental spiders can reuse a complete page only when its sitemap stamp and
  parser version match. Verify listing membership and order on every run.
  Store empty-page markers in Parquet metadata. Keep uncached discovery working.
  Declare replaced collections in `supersedes` and verify migration before publishing.

## Verification

```sh
uv run --locked ruff check
uv run --locked ruff format --check
uv run --locked pytest -q
uv build
```

Keep tests offline. Run `uv run --locked swegovpub-dl SOURCE --check` separately
for live verification. Use `--collection NAME` to isolate a failure. Report counts
and any limits. Use fresh paths under ignored catalogue/ for candidate exports.
