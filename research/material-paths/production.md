# What goes into a product, and what limits output?

An industry purchase, a material in a design and a constraint on monthly output answer three different questions. This exploratory check connects them without assigning a vendor to a product. It uses published national averages, representative designs and a separate hypothetical schedule.

## From NAICS to industry purchases

Edit the six-digit codes in [industry.sql](industry.sql). For NAICS 333611, turbine and turbine generator set unit manufacturing, the 2017 US use table reports $7,484 million in intermediate inputs. The largest categories include $1,415 million from its own commodity group, $416 million in valves and fittings excluding plumbing, and $369 million in iron, steel mill and ferroalloy output. A purchase in the same group can reflect components traded between establishments. The group spans multiple technologies. These annual amounts cannot distinguish which parts take longest to obtain.

The [production snapshot](../../data/collections/production-v1.json) reuses the [BEA detailed benchmark](https://www.bea.gov/industry/input-output-accounts-data) and [Census 2017 codes](https://www.census.gov/naics/2017NAICS/2-6%20digit_2017_Codes.xlsx). We expand the published shortened ranges and prefixes against actual six-digit codes. Of 1,057 codes, 988 have a single candidate, nine have multiple candidates and 60 remain unresolved. We leave partial construction mappings and missing public-sector mappings open. Even a single match can pool many industries. Check the classification year before using later records.

[Balance check](balance.sql) covers 402 industries. The detailed purchases differ from the published intermediate totals by at most $13 million per column across hundreds of rounded entries. The three matrices retain all cells, including blanks.

| Series in flows | Direction | Unit |
| --- | --- | --- |
| purchases | Commodity into buyer industry, 44,274 positive cells | Millions of 2017 dollars |
| supply | Producing industry to commodity, 5,080 positive cells | Millions of 2017 dollars |
| requirements | Upstream industry output per dollar of final demand for the column industry | Dollars per dollar, direct and indirect |

Use the [BEA requirements definition](https://www.bea.gov/help/glossary/total-requirements-table). Recursively multiplying total requirements double counts upstream effects. Commodity and industry codes are separate axes even where their labels match.

## From a process to a material

The [helium example](process.sql) represents a common route reported in the [USGS helium yearbook](https://pubs.usgs.gov/myb/vol1/2023/myb1-2023-helium.pdf). Plants recover helium from suitable natural gas streams and can purify crude helium for high-purity applications. Semiconductor manufacturing is one use. The 2017 table places $91 million of oil and gas extraction output in industrial gas manufacturing and $88 million of industrial gases in semiconductor and related device manufacturing. Both categories include other products. No fraction of either amount is assigned to helium.

A [2026 paper on an alternative recovery method](https://pubmed.ncbi.nlm.nih.gov/42123852/) is a research lead. A proposed process needs independent evidence of deployment before it becomes a commercial production link.

## Checking a composite against a published total

The [energy material archive](../../data/collections/energy-materials-v1.json) uses the [DOE energy materials CSV bundle](https://apps.openei.org/EMPD/resources) with July 2023 member timestamps. Its 986 subassembly fraction rows describe 91 material labels across 34 subassembly labels. Keep the technology, system boundary and material class. Adding alternative designs or combining raw material and finished component totals can double count.

The [assembly check](assembly.sql) scales per-turbine estimates to the example plants. All 79 material rows across the land and offshore designs reproduce the published turbine component within 0.000001 kg. This checks the arithmetic inside one model. Actual procurement requires independent observations.

| Copper in a representative 200.6 MW land wind plant | Tonnes |
| --- | ---: |
| 59 turbines of 3.4 MW each | 199.8 |
| Array and export cables | 237.0 |
| Substation | 37.0 |
| Foundations | 1.4 |
| Total | 475.2 |

Cables alone use more copper than the turbines. A turbine-only estimate misses about 58% of this plant's modeled copper. Four negative nickel rows are in `excluded_plant_rows` for review. Sums for affected material and plant pairs are incomplete.

## What would shorten a queue?

[Inventory simulation](queue.sql) uses the reference turbine's 3,386.35 kg of copper. The remaining assumptions are invented. Start empty, receive 10,000, 18,000 and zero kg in successive months, allow two to four assembly slots per month, carry stock forward, assume unlimited orders and all other inputs available. Each month completes the smaller of available slots and whole units the stock can support. Unused slots expire.

| Change | Month 1 | Month 2 | Month 3 | Total |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 2 | 2 | 3 | 7 |
| 4,000 extra kg in month 1 | 4 | 2 | 3 | 9 |
| One extra slot in month 2 | 2 | 3 | 3 | 8 |

The constraint shifts from material to capacity after the first month. Cost and feasibility are unspecified. These results do not estimate gas turbine lead times. In a separate market, [GE Vernova's April 2026 call, p. 12](https://www.gevernova.com/sites/default/files/gev_webcast_transcript_04222026.pdf#page=12) discusses customers booking 2030 slots while 2029 capacity remained. To distinguish scheduling from material scarcity, compare requested delivery, earliest offered date, booked slot and actual completion against dated inventory and supplier receipts. [Scenario-based input-output analysis](https://pubmed.ncbi.nlm.nih.gov/26271771/) supplies a comparison for aggregate disruptions.

## Mine coverage

The [MSHA archive](../../data/collections/mines-v1.json) contains 92,167 register entries. The [summary](mine-summary.sql) counts 6,672 active entries, including 482 facilities and one without a type. Mine status and primary SIC describe registered operations. They cannot establish a particular material's output or where it was sold.

## Replay

With the [private collections](../../data/collections/) built, run from the repository root.

```sh
for query in industry balance process; do
  just collections sql --collection production-v1 < "research/material-paths/$query.sql"
done
for query in assembly queue; do
  just collections sql --collection energy-materials-v1 < "research/material-paths/$query.sql"
done
just collections sql --collection mines-v1 < research/material-paths/mine-summary.sql
```
