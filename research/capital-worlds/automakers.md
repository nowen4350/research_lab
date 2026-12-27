# Which country has more lines to upgrade?

**Across Toyota, Honda and Nissan, all three produced more vehicles in the US than in China in January–October 2026. Nationally the direction is the opposite.** For a common improvement, the economic weight we give other firms decides the answer. In a symmetric exercise the switch occurs at just **4.77%** of the improvement at these three groups. The weight is a scenario. We have no direct observation of who can adopt a given program.

## Same companies on both sides

Hold the company group fixed and count vehicles produced where the work took place. We deliberately chose large manufacturers with comparable tables on both sides after seeing the annual data. The units are vehicles, with no allowance for differences in model, value, domestic content, plant ownership, line time or quality. In particular these firms omit most Chinese-brand output. They are a useful test of selection bias.

| January–October | US 2025 | China 2025 | US 2026 | China 2026 |
|---|---:|---:|---:|---:|
| Toyota including Lexus | 1,187,170 | 1,274,897 | 1,158,966 | 1,103,467 |
| Honda | 819,140 | 545,804 | 915,634 | 285,292 |
| Nissan | 411,089 | 504,191 | 495,481 | 304,771 |
| Combined | 2,417,399 | 2,324,892 | **2,570,081** | **1,693,530** |

The US lead in the same ten months grew from 92,507 to 876,551 vehicles. The October 2026 Nissan release put sales first. Taking its sales table instead would add 292,606 US vehicles and 30,592 in China. The [reader](automakers.py) checks for the production footer. We have no basis to attribute these changes to AI.

The result is stronger than one pooled count. In 2026 any nonnegative proportional gain assigned separately to each of the three firms, equal across countries within a firm and positive for at least one, yields more extra US vehicles **in this set**, provided buyers and every other required input are available. Multiplying each positive gap by its gain proves the claim. The same argument fails in 2025.

## The forecasts missed by a lot

Before retrieving 2026 production I committed a [protocol](automakers-plan.md) and [prediction digest](automakers-lock.json) in `d20f392`. This is retrospective. Annual volumes were known. The calendar 2025 group totals were US 2,808,915 and China 2,910,156. Their ratio is very different from the 3.37 China/US ratio for [all 2025 vehicles in OICA data](fleets.md#physical-activity-in-autos).

| Predictor | China share of both countries | Pooled error, points | Mean firm error, points | Correct firms | Pool leader |
|---|---:|---:|---:|---:|---|
| Repeat calendar 2025 | 50.89% | 11.16 | 14.09 | 1/3 | China |
| Continue 2023–25 average annual change | 46.95% | **7.23** | **9.49** | 2/3 | US |
| Repeat January–October 2025, added after scoring | 49.02% | 9.30 | 12.08 | 1/3 | US |
| Observed | **39.72%** | | | | US |

The simple trend wins this comparison on the frozen loss and gets Nissan wrong. It would be easy to tell a story about a US reversal by using calendar 2025 as the starting point. **The same months in 2025 already favored the US in aggregate.** The first forecast used an annual denominator. The latest row is useful for diagnosing that choice but came after the test. Three related groups in one industry cannot validate a forecasting law.

## How far must an upgrade spread?

The [US Federal Reserve series MVATOTASSN](https://fred.stlouisfed.org/data/MVATOTASSN) gives monthly assemblies in millions at an unadjusted annual rate. Sum January–October 2026 rates, multiply by one million and divide by twelve to approximate 8,896,808 assemblies. The [Chinese NBS October 2026 table](https://www.stats.gov.cn/english/PressRelease/202611/t20261117_1965883.html) reports 2,641.2 in ten thousands, or 26,412,000 motor vehicles. The corresponding [2025 ten months](https://www.stats.gov.cn/english/PressRelease/202511/t20251117_1961875.html) were 27,325,000 in China and about 8,796,533 in the US. As a check on scale, calendar 2025 gives 10.226 million US and [34.778 million Chinese](https://www.stats.gov.cn/english/PressRelease/202601/t20260120_1962350.html) against OICA's 10.244 and 34.531 million.

The series differ in agency, reporting scope, time aggregation and revisions. NBS surveys industrial enterprises above a size threshold. We **assume** each country's three-firm total fits inside that country's national production concept. The difference is an arithmetic residual, with no presumption of Chinese or US ownership. It includes firms outside the three groups and differences in measurement. It does not identify installed spare capacity.

Give the three groups a 1% improvement in completed vehicles at fixed inputs, applied to their 2026 volumes. Give all other output w times that gain, combining compatibility, deployment, bottlenecks and additional demand into one effective ratio. For example w = 0.05 could mean 5% as many eligible units at the same gain or all units getting a twentieth as much improvement. It is **not** a count of firms.

| Gain on other vehicles relative to the three groups | Extra US vehicles | Extra Chinese vehicles |
|---|---:|---:|
| Zero | 25,701 | 16,935 |
| 4% | 28,232 | 26,823 |
| 5% | 28,864 | 29,295 |
| 25% | 41,518 | 78,731 |
| 100% | 88,968 | 264,120 |

The same ordering holds for any common positive gain at the three firms. Write a and c for the panel volumes, b and d for each residual, US first. If d > b, Chinese gains exceed US gains exactly when w > (a−c)/(d−b). The [Lean proof](../../proofs/ResearchLab/Economics/SpatialCost.lean) is `ResearchLab.SpatialCost.coverage_iff`. The [application](../../proofs/Studies/ActiveLines.lean) `Studies.ActiveLines.threshold` multiplies all point inputs by three to remove the fractional average. It gives the cutoff 2,629,653 / 55,175,228, about 4.766%. Moving each national denominator up or down 10% independently changes that point to 4.00–5.90%. This is an invented stress range.

With unequal rollout the condition is approximately **wChina > 0.03546 + 0.25595 × wUS**. Even if all other US output gets the full gain, a little over 29.14% of that gain on other Chinese output would suffice. If the Chinese group gain itself is lower, the threshold changes again. For a uniform improvement across each whole country China needs about 33.7% of the US proportional improvement to gain more vehicles. The US can gain more per worker or earn more income at the same time. See [who receives the surplus](incidence.md).

## What would decide the actual advantage?

Pick a single change such as reducing line stops after a model changeover. Collect planned and completed vehicles, recovery hours, extra compute, rejection rates and orders before and after adoption at eligible plants. Include locations that declined, lost contracts or could not qualify. Measure a second group outside these three at the same time. If its ratios sit on different sides of the inequality under plausible matching, keep both country rankings. [The study of automation in factories](shop-floor.md) explains why counting firms that tried AI cannot supply those weights.

## Replay

- Toyota [December 2025](https://global.toyota/pages/global_toyota/company/profile/production-sales-figures/production_sales_figures_en_202512.xlsx) and [October 2026](https://global.toyota/pages/global_toyota/company/profile/production-sales-figures/production_sales_figures_202610.xlsx) workbooks, production by country, rows 7 and 29. Rebuild the cumulative values from months. Compare both overlapping years.
- Nissan production tables for [December 2024](https://global.nissannews.com/en/releases/nissan-production-sales-exports-dec-2024), [December 2025](https://global.nissannews.com/en/releases/nissan-production-sales-exports-dec-2025) and [October 2026](https://global.nissannews.com/en/releases/nissan-production-sales-exports-oct-2026). The old and new 2024 figures agree.
- Honda automobile production in main regions, US and China. December [2023](https://global.honda/en/newsroom/news/2024/c240130eng.html), [2024](https://global.honda/en/newsroom/news/2025/c250130aeng.html), [2025](https://global.honda/en/newsroom/news/2026/c260129eng.html). For 2026 add [January](https://global.honda/en/newsroom/news/2026/c260226eng.html), [February](https://global.honda/en/newsroom/news/2026/c260330eng.html), [March](https://global.honda/en/newsroom/news/2026/c260427eng.html), [April–September](https://global.honda/en/newsroom/news/2026/c261029eng.html) and [October](https://global.honda/en/newsroom/news/2026/c261127eng.html). March's year column is fiscal. Use only its single month. These eight records are manual transcriptions from public pages because direct downloads returned 403. Their inputs can be checked against the links. Automated replay cannot verify their source text.

Local searches used PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, both abstract indexes, all years, newest first, four displayed per query. Queries `"industrial robots" "China" "United States"`, `"robot density" manufacturing`, `"industrial robots" productivity "China"`, `"Nissan" "China" "automotive"`, and `"Toyota" "China" "United States" "manufacturing"` returned 2, 0, 3, 0 and 0. No displayed record supplied paired production figures.

Run `just verify-automakers` for the [test cases](test_automakers.py) and [results](automakers.json), `just verify-automakers-data .local` for nine [archived sources and eight transcription records](automakers-files.json) under `.local/automakers/v1/`, and `just verify-proofs` for [the formal checks](../../proofs/CheckActiveLines.lean). [Dependencies](../../frontier/lineage/automakers.json).

[Release automakers-v1](../../releases/automakers-v1.json) pins this calculation. Run `just replay automakers-v1 automakers`, `just replay automakers-v1 automakers-data`, `just replay automakers-v1 cached-spatial proofs/.lake/packages` and `just replay automakers-v1 knowledge` with the pinned environment and inputs.
