# Can we separate agency discovery from PDF acquisition?

Field study · 17 December 2026 · Ten Swedish government agencies

**Yes, with a way to record incomplete discovery.** Eight agencies yielded at least one PDF link that worked in a fresh HTTP client. Seven of those eight also yielded the same sampled links in Scrapy. Bolagsverket challenged Scrapy. Konsumentverket exposed a download endpoint whose response was blocked in the independent client. At PTS, the sampled detail page itself was blocked.

Start with **Skogsstyrelsen** for a single-page source and **Brå** for a sitemap and rich detail pages. Keep Statskontoret available as a locally run source. The study does not establish which sites work from GitHub-hosted runners.

## What was tested

I sampled official report and publication sections, intentionally including several different catalogue designs. Counts below describe the responses observed during this study. They do not measure the agencies' entire output.

- I inspected robots rules and public listings with curl and parsed the returned HTML and XML. I repeated the entry requests with Scrapy 2.20.0 on Python 3.14, respecting robots rules, limiting concurrency to one request per domain and disabling retries for the comparison. Neither client rendered JavaScript.
- I checked selected report pages, pagination and sitemaps. The Scrapy detail checks used known URLs from the study to isolate access from link discovery. These were probes, not ten implemented spiders.
- I requested bytes 0–1023 of one candidate per agency where a file URL was found. The client started without cookies or a referring page and stopped reading after 1 KiB. A PDF result means the response began with `%PDF-`. No full file integrity, permanence or content equivalence was tested.
- Both clients ran locally. Regional access, scheduled reliability and long-term changes need separate checks. A difference between clients in these runs does not prove what caused it.

## Results by agency

| Agency and entry page | Discovery evidence | Sample handoff | Implication |
|---|---|---|---|
| [Skogsstyrelsen](https://www.skogsstyrelsen.se/om-oss/rapporter-bocker-och-broschyrer/) | Both clients found the same 165 distinct PDF links on one page. Earlier reports are linked separately. | 206 PDF | Recheck the full page. Keep original labels, series, number and language evidence. |
| [Bolagsverket](https://bolagsverket.se/omoss/varverksamhet/rapporter.2183.html) | curl found 12 PDF links in year tables. Scrapy received a human verification page with HTTP 200. | 200 PDF | Preserve table descriptions. A challenge must leave the previous catalogue intact. |
| [Statskontoret](https://www.statskontoret.se/uppdrag-och-rapporter/rapporter/) | [Report RSS](https://www.statskontoret.se/Specialsidor/RSS/statskontoret---rapporter/) contained 1,166 distinct links, including all 40 results from the first two search pages. | 206 PDF | Use RSS for discovery and detail pages for files and report numbers. Treat live access as region-dependent. |
| [Naturvårdsverket](https://www.naturvardsverket.se/publikationer) | 12 visible publication cards. [Sitemap](https://www.naturvardsverket.se/sitemap.xml) had 761 candidate detail paths. | 206 PDF | [Sample](https://www.naturvardsverket.se/publikationer/7200/978-91-620-7235-3) exposed ISBN, release date, authors and page count. [DiVA](https://www.naturvardsverket.se/verktyg-och-tjanster/data-databaser-och-sokregister/naturvardsverkets-oppna-rapportarkiv---diva) covers a broader archive. |
| [Brå](https://bra.se/rapporter) | The bare listing had no report results. [Wildcard search](https://bra.se/rapporter?query=%2A) yielded seven distinct report links. [Sitemap index](https://bra.se/sitemapindex.xml) led to 941 archive URLs. | 200 PDF | [Sample](https://bra.se/rapporter/arkiv/2026-12-03-polisanmalda-hatbrott-som-inte-fangas-upp-i-hatbrottsstatistiken) exposed a URN, author, series number, date and an additional XLSX. Select the primary PDF by context. |
| [IFAU](https://www.ifau.se/Forskning/Publikationer/Rapporter/2026/) | Ten direct PDFs and detail pages on the first annual listing page. [Sitemap](https://www.ifau.se/sitemap.xml) had 584 matching report paths. | 206 PDF | [Detail pages](https://www.ifau.se/Forskning/Publikationer/Rapporter/2026/kan-distansarbete-vidga-foretagens-rekrytering/) expose citation tags for author, title, report number, date, abstract and PDF URL. |
| [Folkhälsomyndigheten](https://www.folkhalsomyndigheten.se/publikationer-och-material/publikationer/) | Two pages yielded 25 distinct links each with no overlap. [Sitemap](https://www.folkhalsomyndigheten.se/sitemap.xml) had 1,229 candidate archive paths. | 206 PDF | [Sample](https://www.folkhalsomyndigheten.se/publikationer-och-material/publikationsarkiv/r/rorelseframjande-samhallsplanering/) exposed an article number and two links to the same file. Deduplicate within a record. |
| [Boverket](https://www.boverket.se/sv/om-boverket/publikationer/) | Ten direct PDFs on the listing. [Sitemap](https://www.boverket.se/sitemap.xml) had 351 Swedish publication paths containing a year. | 206 PDF | [Sample](https://www.boverket.se/sv/om-boverket/publikationer/2026/geoteknisk-sakerhet-i-fysisk-planering/) exposed ISBN, report number, year and pages. Respect the [10-second delay and query exclusions](https://www.boverket.se/robots.txt). |
| [Konsumentverket](https://publikationer.konsumentverket.se/filtrera-fram-rapporter) | curl received 403. Scrapy read the listing and two detail pages. The [recent report](https://publikationer.konsumentverket.se/produkter-och-tjanster/reklam-och-marknadsforing/rapport-20263-marknadsforing-via-influencers) offered an extensionless download ending in `/2799/view`. | 403 HTML | Preserve the advertised URL and label. The acquisition project should record a blocked attempt. File type remains unverified. |
| [PTS](https://www.pts.se/Dokument/Rapporter/) | The listing contained 57 links in the main content. Both clients received HTTP 200 with a browser check on the [selected detail page](https://www.pts.se/internet-och-telefoni/bredband/smahusagares-preferenser-och-beslutsfaktorer-for-fiber-pts-er-202620/). | No URL resolved | Record a discovery failure and retain the landing page for retry. Do not treat it as an intentional HTML-only publication. |

Six of the eight PDF responses respected the range request. Brå and Bolagsverket returned 200, so the client must enforce its own read limit. All eight provided Last-Modified and six provided ETags. These are useful acquisition hints. A later full download is required to establish a content hash.

## Changes to the proposed design

### 1. Separate record identity from bibliographic identifiers

Skogsstyrelsen publishes Swedish and English files with the same report number for both 2023-10 and 2023-16. Older labels use different separators and some belong to the Meddelande series. Only 95 of 165 labels matched a simple Rapport YYYY-NN or YYYY:NN pattern.

Prefer a stable source record ID, then a canonical detail URL. On shared listing pages, keep distinct source entries using a stable link key when available, falling back to the exact resolved file URL. This fallback may split a moved file into two entries. Preserve both until there is evidence for merging. Never discard an entry just because another one shares its report number.

### 2. Preserve context at the right level

- Keep the listing URL, optional detail URL and the page on which each file link appeared. Preserve labels and reported formats separately from verified file properties.
- Bolagsverket's listing declares HTML as its Dublin Core format and the site root as its identifier. Both describe the webpage. Its table also includes work by other organisations. Do not propagate page metadata to every document or equate host and creator.
- Extract DCMI and citation tags where applicable, alongside visible publication fields. Allow multiple identifiers, ordered resources and dates with year-only precision. Leave unknown fields empty.
- An explicit download link can lack a file extension. Keep enough evidence to identify PDF candidates and leave final validation to acquisition.

### 3. Combine historical and recent discovery

The first IFAU and Folkhälsomyndigheten records, both published on the study date, were absent from their respective sitemap snapshots. At Naturvårdsverket, 755 of 761 matching URLs had the same last-modified day. At Statskontoret, all 1,166 Atom update timestamps equalled their RSS publication dates. These signals cannot reliably identify every edit.

Use simple full scans for compact listings. For large sites, combine sitemap backfills with an overlapping scan of recent listings and periodic rechecks of older detail pages. Compare normalised content before writing Git changes. [Boverket's withdrawn catalogue](https://www.boverket.se/sv/om-boverket/publikationer/avpublicerade-publikationer/) illustrates why evidence of withdrawal is useful. A missing link during a partial crawl is insufficient.

### 4. Keep each source independently publishable

Use Scrapy for requests, throttling and source callbacks. Keep parsing functions and publication records independently testable. Run offline fixture tests on pull requests. Test live access from the actual runner before enabling scheduled publication for a source.

For each source, check the listing structure, one stable detail page where relevant, expected identifiers and at least one credible resource. Treat challenge pages, unexpected empty results and incomplete pagination as failed checks. Stage each source separately and retain the last good records of a failed collection. An unavailable source should not block other agencies. Track operational failures in run reports without rewriting unchanged catalogue rows.

Keep full downloads, retries across acquisition runs, file hashes, byte counts and PDF dataset destinations in the second project. It can pin a catalogue commit and consume the same records regardless of where discovery ran.

## Suggested pilot sequence

1. **Skogsstyrelsen** exercises the single-page case. Check that both language variants survive, older labels remain discoverable and repeated runs on the same input produce identical JSONL.
2. **Brå** exercises compressed sitemaps, detail parsing, structured identifiers and file roles. Verify that the related spreadsheet is excluded from PDF output.
3. **Statskontoret** exercises RSS and regional execution. Compare RSS against the paginated search used by the existing Athena importer. Keep its STK, ESV and OOS series distinctions and resolve the primary download on each detail page. Verify live access from an appropriate network before scheduling.
