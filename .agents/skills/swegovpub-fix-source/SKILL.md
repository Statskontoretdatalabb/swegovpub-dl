---
name: swegovpub-fix-source
description: Diagnose and repair a failing swegovpub-dl source or collection, including missing publications, stale pagination, metadata drift, duplicate IDs and misleading success on blocked pages.
---

# Repair a publication source

Read AGENTS.md, the affected package README, checks and fixtures. Preserve the last good snapshot. Use a fresh path under catalogue/ for every candidate.

1. Check the Actions summary. Reproduce with offline tests and `uv run --locked swegovpub-dl SOURCE --collection NAME --check`. Inspect status, redirects and body. Challenge pages and JSON-RPC errors can return HTTP 200. Compare local and hosted access before changing selectors. Keep access failures visible.
2. Compare consecutive pages, distinct IDs and PDF URLs with earlier snapshots and independent listings, sitemaps or counts. Inspect sibling sections, archives, document search, assignments and cross-listed translations. Compare inline and linked attachments with detail pages. Distinguish missing attachment fields from empty arrays.
3. Capture a reduced failing fixture. Repair the smallest affected parser or navigation step. Preserve old valid cases, IDs and published identifiers. Replace a vanished reference check only with evidence and equally specific coverage.
4. Run AGENTS.md verification and the whole source's live check. Compare both `-o candidate.json` and `--minimal -o minimal.json` against prior records. Inspect descriptions, labels and resource lists even when Git is unchanged. Compare a full crawl with a refresh from the previous Parquet data. Bump the parser cache version when extraction changes. Check migration from renamed collections and explain unexpected removals or ID churn.
5. Report the cause and remaining limits. Report counts in chat. Follow the documentation limits in AGENTS.md. Only edit the source README for coverage changes. One linked bullet per collection, 15 words maximum. Keep investigation details out of Markdown.
