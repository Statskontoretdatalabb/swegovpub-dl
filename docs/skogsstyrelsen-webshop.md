# Skogsstyrelsen webshop discovery

18 December 2026 · Local comparison of the public storefront, sitemap and Abicart API

**Recommendation.** Use a single paginated shop catalogue for both historical series and other PDF publications. Keep the [current website](https://www.skogsstyrelsen.se/om-oss/rapporter-bocker-och-broschyrer/) as a separate discovery path. Cross-check the webshop against its [sitemap index](https://shop.skogsstyrelsen.se/sitemap.xml) periodically.

## Coverage

The [publications page](https://shop.skogsstyrelsen.se/sv/publikationer/) groups the historical reports and Meddelanden. The table counts distinct product IDs and advertised attachment URLs. These are observations from one run.

| Set | Articles | Articles with a PDF | PDF URLs |
| --- | ---: | ---: | ---: |
| Rapporter | 242 | 239 | 239 |
| Meddelanden | 93 | 93 | 94 |
| Other shop sections | 62 | 37 | 37 |
| Whole shop | 397 | 369 | 370 |

- The sitemap and unfiltered API returned exactly the same 397 product URLs. The original path filter missed [Rapport 2002:10](https://shop.skogsstyrelsen.se/sv/publications/a-comparison-between-national-forest-programmes-of-som-eu-member.html) because its URL uses `/sv/publications/`. Its membership in Rapporter is visible through the API.
- The two series contained 335 distinct IDs. All 335 matched the unfiltered API with identical requested fields. The remaining 37 PDFs came from 18 folder entries, 17 brochures, one book and one entry directly under Böcker & broschyrer.
- [Meddelande 2008:2](https://shop.skogsstyrelsen.se/sv/publikationer/meddelanden/rekommendationer-vid-uttag-av-avverkningsrester-och-askaterforin.html) had two PDFs. Keep both resources on one record. Reports 1992:3, 2009:2 and 2015:9 had empty attachment arrays and no visible download links on their detail pages. Account for these separately from failed requests.
- Four sampled attachment URLs returned PDF signatures in fresh clients. The 370 URLs had no exact matches in the current 166-link website snapshot. Content hashes and full file availability were outside this test.

## Pagination

The storefront calls [Abicart Article.list](https://developer.abicart.se/api-classes/Article/) with 48 articles per page. The first page omits the offset. Rapporter used offsets 0, 48, 96, 144, 192 and 240, with two articles on the final page. Meddelanden used 0 and 48, with 45 on the final page.

The [JSON-RPC](https://developer.abicart.se/general/JsonRpc/) endpoint tested was `https://shop.skogsstyrelsen.se/backend/jsonrpc/v1?webshop=9098&auth=&session=&language=sv&vat_country=GB`. The shop's [robots.txt](https://shop.skogsstyrelsen.se/robots.txt) excludes `/backend/`. Direct public API calls were tested for this comparison. The spider exempts only the count/list POST and disables redirects for it.

Use HTTP POST with JSON. The storefront does not request attachments on its listing pages. Adding the field to the first parameter returned them directly, without following each product URL.

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "Article.list",
  "params": [
    {
      "uid": true,
      "name": "sv",
      "articleNumber": true,
      "url": "sv",
      "attachments": true,
      "introductionText": "sv",
      "description": "sv"
    },
    {"descending": true, "sort": "created", "offset": 0, "limit": 500}
  ]
}
```

With a limit of 500, one request returned all 397 articles. Every requested field matched the four-page test at a limit of 100 (100, 100, 100 and 97 articles), including all 370 distinct PDF URLs.

Use `Article.count` with `params: [{}]` to obtain the expected unfiltered count. If more records remain, advance by the returned page length. Check for JSON-RPC errors even on HTTP 200. Fail on an early empty page, duplicate IDs, or a mismatch between distinct IDs and the count. Recheck if the catalogue changes mid-run.

To reproduce a category, add `"filters": {"/showInArticlegroups": {"containsAny": [534077]}}` to the second parameter for Rapporter. Replace 534077 with 534056 for Meddelanden. Pass that same filter object directly as the first argument to `Article.count`. The category is a membership, so testing the primary group alone can lose cross-listed records.

Use the shop number and article UID together as the source key, `url.sv` for the context page and `attachments[].url` for the file links. Preserve the published series designation. Shop creation dates describe catalogue activity and are unreliable as publication dates.
