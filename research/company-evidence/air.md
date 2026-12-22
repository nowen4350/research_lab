# What can pollution tell us about industry?

**Chemical identity helps overall. For unfamiliar combinations the advantage disappears.** On the pinned [EPA TRI Basic file](https://www.epa.gov/toxics-release-inventory-tri-program/tri-basic-data-files-calendar-years-1987-present) for 2024, the task was to guess a reporting facility's three-digit primary manufacturing NAICS code using only the set of chemical IDs with positive reported stack or fugitive air releases. We used no quantities, names or locations as predictors.

Of 21,741 reporting IDs, 19,167 had one manufacturing prefix at that resolution. Of those, 5,566 had no qualifying positive list. The remaining 13,601 spanned 20 classes and 5,168 linked groups. Missing or zero reports leave activity unknown.

| One guess per ID | Correct | Accuracy | Mean recall across classes |
|---|---:|---:|---:|
| Most common industry | 2,769 | 20.4% | 5.0% |
| Most common at that list length | 3,509 | 25.8% | 7.8% |
| Chemical identities | 6,039 | 44.4% | 25.7% |
| Lists shuffled within length and fold | 2,146 | 15.8% | 7.3% |

The gain over length was 18.6 percentage points (group bootstrap 95% interval 17.0 to 20.3). The [frozen comparison](air-protocol.md) passed on this retrospective sample. The single shuffle is a diagnostic. Intervals resample groups with predictions fixed and omit refitting uncertainty.

- Singletons scored 3,233/6,289 and longer lists 2,806/7,312. Different class mixes prevent a causal comparison.
- On the 3,487 lists absent from the corresponding training folds, identity scored 1,327 versus 1,334 by length and 1,406 by majority. The paired gain over length spans −3.9 to +3.5 points. This subgroup overlaps the preceding two.
- **9,591 IDs share their exact list with another industry.** Even looking up the best possible label for every list after seeing all answers recovers only 9,436/13,601 (69.4%). For each list, any deterministic single guess gets at most the largest label count. Choosing that label achieves equality. Summing over disjoint lists proves the sample bound. Additional observations can change it.

This measures consistency between fields on regulatory reports. Thresholds, estimation methods, sector coverage and shared reporting policies can all create signatures. The same substance may come from an input, byproduct or treatment step. A shared name can merge unrelated businesses and variants can cross folds. The split groups exact normalized names and registry IDs, without an ownership audit. The study cannot identify an exact process, production volume, exposure or risk.

## Combining observations

The arrows show which quantities enter each calculation. Inference can run backward along any arrow. Brackets mark observations in this example and rounded nodes mark unknowns at the start.

```mermaid
flowchart LR
  Q(Production) --> X[Exports]
  I[Imports] --> X
  D(Domestic use) --> X
  S(Stock change) --> X
  Q --> L[Total load]
  B[Other loads] --> L
  L --> G(Generation)
  G --> E[Grid emissions]
  F(Emission intensity) --> E
```

For observations O let F(O) be all states satisfying the model and measurements. Adding a measurement intersects F with a constraint, so projecting onto production can only keep or remove values. The projection stays unchanged exactly when **every previously possible output still has at least one compatible state**. This follows by taking a witness in the intersection for each output. It does not imply equal posterior probabilities. One output can lose more plausible states than another. A decision model should rank observations by expected reduction in loss after costs.

The [executable example](balance.py) enumerates a single region and period in arbitrary integer units. All coefficients and observations are invented. Each row below adds one constraint.

| New observation | Feasible production |
|---|---|
| Exports 6 | 2–10 |
| Imports 1 | 4–10 |
| Grid emissions 32 | 4–8 |
| Grid load 16 | 4–8 |
| Other loads 4 | 6 |

Production plus imports equals exports plus domestic use plus inventory growth. Production ranges from 0 to 10, imports 0–3, domestic use 0–4 and growth −1 to 1. Grid load equals twice production plus other demand (0–8). Local generation meets load without losses or trade. Emissions equal generation times an unknown intensity of 1 or 2. Both observations constrain the same grid. Learning the load resolves intensity here but leaves the output range unchanged. Metering the competing use resolves output. A contradiction returns an empty set. Feasible values have no implied probability.

For a real aluminum balance separate primary metal, scrap recovery and fabrication, harmonize mass units and account for re-exports, stocks and power imports. Compare against independently published production. A shared grid can emit far from demand. A low-emission grid can carry high demand. Track observed, estimated and assumed edges separately with period, geography, uncertainty and shared source.

For regional validation compare [NASA Black Marble nighttime lights](https://blackmarble.gsfc.nasa.gov/) with [thermal anomaly observations](https://firms.modaps.eosdis.nasa.gov/) and atmospheric columns as separate signals. Urban growth, fires, clouds, weather and emissions controls can move them independently of output. No satellite data or country-specific production estimate enters this result.

## Replay

Run `just verify-air` with the [verified TRI archive](../../data/registries/) under `.local/registries`. [Code](air.py) checks the [prediction digest](air.sha256) from commit beaab9e before comparing [aggregates](air.json). For the example run `python research/company-evidence/balance.py`. The two checks share no fitted parameters.

## A real check on the trade assumption

The USGS 2026 snapshot in [minerals-v1](../../data/collections/minerals-v1.json) gives a counterexample to using exports as a lower bound for primary production. In 2024 the US exported 1,360 thousand metric tons of crude and semi-fabricated aluminum products, roughly twice its 676 thousand metric tons of primary output. Imports for consumption in the same broad product category were 4,840 thousand metric tons. Old-scrap recovery alone was 1,560 thousand metric tons. These aggregates cannot allocate the exported metal to its origins. Summing scrap flows and finished products can count the same material twice.

Replay the four rows against the locked collection with `just collections sql --root .local/source-cache --collection minerals-v1 -c "$(cat research/company-evidence/aluminum.sql)"`. This descriptive check is separate from the EPA score.
