# How far can we trace a material into a vehicle?

[Five years of patent evidence](history.md) extend the single-year screen using the same applicant groups.

[Company capabilities](capabilities.md) connects site descriptions and tests whether patent topics transfer between applicant names.

Explore [a physical recipe for concrete pipe](recipes.md), [mineral end uses by industry](enduses.md) and [industry inputs, plant composition and changing bottlenecks](production.md).

A US import share measures the first link. A documented use gives a possible next link. The [DuckDB query](paths.sql) found three paths across two inputs. None identifies the supplier of a particular vehicle.

## Import concentration

The [USGS screen](concentration.sql) groups 720 import-source records into 170 series by chapter, commodity, detail and period. For 2021–24, 70 explicitly list China as its own row. Of all 170 series, 26 show China above 50%, eight show at least 90% and four report 100%. The thresholds overlap. One additional series combines China with Germany and Russia, so we cannot allocate its share. Other-country groups can also conceal smaller shares.

These are counts of published series. Different forms of one material can appear separately. Each series gets equal weight regardless of expenditure, domestic output or criticality. A reported 100% may reflect rounding. Neither the number of firms nor the share of total US consumption can be recovered from this count.

## What the evidence supports

| US import category | 2021–24 source share | Possible downstream path |
| --- | --- | --- |
| Helium | Qatar 28%, China 5% | Semiconductor manufacturing → chips → vehicles |
| Rare-earth compounds and metals | China **including Hong Kong** 71% | Permanent magnets → internal permanent magnet motors → some electric and hybrid vehicles |

The [USGS helium chapter](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-helium.pdf) groups controlled atmospheres, fiber optics and semiconductors together at 17% of 2025 US use. The US was a net exporter. Multiplying 28% by 17% would mix periods, populations and several end uses. The [USITC vehicle report, p. 166](https://www.usitc.gov/publications/332/pub5642.pdf#page=166) documents chip use across powertrains.

The [USGS rare earths chapter, first page and note 8](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-rare-earths.pdf) distinguishes global magnet use from US catalyst use. The direct import statistic misses material embedded in finished goods. Some intermediates also cross multiple borders. [DOE motor research](https://www.energy.gov/cmei/vehicles/research-and-development-advanced-motors-and-electric-drives) describes magnet-based motors and alternatives. A design using an induction motor can lack that particular link.

The graph stores named relations and source references alongside each path. Recursive SQL visits a node at most once per path, with a six-node ceiling. Import percentages stay on the first edge. The SQL contains six reviewed links and three deliberately selected import observations. It is an example of tracing dependencies, not an estimate of a national share.

## Company evidence

The [applicant query](applicants.sql) counts uppercased and trimmed original applicant names by address. China has 718,067 labels across 1,283,806 cases, Canada 108,092 across 256,987 cases and Japan 24,651 across 124,239 cases. The China group includes 517,114 individual applicant rows. This directory covers US trademark activity and misses firms with no US application. Here Hong Kong is a separate code. See the [Defense country check](../company-evidence/) for the effect of changing the matching rule.

The [identifier check](coverage.sql) found exact LEI links to GLEIF for 749 of 990,482 SEC filers, including 10 of 45,645 classified as operating. A missing identifier cannot establish independence from a foreign parent. Retain unresolved companies in the denominator.

## Next measurement

For a first estimate, choose one product class and a fixed year. Sample purchases by value. Record separately the country of origin, supplier registration, dated parent control and material provenance. For each definition, report confirmed exposure as the lower bound and confirmed plus unresolved value as the upper bound. The most informative next record resolves a large ambiguous purchase or a common upstream supplier.

For a Strait of Hormuz disruption, test each link separately using dated vessel passages, helium deliveries and prices, inventories, substitutions and fab output. US annual freight estimates cannot establish a vessel route. A useful negative control would be a comparable production line supplied from a different region. These snapshots alone cannot attribute a shortage to the strait.

## Replay

Use the [collection commands](../../data/collections/) with the named archives restored and built in one private cache. The first two queries need only the mineral collection. Supply the same `--root` on each command if using a custom cache.

```sh
just collections sql --collection minerals-v1 < research/material-paths/concentration.sql
just collections sql --collection minerals-v1 < research/material-paths/paths.sql
just collections sql --collection filers-v1 --attach registry=gleif-v1 < research/material-paths/coverage.sql
just collections sql --collection trademarks-v1 < research/material-paths/applicants.sql
```
