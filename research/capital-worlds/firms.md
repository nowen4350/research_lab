# Can cheap software help small manufacturers catch up?

**It depends how we measure catching up.** Small US manufacturers nearly doubled their reported use of AI. The large-firm multiple fell from 2.35 to 1.85. Yet large firms added more users per hundred firms, so the absolute gap **grew**. One missing estimate can reverse that last result. None of these rates measures the fraction of a factory run by AI.

[What goes on the factory floor](shop-floor.md) · [Testing partial pooling](diffusion.md) · [Protocol](firms-plan.md) · [Aggregate results](firm-outcomes.json) · [Checks](#checks)

## What we can measure

The [capital model](scope.md) lets the same investment increase raise or lower concentration. One possible distinction is whether small businesses can start using the tools. Before looking at a US survey, I expected the advantage of large firms in reported adoption to shrink. That was a forecast about **use**. The survey offers no experiment in the price of software, degree of automation or market shares.

On 27 December 2026 we compared the [Census BTOS sector by employment size workbook](https://www.census.gov/hfp/btos/downloads/Sector%20by%20Employment%20Size%20Class.xlsx) with its earlier columns. Census changed the core question from use in producing goods or services to use in any function on [17 November 2025](https://www.census.gov/hfp/btos/downloads/AI%20Question%20Wording%20Updates.pdf#page=1). Its [early analysis](https://www.census.gov/library/stories/2026/05/ai-use-businesses.html?trk=public_post_comment-text) emphasizes the break. On 19 October 2026 the [download notice](https://www.census.gov/hfp/btos/data_downloads) records another revision, including [new terminology and examples](https://www.census.gov/hfp/btos/downloads/BTOS%20Content%20V5%20Core%20and%20SI%20Instrument%20-%20Cycle%202-Tagged.pdf#page=6). The workbook uses a common row label across time. Freeze the **24 intervening collections**, 202524 through 202621, before that second change. The first collection refers back to 3–16 November 2025. The last refers to 21 September through 4 October 2026.

Read the affirmative share of current use and intended use in the next six months, response IDs 7 and 28 in the workbook. These IDs can differ from the questionnaire numbers. Hold out the later value of current use at a given sector, employment size and horizon. These are weighted survey estimates, with equal weight **across cells** in the score. One cell need not refer to the same set of employers at both dates. A plan for six months differs from a two-week use window around the end of that period. Repeated panels, overlapping time windows and later revisions make these poor candidates for independent-trial inference.

## Five calls

One of five calls in the [first protocol](firms-plan.md) survived on the required rows. The public inputs were already in hand. Git records the [prediction digest](firms-lock.json) at `3707e6c` before retrospective scoring. Both protocols describe what was visible.

| Weeks ahead | Scored / issued | Current use error | Intended use error | Midpoint error | Mean intention less later use |
|---:|---:|---:|---:|---:|---:|
| 26, primary | 1,021 / 1,049 | 7.023 | **5.680** | 5.757 | +0.379 |
| 24 | 1,117 / 1,146 | 6.583 | 5.394 | **5.240** | +0.643 |
| 28 | 926 / 950 | 7.407 | **6.073** | 6.092 | +0.025 |

Errors are mean absolute percentage points, except the signed final column. The first two calls predicted persistence would beat intentions and that the midpoint would beat both. Neither happened at 26 weeks. The third correctly predicted overstatement on average. The typical signed difference conceals substantial offsetting errors. Mean origin use was 24.79%, plans 30.11% and subsequent reported use 29.73%.

Let every unavailable outcome on an issued forecast be any share from zero to one. At 26 weeks the advantage of intentions over persistence remains **1.146 to 1.468 points**. The intention error minus midpoint error now ranges from −0.156 to +0.006 points. The signed mean could be −1.347 to +1.322. Because both forecasts face the same outcome, the missing absolute-error difference on one row is bounded by the distance between predictions. Setting the outcome equal to either prediction attains the extremes. These are separate limits on each comparison. Missing predictors can remove a cell before issuance and remain outside them.

## Two ways to catch up

The last two calls asked whether the gap fell in most eligible sectors and in manufacturing. Among the 19 numeric sectors, nine had four or more synchronized A and G observations in **both** six-wave blocks. Only three of nine narrowed. If we fill the missing estimates within those same nine sectors in every mathematically possible way, three to seven could narrow. Mixed-sector companies stay out.

| Manufacturing use | First six waves, five complete pairs | Last six waves, six pairs |
|---|---:|---:|
| 1–4 employees, A | 10.92% | 19.57% |
| 250 or more, G | 25.66% | 36.15% |
| G less A | 14.74 points | 16.58 points |
| G divided by A | 2.35 | 1.85 |

The omitted early A estimate is 8%. Let x be that wave's missing G estimate, in percentage points. On all six dates the early gap is (65.7 + x)/6 and the later one is 99.5/6. **A value above 33.8% would flip the result.** The admissible early gap spans 10.95 to 27.62 points. Even on complete pairs there is considerable sampling uncertainty. With unknown covariance the sum of the published standard errors times the absolute averaging weights gives an upper bound of 9.19 and 10.28 points for the two gap standard errors, conditional on those marginal errors. These are loose bounds, neither measured errors of the differences nor confidence intervals. The change of 1.84 points warrants no strong inference.

The source [unweighted response rates](https://www.census.gov/hfp/btos/downloads/URR.xlsx) for A span 9–14% during the main comparison and for G, 20–45%. Census describes [weighting and nonresponse adjustment](https://www.census.gov/hfp/btos/downloads/methodology/Business_Trends_and_Outlook_Survey_Methodology_V6.pdf#page=6), [replicate errors](https://www.census.gov/hfp/btos/downloads/methodology/Business_Trends_and_Outlook_Survey_Methodology_V6.pdf#page=7) and [publication screening](https://www.census.gov/hfp/btos/downloads/methodology/Business_Trends_and_Outlook_Survey_Methodology_V6.pdf#page=9). Response rates are not population weights. A suppressed number remains unknown. The [national](https://www.census.gov/hfp/btos/downloads/National.xlsx) estimates averaged 17.85% and 23.27% over the same full blocks. [Manufacturing overall](https://www.census.gov/hfp/btos/downloads/Sector.xlsx) moved from 12.43% to 21.03%, while the [all-sector size G](https://www.census.gov/hfp/btos/downloads/Employment%20Size%20Class.xlsx) average rose from 30.53% to 40.65%. Those series have separate denominators.

## What would resolve this

Measure the same firms' accepted physical output per scheduled hour, hours spent recovering from errors and cost of running each new task, with a repeatable treatment date. Link closures and new firms too. If AI use rises but output per hour is flat, a claim about capital efficiency needs another mechanism. [Reported functions](shop-floor.md) can help locate that test. [The transfer test](diffusion.md) asks if later reported use can be forecast despite sparse cells.

## Checks

Run `just verify-firms` from Git for accounting, 13 comparison rows and synthetic tests. For a full offline rebuild run `just verify-firms-data .local` with [21 inputs](firm-evidence.json) at `.local/scale-firms/work/`. This verifies the two locks, seven workbooks, document digests, wording date and 34 short passages. The ledger preserves the abstract searches, snapshot IDs, scope differences and translation limits. [Forecast code](firm_plan.py) and [pooling code](pooled_firms.py) produce the locks. [The scorer](firm_scores.py), [survey reader](firm_survey.py) and [replay](firm_outcomes.py) produce and check aggregates. The public arithmetic check cannot recover individual estimates.

Run `just verify-proofs`. [PanelEvidence](../../proofs/ResearchLab/Economics/PanelEvidence.lean) proves `absolute` and `attained` for any two forecasts. [FirmIntent](../../proofs/Studies/FirmIntent.lean) checks `horizons`, `missing`, `bias`, `ratio` and `tipping` against integer totals. The [reader](../../proofs/CheckFirmEvidence.lean) requires all 13 rows, including those for [pooling](diffusion.md) and [manufacturing](shop-floor.md), to agree with the JSON. Lean does not check extraction, response behavior or the economic interpretation.

[Release firms-v1](../../releases/firms-v1.json) pins the scored revision, four checks and 21 private inputs. With the [restored archive](../../releases/), run `just replay firms-v1 firms`, `just replay firms-v1 firms-data`, `just replay firms-v1 knowledge` and `just replay firms-v1 cached-firms proofs/.lake/packages`.
