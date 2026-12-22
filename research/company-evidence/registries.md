# Which registries add facility evidence?

The [source guide](../../data/registries/) describes five inputs. The [graph](registry_graph.sql) joins US reporting IDs to EPA locations, identifies Canadian reporting sites by NPRI ID, and keeps Chinese operating units separate from registration IDs. No environmental listing implies a violation, a production process, a purchase or a current supplier relationship.

## US and Canadian records

The December 2026 [Facility Registry Service snapshot](https://www.epa.gov/frs/epa-state-combined-csv-download-files) contains 5,420,336 distinct facility IDs. The 2,820,973 industry records yield 1,392,638 distinct six-digit NAICS associations across 1,215,812 IDs. These are recorded associations. Neither a location nor an industry classification establishes a currently operating plant.

The 2024 [TRI](https://www.epa.gov/toxics-release-inventory-tri-program/tri-basic-data-files-calendar-years-1987-present) contains 78,148 reporting rows for 21,741 TRI IDs referencing 21,697 FRS IDs. Joining by ID resolves 21,737 TRI IDs to 21,693 FRS IDs. Four TRI IDs remain unresolved. Of the linked FRS IDs, 18,868 have at least one exact match to a reported TRI primary industry. Industry records may use other code vintages and include TRI itself. Agreement cannot independently verify a process.

The 2024 [Canadian NPRI](https://open.canada.ca/data/en/dataset/348504f1-43a6-4e0c-aee5-fc470b1dc888) contains 60,575 reporting rows for 7,865 facility IDs and 2,320 company strings. Annual reporting depends on program coverage. Neither the US nor Canadian registry is a census of manufacturers.

### Boeing comparison

The US standardized parent label THE BOEING CO joins to 15 FRS IDs across 14 city and state keys. All three [previously selected cities](city-claims.json) appear once each. The [procurement screen](places.md) found only Renton among those same cities. The environmental files also recover Everett and North Charleston. This is a check on three known positive examples with different source years. It gives no false-positive rate and does not prove what a given line made. Canadian records contain one NPRI ID under Boeing Canada Operations Ltd. Keep this separate company label pending corporate verification.

## Chinese records

The [national company system](https://www.gsxt.gov.cn/index.html) provides a registration reference. [GLEIF's authority list](https://www.gleif.org/media/pages/lei-data/code-lists/gleif-registration-authorities-list/ede617cedc-1746445120/2024-11-20_ra-list-v1.8.1.pdf#page=6) maps it to RA000092. Restrict GLEIF to that authority and jurisdiction CN. Treat matching registration strings as evidence about a registered organization. The screen checks the 18-character alphabet and length only. Preserve leading zeros. No spelling, transliteration or geographic fallback for this join.

The [national pollutant permit platform](https://permit.mee.gov.cn/) offers industry and operating-location evidence for follow-up. Neither national system was bulk downloaded. We used official city lists instead. They include organizations such as hospitals and utilities as well as factories.

| City | Listings across six categories | Distinct names | District and name pairs |
| --- | ---: | ---: | ---: |
| Beijing | 885 | 722 | 722 |
| Shanghai | 2,326 | 1,614 | 1,618 |

Beijing supplied 579 distinct codes, 578 of which pass the format screen. Of these, 71 correspond to multiple listed names. Eighteen codes link to 18 LEIs covering 24 listed names. Eleven of the matched codes also have an exact registered-name agreement. A label can describe a branch or site. Treat the code match as an organization link, preserving all underlying labels. Exact Chinese names in Shanghai generate 43 possible LEI links for review only. The later GLEIF snapshot has limited coverage. Absence leaves the identity unresolved.

## Replay

Use `just verify-registries` on the PN51. The private root contains `registries/` and `source-cache/`. The [study runner](registry_study.py) needs the GLEIF database and the compressed environmental inputs. The [voting comparison](votes.md) additionally needs the earlier procurement and filer caches. [Aggregate results](registry-results.json) count distinct IDs before and after linking. The SQL keeps the two countries' industry code systems distinct, and preserves names as labels. Only aggregate findings are published.
