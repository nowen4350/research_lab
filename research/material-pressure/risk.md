# Does copper pressure travel as a warning of conflict?

**Adding national copper output and pressure on feedstock made forecasts worse in four of five held-out regions.** A model fit on all regions' earlier years gives the opposite impression. The difference matters if we want to reason about a place or a technology regime we have never seen.

[Design](risk-plan.md) · [Original lock](risk-predictions.json) · [Country correction](correction.md) · [Second lock](repair-predictions.json) · [All scores](pressure.json) · [Data and reading record](risk-evidence.json) · [Checks](README.md#checks)

## What is being predicted?

One flag per location-year for any internal state-based or non-state organized conflict in [UCDP 26.1](https://ucdp.uu.se/downloads/). This includes ongoing fighting. It gives no information on whether a mineral was the object of a dispute. A zero means no qualifying event was coded. Foreign participation alone does not count as a location. The target leaves out interstate wars, threats, sanctions and one-sided violence. One-sided violence does enter past history. See [event construction](risk_data.py) and the [earlier work on parties and physical output](../continuity/warnings.md).

The sample starts with 169 stable or explicitly aligned state codes. The crosswalk holds the last 2020 assignment fixed. Missing income removes 67 of 1,859 test rows, 11 of them also lacking population. Training keeps 1,457 of 1,521. The test has 425 positives in 1,792 decisions across 163 locations. The 2015–25 outcomes include earlier test years that later decisions can see. Coefficients use only 2005–13, with a gap in 2014. Each of five fits excludes every year of the destination region. The time-only comparison uses all earlier regions. Neither design hides a destination's own earlier events or the global totals. Each set has 126 fits, including the two component outcomes and timing checks.

Take the year of the decision's outcome as y. Each model uses the same [ridge logistic fitting rule](risk_predict.py), including the penalty and train-only scaling. Inputs are later revisions. These are historical transfers, with no assurance the figures would have been public on those dates.

| Addition | Information available to the model |
|---|---|
| History | Three violence measures at y−2 and their counts from y−6 to y−2 |
| Context | Also log population, log purchasing-power income per person, government effectiveness, control of corruption and changes in seven real metal prices through y−2 |
| Physical | Also positive output and log(1 + kg per person) separately for mines and refineries, tonnes at y−3 and population at y−2 |
| Prices | Also mine intensity times the change in real copper prices |
| Pressure | Also mine intensity times the change through y−3 in (China refined output − China mine output) / global mine output |
| US version | Substitute the US gap for the Chinese gap |
| Lead | Use future price and gap changes ending y+1 with exposure held fixed. This deliberately violates the information constraint. |

The baseline already knows the copper price. The comparison asks what **geographic exposure and its interaction with changing conditions** add. The gap can reflect recycling, stock changes, reporting and other feed sources. A rise may even follow a fall in domestic mining. It is an imperfect measure of the pull on foreign suppliers. The [physical study](copper.md) puts numbers on that problem.

The [BGS production series](https://www.bgs.ac.uk/mineralsuk/statistics/world-mineral-statistics/) yields 579 test decisions with positive mines, 21 explicit zeros, one unknown quantity and 1,191 absent records after correction. For refineries the counts are 468, 18, zero and 1,306. Only positive observations carry intensity. Blanks may hide production. [Population](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SP.POP.TOTL) and [income](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/NY.GDP.PCAP.PP.KD) are from World Development Indicators. The [governance estimates](https://www.worldbank.org/en/publication/worldwide-governance-indicators) for [government effectiveness](https://www.worldbank.org/content/dam/sites/govindicators/doc/GE-2026.pdf) and [control of corruption](https://www.worldbank.org/content/dam/sites/govindicators/doc/CC-2026.pdf) use the [2026 documentation](https://www.worldbank.org/content/dam/sites/govindicators/doc/The%20Worldwide%20Governance%20Indicators%202026%20Methodology.pdf#page=6). Political stability and absence of violence was deliberately excluded, though other measures can still reflect insecurity. See the [revision caveat](https://www.worldbank.org/en/publication/worldwide-governance-indicators/frequently-asked-questions) and [Pink Sheet](https://www.worldbank.org/en/research/commodity-markets).

## Frozen comparisons

Mean log loss in natural log units and mean squared probability error, smaller is better. Each row uses exactly the same test outcomes.

| Forecast | Time and region, log | Time and region, squared | Time only, log |
|---|---:|---:|---:|
| History | 0.240437 | 0.066240 | 0.236590 |
| Context | **0.231297** | **0.065945** | 0.225863 |
| Physical | 0.234601 | 0.067207 | 0.225624 |
| Prices | 0.234354 | 0.067157 | 0.225481 |
| Pressure | 0.234486 | 0.067200 | 0.225345 |
| US version | 0.233871 | 0.066920 | **0.225007** |

1. **Supported.** Context beats history under both designs.
2. **Failed, primary.** Pressure saves −0.003190 against context and wins in one region. The rule required more than +0.001 and at least three wins. Its time-only gain of 0.000518 also falls short of that size.
3. **Failed.** Pressure beats physical by 0.000115, loses to the US version by 0.000615 and also trails prices alone. A coefficient on the China interaction is positive in four of five regional fits, ranging from −0.032 to +0.055 in standardized units. That is weak guidance for transport.
4. **Supported.** On 1,467 paired decisions through 2023 the pressure loss is 0.238756 versus 0.239449 with leads. Context is better than either at 0.235459. Passing this check does little to separate mechanisms.

The [first predictions](risk-predictions.json) were sealed at `c1528dc` after protocol `6189d53`. A country-code collision found before scoring prompted a [narrow addendum](repair-plan.md) at `42d9874`. The [repaired predictions](repair-predictions.json) were sealed at `61de3e9`. All four calls match the original run, whose primary gain was −0.003110. The same outcomes and older aggregate results had been public throughout. This is a precommitted calculation inside a retrospective study.

## Where it fails

| Held-out region | Rows | Positive | Context loss | Pressure loss |
|---|---:|---:|---:|---:|
| Americas | 297 | 64 | 0.31252 | 0.32262 |
| Asia and Pacific | 297 | 83 | 0.16305 | 0.16278 |
| Europe and Central Asia | 506 | 38 | 0.13725 | 0.13915 |
| Middle East and North Africa | 208 | 63 | 0.33284 | 0.33331 |
| Sub-Saharan Africa | 484 | 177 | 0.27801 | 0.28161 |

Equal weighting of regions gives −0.003157. Only 2021 improves among the eleven test years. Dropping one region at a time leaves gains from −0.003878 to −0.001817. Dropping one location at a time gives −0.003439 to −0.001865. These omissions keep all fits fixed. Excluding both Congos gives −0.003172. Excluding China, the US, Vietnam and Yemen together gives −0.003433. With positive mine reports only, loss rises from 0.24933 to 0.25612. Repeated observations and shared shocks make independent-row error bars inappropriate.

Pressure moves 826 predictions up and 966 down, on average 0.57 percentage points in absolute value. Its middle bands still understate the event frequency. For instance, among 113 decisions between 20% and 50% it expects 35.9 events and sees 50. Context expects 32.5 and sees 43 among 101 decisions in that band. The band populations differ. All five bands are in the [scores](pressure.json).

- Following conflict in either of the two **known** years, 365 of 461 outcomes are positive. Loss rises from 0.42226 to 0.43442. This group accounts for nearly all the deterioration.
- With both known years quiet, 60 of 1,331 are positive. Log loss rises from 0.165154 to 0.165238, squared error from 0.041153 to 0.041206. In the retrospective subset with both immediately preceding years quiet, 43 of 1,320 are positive. Loss rises from 0.134652 to 0.134772, squared error from 0.031410 to 0.031524.
- Separate fits for internal state conflict (355 positives) go from 0.179980 to 0.180234. For non-state conflict (213 positives) the loss rises from 0.208989 to 0.217463. Events can overlap.

## Could a smaller weight help?

**No single blend of the six usable forecasts beats context on log loss here.** This is a post-score optimization over fixed probabilities. It includes an analyst free to choose any common weights after seeing every outcome. The result changes with the scoring rule. Squared error is minimized by 43.258% history and 56.742% context, saving 0.0004084 against context. All four physical variants get zero weight at that optimum. [Implementation](blends.py) · [general proofs](../../proofs/ResearchLab/Economics/ScoreBlend.lean) · [application](../../proofs/Studies/WarningBlend.lean).

For row i let p and q be the probabilities each forecast assigns to the **class that occurred**. The log gain of a mixture m against p is log(m/p). It is at most (m−p)/p. Sum first over observations, then over weights. One upper bound per candidate suffices to rule out an entire simplex. For squared error the gain is exactly 2(1−p)(m−p) − (m−p)². Move along u = history − context by the fraction Σ(1−p)u / Σu², then evaluate the five remaining directions and the return to context.

| Direction | Log gain slope at context, mean upper bound | Squared gain slope at optimum | Fewest label flips permitting a log gain |
|---|---:|---:|---:|
| History | −0.000373 | 0 | 1 |
| Physical | −0.002828 | −0.001060 | 10 |
| Prices | −0.002596 | −0.001025 | 10 |
| Pressure | −0.002689 | −0.001056 | 9 |
| US version | −0.002174 | −0.000819 | 8 |

For the last column, allow arbitrary edits to the evaluation labels alone, leaving all histories and probabilities fixed. Flipping a row changes its log slope by (p−q)/(p(1−p)). Sort these exact fractions. Even the largest eight changes together leave the pressure slope negative. For nine there is a witness with weight one millionth and a strictly positive sum of 1−p/m, a lower bound on log gain. The improvement can be economically negligible. One edit can already change the optimum via history. These bounds describe contamination sensitivity, without estimating the error rate. A real recoding could also change later features.

[Python](blends.py) converts the locked ten-decimal forecasts to integer ticks, rounds each log bound outward at 10⁻¹² and uses exact integer products for squared error. [ScoreBlend](../../proofs/ResearchLab/Economics/ScoreBlend.lean) proves positivity with `feasible`, the shared bound with `tangent` and `ceiling`, log bounds with `log_bound` and `log_floor`, and squared-error bounds with `brier_bound` and `projection`. [WarningBlend](../../proofs/Studies/WarningBlend.lean) checks `log_margins`, `square_margins`, `tick_check`, `weight`, `log_optimum` and `brier_optimum`. The [reader](../../proofs/CheckPressure.lean) ties the integers to the score table. Lean takes the probability enclosures and cross-products as hypotheses. Source interpretation, row construction, sorting and fitting require the raw replay.

The common-weight assumption matters. In Asia and the Pacific all five initial log directions are positive. A retrospective rule can choose a different model there. A regional rule chosen after that discovery needs a new temporal test. Neither result rules out retraining, nonlinear rules or information at the scale of a mine or buyer.

## What this says about AI and conflict

There are distinct mechanisms. Higher rents can attract appropriation. Higher employment can raise the opportunity cost of fighting. A government can increase protection. [Berman et al., abstract](https://swlb2.aeaweb.org/articles?id=10.1257%2Faer.20150774) find a positive **local** mining association in Africa. [Dube and Vargas, working paper](https://repository.royalholloway.ac.uk/items/9a353bf7-2280-dcfa-a902-b74a899138fc/1/dpe0605.pdf#page=2) report opposite channels for coffee and oil in Colombia. [Bazzi and Blattman](https://chrisblattman.com/documents/research/2014.EconomicShocksConflict.AEJ-M.pdf#page=1) find little support for national export-price shocks starting wars. A [CEGA interview](https://cega.berkeley.edu/article/do-commodity-price-shocks-cause-armed-conflict/) summarizes this heterogeneity. [Qi's cobalt preprint](https://arxiv.org/pdf/2404.17713#page=1) proposes a protection channel. [Akimitsu's AI supply-chain preprint](https://arxiv.org/pdf/2607.29572#page=1) motivates separating stages. None supplies the slope or a prior probability here.

The [library record](risk-evidence.json) lists 33 abstract queries, 17 with no results, snapshots, example identifiers and limits. We supplemented it with direct searches for source tables and economics papers. The next test needs dates and quantities for **incremental AI orders**, preexisting supplier links, local exposure, substitution and a comparison group. Keep threats and trade concessions observable separately from conflict. This study weakens one shortcut to the [open resource question](../../frontier/questions.md#capacity-resources).

UCDP 26.1 and corresponding codebooks by T. Pettersson (2026), Uppsala University. Cite Davies, Pettersson and Öberg (2026), *Organized violence 1989–2025, and violent political protests*, Journal of Peace Research 63(4) for all five, including the [Actor Dataset, organization codes on p. 7](https://ucdp.uu.se/downloads/actor/ucdp-actor-codebook-261.pdf#page=7). For the [Dyadic Dataset](https://ucdp.uu.se/downloads/dyadic/ucdp-dyadic-261.pdf) see Harbom, Melander and Wallensteen (2008), JPR 45(5), 697–710. For the [UCDP/PRIO Armed Conflict Dataset](https://ucdp.uu.se/downloads/ucdpprio/ucdp-prio-acd-261.pdf) see Gleditsch, Wallensteen, Eriksson, Sollenberg and Strand (2002), JPR 39(5), 615–637. For the [Non-State Conflict Dataset](https://ucdp.uu.se/downloads/nsos/ucdp-nonstate-261.pdf) see Sundberg, Eck and Kreutz (2012), JPR 49(2), 351–362. For [One-Sided Violence](https://ucdp.uu.se/downloads/nsos/ucdp-onesided-261.pdf) see Eck and Hultman (2007), JPR 44(2), 233–246. Output series credit the British Geological Survey. The [source register](../continuity/files.json) identifies exact inputs.
