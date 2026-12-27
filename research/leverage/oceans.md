# Two ocean risks with different clocks

**The IPCC judges a nearly ice-free September before 2050 likely. There is no corresponding numerical IPCC probability for an abrupt Atlantic circulation collapse before 2100.** Weakening, entering an irreversible transition, and completing it are different events. Treat a quoted probability as inseparable from its event, source vintage and forcing scenario.

## The Arctic clock

Use **at least one September with monthly mean Arctic sea-ice area below one million km²**. The [IPCC AR6 summary, B.2.5 and footnote 31](https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_SPM_final.pdf#page=20) assessed this as likely before 2050 under all five illustrative emissions scenarios. [The likelihood vocabulary](https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_SPM_final.pdf#page=8) assigns 66–100% to likely. This is an assessment category, not a fresh probability conditional on observing no crossing through 2026. The [NSIDC measurement check](iceclock.md) found none in the 1979–2026 September area record.

A day can cross first. [Heuzé and Jahn](https://www.nature.com/articles/s41467-024-54508-3) examined nine rapid transitions within three to six years of a 2023-like model state. The full ensemble spans a first day after three years to no event by 2100. The nine selected examples explain how an early event could happen. They do not measure its odds. A single day also says little about safe transit, seasonal reliability, extraction costs or the [Army's Arctic scenario](climate.md#the-army-question).

The following are **older statistical projections**. [Diebold and colleagues, Table 3](https://glennrudebusch.com/wp-content/uploads/Arctic-Sea-Ice-EATV_2023_Journal-of-Econometrics.pdf#page=12) use a first September **area at or below** one million km² and cumulative emissions under SSP2-4.5. With their printed percentiles treated as discrete lower quantiles, bound the original probability through each calendar year using the adjacent percentiles. Do not interpolate or silently update on survival. Rounding of dates could shift a boundary by one year.

| Area paired with | Original median | 5th–95th percentile years | Through 2030 | Through 2035 | Through 2040 |
|---|---:|---:|---:|---:|---:|
| Extent | 2041 | 2032–49 | 0–5% | 5–20% | 20–50% |
| Thickness | 2035 | 2029–40 | 5–20% | 50–80% | 95–100% |
| Volume | 2025 | 2022–29 | 95–100% | 95–100% | 95–100% |

These are bounds on the authors' model distributions, not uncertainty intervals for the real chance. The volume median is already behind the NSIDC observation period. One median miss does not falsify a probability distribution. Check measurement versions and later performance before adopting a model. An older [Diebold–Rudebusch working paper, PDF p.19](https://www.frbsf.org/economic-research/wp-content/uploads/sites/4/wp2020-02.pdf#page=19) assigned about 60% to first **extent** at the threshold during the 2030s. That window excludes earlier crossings. Do not pool the papers or mistake extent for area. For an example of a simple statistical extrapolation that failed an easier comparison, see [our time split](iceclock.md#a-test-that-can-fail-sooner).

## The Atlantic clock

The Atlantic Meridional Overturning Circulation carries heat northwards. Define an abrupt shutdown separately from a percentage reduction in transport. A model may cross a stability threshold and take decades or longer to approach a different circulation.

| Question | What the source actually estimates |
|---|---|
| Will the AMOC weaken this century? | [IPCC C.3.4](https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_SPM_final.pdf#page=31) assesses very likely, 90–100%, under all emissions scenarios. Its assessment against abrupt collapse before 2100 has **medium confidence**, a statement about evidence and agreement rather than numerical odds. |
| How large could the slowdown be? | [Portmann et al., April 2026](https://pubmed.ncbi.nlm.nih.gov/41984958/) estimate 51 ± 8% weakening by 2100 under SSP2-4.5 with a 90% interval using their best performing observational constraint. The 43–59% interval describes transport lost. |
| When might tipping start? | [Smolders et al., June 2024 preprint, PDF p.8](https://arxiv.org/pdf/2406.11738#page=8) give 59% before 2050 in their ORAS5 fit with 17 percentage points standard deviation. Their shorter SODA and GLORYS series return 91% and 92%. This is a model of a tipping time using inferred restoring rates. It does not observe completed shutdowns. |
| Is shutdown inevitable past a single temperature? | [Baker et al., 2025](https://www.nature.com/articles/s41586-024-08544-0) find continued overturning under extreme forcing in 34 models. [Van Westen et al., August 2026](https://pubmed.ncbi.nlm.nih.gov/42839970/) find that rapid forcing can precipitate tipping at lower warming in their experiments. Experiment design and what counts as collapse differ. Model counts are not independent random draws from the climate. |

**Leave the abrupt-collapse probability unset.** The [tipping-time critique](https://pubmed.ncbi.nlm.nih.gov/39093979/) identifies excessive uncertainty in historical extrapolation. The [review of onset methods](https://pubmed.ncbi.nlm.nih.gov/40720806/) separates model stability and rare-event estimation. Resolving an actual event would require agreement on latitude, depth, a transport threshold, averaging window, duration, observations and revision policy. A trigger for a planning exercise can use a specified measured decline without calling it irreversible. The 33-point reanalysis spread alone is a warning against reporting one precise number.

## What would change

Under an abrupt collapse the [IPCC](https://www.ipcc.ch/report/ar6/wg1/chapter/summary-for-policymakers/) expects a shift of the tropical rain belt southward, weaker African and Asian monsoons, stronger Southern Hemisphere monsoons and drying in Europe. Compare those regional changes with the same emissions path without a collapse. Cooling relative to that warmer path can coexist with warming since preindustrial times. A [December 2026 study of weakening](https://pubmed.ncbi.nlm.nih.gov/43161317/) finds most European regions unlikely to cool below preindustrial temperatures. A full shutdown is a different experiment.

For the next economic test, map regional rainfall and seasonal temperature anomalies to reservoir inflows, crop yields and power demand, then pass the same weather path through [deliverable backup and curtailment](climate.md#a-conditional-rule). Joint bad years among trading partners matter. The water and power effects are testable before asserting a conflict response. Neither an ice threshold nor an AMOC event supplies a war probability.

## Replay

`just verify-oceans` recomputes the [bounds](oceans.json) and runs [tests](test_oceans.py) including 1,155 exact discrete quantile comparisons. `just verify-oceans-data .local` checks 24 passages across [ten sources](oceans-files.json) in `.local/oceans/v1/`. [Code](oceans.py). Seven articles are checked at abstract level. The IPCC text, the 2020 working paper and the preprint are full PDFs. The Table 3 values are a separate manual transcription via the public web PDF. Direct archiving returned a home page and an alternate working paper download returned HTTP 403. Recheck this table visually before changing any forecast.

27 December 2026, `lab-papers --json search '"AMOC" "collapse probability"' --scope abstract --source both --order newest --limit 5`, no year filters, returned zero. Under the same settings `"ice-free Arctic" "September"` returned seven. PubMed `full-pubmed26n1767-e21942ab6af869c6`, arXiv `reading-04566c8439fd6f69`. Direct checks used IPCC, journal, preprint and archived abstract records. Selection was exploratory. Do not treat the series as independent expert votes.

[Release race-v1](../../releases/race-v1.json) pins the code and inputs. Run `just replay race-v1 oceans`, `just replay race-v1 oceans-data` and `just replay race-v1 knowledge`.
