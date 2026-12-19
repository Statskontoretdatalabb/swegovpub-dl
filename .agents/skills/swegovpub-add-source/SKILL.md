---
name: swegovpub-add-source
description: Add a Swedish agency or a new publication collection to swegovpub-dl. Use for discovery, metadata mapping, offline fixtures and live coverage checks.
---

# Add a publication source

Read AGENTS.md and the nearest source package and tests.

1. Trace the newest and oldest entries. Check sibling sections, previous sites, shops, annual accounts, consultation responses and government assignments, including ongoing work. Check the registry for overlap. Keep independently failing catalogues as separate collections of the same agency.
2. Inspect actual responses, robots rules and regional restrictions. Compare listings, sitemaps, document search and public APIs by distinct ID and PDF URL. Sample detail pages for indirect reports, inline attachments and forms. Check alternate paths, cross-listed items and attachments outside obvious categories. Prefer the fewest requests that reproduce the full set.
3. Verify pagination with a small page size and a second page. Check a larger limit against that baseline. Advance by returned items, including products without PDFs. Reject API errors, repeated pages and premature termination. Compare with an independent count when available.
4. Follow src/swegovpub_dl/sources/skogsstyrelsen/. Register COLLECTIONS and the source. Extract evidence-backed Dublin Core fields, labels and stable IDs. Keep distinct editions and multiple resources. Distinguish issue dates from reporting periods, file versions and page updates. Never infer language from the UI. Keep source-specific extras small and free of credentials.
5. Add check(records) for representative historical entries and coverage. Test reduced responses offline, including continuation, termination, ambiguous labels and failure. Avoid exact live totals. Test cold and incremental runs, including changed pages, missing timestamps and empty results. Compare them by ID, metadata and order.
6. Run AGENTS.md checks and compare both exports. Report counts in chat. Follow the documentation limits in AGENTS.md. Only edit the source README for coverage changes. One linked bullet per collection, 15 words maximum. Keep investigation details out of Markdown.
