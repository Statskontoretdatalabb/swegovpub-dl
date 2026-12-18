---
name: swegovpub-add-source
description: Add a Swedish agency or a new publication collection to swegovpub-dl. Use for discovery, metadata mapping, offline fixtures and live coverage checks.
---

# Add a publication source

Read AGENTS.md and the nearest source package and tests. Check docs/agency-study.md for prior access or coverage findings.

1. Trace the newest and oldest publications. Follow links to previous sites, shops, archives and other series. Check the registry for overlap. Keep independently failing catalogues as separate collections of the same agency.
2. Inspect actual responses, robots rules and regional restrictions. Compare listings, sitemaps and public APIs by distinct ID and PDF URLs. Check alternate paths, cross-listed items and attachments outside obvious categories. Prefer the fewest requests that reproduce the full set.
3. Verify pagination with a small page size and a second page. Check a larger limit against that baseline. Advance by returned items, including products without PDFs. Reject API errors, repeated pages and premature termination. Compare with an independent count when available.
4. Follow src/swegovpub_dl/sources/skogsstyrelsen/. Register COLLECTIONS and the source. Extract evidence-backed Dublin Core fields, labels and stable IDs. Keep distinct editions and multiple resources. Do not infer issue dates from shop timestamps or language from the UI. Keep source-specific extras small and free of credentials.
5. Add check(records) for representative historical entries and coverage. Test reduced responses offline, including continuation, termination, ambiguous labels and failure. Avoid exact live totals.
6. Run AGENTS.md checks. Compare full and minimal exports on unchanged input. Report live counts and omissions. Put a brief coverage note in the source README. The registry drives checks and publishing automatically.
