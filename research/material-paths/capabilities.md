# Can patents guide a search for production capabilities?

Use patent metadata to decide which companies to read about. Require separate evidence before naming a plant or connecting two operations. The [graph builder](capabilities.py) keeps these steps separate.

## A link with two sources

[Hexcel Decatur](https://www.hexcel.com/contact-us/hexcel-sdecatur/) describes producing polyacrylonitrile (PAN) precursor and sending it to its Salt Lake City operation. [Hexcel West Valley City](https://www.hexcel.com/contact-us/hexcel-salt-lake-city/) identifies Decatur as the origin and describes oxidation and carbonization into carbon fiber. These are two accounts from the same company. The route has no observed quantities or shipment dates.

The [new claims](process-claims.json) and [earlier Boeing examples](site-claims.json) yield 17 operation descriptions across six geographic scopes and 14 process labels. Regions and cities overlap. Each operation is keyed by company, scope, product and step. In the private DuckDB session, query these relations after calling `build`.

| Relation | Interpretation |
| --- | --- |
| `operations`, `site_edges` | Cited descriptions and sequence, including intermediate steps when documented |
| `shipments` | Same company, explicit destination and matching input at that location, with both sources |
| `applications`, `filing_topics` | First applicant key, filing ID, first CPC subclass and title matches |
| `review` | Potential topic overlap for investigation. A count is company-wide, even if displayed beside a site. |

The [inventory graph](recipes.md) still has no resolved link between a modeled unit process and a specific factory. Common materials alone do not establish a customer.

## How much is visible in titles?

The [2025 filing partition](../../data/collections/patents-v1.json) is a third-party snapshot. Of 280,574 applications, 267,255 have usable first-applicant names, yielding 50,018 normalized labels. These can include people, spelling variants and unrelated organizations sharing a name. Only 191,270 records have a usable first CPC subclass. Eight English topic patterns match 3,058 named applications. The compact projection contains no abstracts, claims or plant addresses. The upstream archive also has assignment and address fields. Correspondence or registration addresses need separate interpretation.

| Selected label group | Filings | With first subclass | With a topic |
| --- | ---: | ---: | ---: |
| The Boeing Company | 174 | 151 | 9 |
| Selected Airbus civil applicants | 279 | 272 | 9 |
| Hexcel Composites Limited | 3 | 2 | 1 |

The [explicit name list](capabilities.py) groups labels for reading. The two further Boeing substring matches were Aurora Flight Sciences. No ownership inference or UEI merge follows. The [Hexcel welding application](https://patents.google.com/patent/US20260008236A1/en) illustrates a date issue. The mirror records May 2025 for application 19/128,125 while the international filing dates to 2023. The partition cannot date invention or plant commissioning.

Three operations had directly comparable vocabulary across four claims. [Boeing South Carolina](https://www.boeing.com/company/global-presence/united-states/south-carolina) describes fiber placement and curing. [Airbus Kinston](https://www.airbus.com/en/newsroom/stories/2026-07-airbus-across-america-how-kinston-north-carolina-supports-the-a350s-success) describes drilling and autoclave curing. Both applicant groups had a curing title. Neither Boeing fiber placement nor Airbus drilling matched our respective title screens. Even the [Boeing curing record](https://patents.google.com/patent/US20260070292A1/en) only supplies a topic lead. These examples were selected by hand. No recall estimate is warranted.

## Transfer across applicant names

The [protocol](patent-protocol.md) and [rankings digest](patent-lock.json) preceded scoring. We trained on 180,798 filings. For 2,801 other applicant keys, use classifications from half their portfolio to find keywords in their other filings. The eight pilot name tokens are excluded. The table counts names with a matching title, with ten review slots per topic per method.

| Topic | Eligible positives | Volume | One subclass | Pooled |
| --- | ---: | ---: | ---: | ---: |
| Layup | 0 | 0 | 0 | 0 |
| Curing | 11 | 0 | 1 | 0 |
| Drilling | 15 | 1 | 4 | 4 |
| Welding | 20 | 0 | 4 | 3 |
| Additive manufacturing | 35 | 2 | 3 | 5 |
| Molding | 19 | 3 | 3 | 3 |
| Coating | 83 | 6 | 8 | 9 |
| Lithography | 14 | 5 | 7 | 7 |
| **Total** | **197** | **17** | **30** | **31** |

The pooled method missed the predeclared criterion. Across selected filings it yielded 137/38,329 matching titles (0.36%), versus 113/23,821 (0.47%) with one subclass and 43/54,664 (0.079%) by volume. A filing can be counted across topics. One subclass is the simpler first pass. No difference in real production capability has been tested. The layup task had no positives. The split can share patent families and related companies. Classification and publication lags make absence particularly weak evidence.

## Replay

Run `just verify-capabilities` on the PN51 or pass the verified collections root. This compares [all topic results](patent-results.json) and [graph aggregates](capabilities.json) using the locked database and reviewed claims. No live requests. For synthetic checks use `uv run --locked python -m pytest -q research/material-paths/test_capabilities.py research/material-paths/test_patent_topics.py`.

The next test should hold out corporate families and score independently documented company activities. Keep the reviewers blind to the ranking and include operations with no matching patents. Track undocumented cases separately.
