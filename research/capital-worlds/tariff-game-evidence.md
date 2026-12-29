# Which buyers might have documented a costly substitution?

**The report score failed a separate test against actual exclusions.** Among later-window candidates China's published grants ranked higher than nongrants in 40.35% of matched pairs on the modeled probability of producing a certificate. Ranking by 2017 US sales to China gave 82.84%. The records reveal who received public relief at the product level. They leave open who applied, who had difficulty finding substitutes and what Beijing knew in August.

[Main study](tariff-game.md) · [Second protocol](tariff-game-challenge-protocol.md) · [Additional sources](bargaining-awards.json) · [Locked scores](bargaining-challenge-lock.json) · [Results](bargaining-challenge.json)

## How much does silence reveal?

The [May rules, pp. 1–2](https://gss.mof.gov.cn/gzdt/zhengcefabu/201905/P020190513722406861547.pdf#page=2) invited companies and associations to document substitution difficulty, economic damage and other grounds for relief. They specify use of submitted information for exclusion work. The first window ran June 3–July 5. The [second portal](https://gss.mof.gov.cn/gzdt/zhengcefabu/201908/t20190828_3375611.htm) opened after the [August 23 decision](https://gss.mof.gov.cn/gzdt/zhengcefabu/201908/t20190823_3372928.htm). Using a formal filing as a possible input into the August choice is a deliberately generous assumption.

In the [model](tariff-game-design.md#exact-response-game), a high-cost buyer seeks verification when the expected load saving times the probability of success covers its private cost. A failed attempt looks like silence. Let p be the public probability of high cost and t the conditional chance of a successful report given high cost. Silence lowers Beijing's probability of high cost to p(1−t)/(1−pt). The high type may benefit even when the chance of listing changes little on average. A buyer who cannot document a costly substitution bears some of the cost of this sorting.

| Scenario | Products with access | Expected attempts | Expected high revelations | Mean prior → after silence | High burden change | Low burden change |
|---|---:|---:|---:|---:|---:|---:|
| Dated upper scenario | 180 | 15.25 | 10.67 | 0.340 → 0.298 | −0.00585 | +0.00130 |
| Everyone may apply | 3,836 | 265.03 | 185.52 | 0.318 → 0.284 | −0.00462 | +0.00088 |
| Free disclosure | 3,836 | 0 | 1,220.99 | 0.318 → 0 | −0.14605 | +0.00731 |

These are expected counts and changes in normalized burden relative to no channel, using the held-sector [predictions](bargaining-results.json). Average belief across accessible products and both states. Weight type-specific burdens by the probability of the type. High-type burdens include expected verification spending, 0.25 times the squared attempt probability conditional on that type. For free disclosure, silence denotes a revealed low type.

On the 180 accessible products the mean absolute listing probability change is **0.087 percentage points**. Broad access moves no product by a full point. Free disclosure moves 105 that far. Only one of the 137 delayed US proposals is in the dated pool. The [earlier calendar comparison](tariff-test.md#could-importers-have-warned-beijing-in-time) also found limited reach for own-product reports.

## Testing grants separately

After seeing the original performance we fixed the extra protocol at `4257b02` and the new [prediction digest](bargaining-challenge-lock.json) at `f51d313` before decoding and matching the six exclusion annexes. Search results had shown examples. This is an exploratory check of transfer to a different decision.

- For 180 first-window groups, use the [September 2019 notice](https://gss.mof.gov.cn/gzdt/zhengcefabu/201909/t20190911_3384638.htm) and [December 2019 notice](https://www.mof.gov.cn/zhengwuxinxi/zhengcefabu/201912/t20191219_3444518.htm). The three annexes have 22 entries, 14 limited by description, spanning 21 distinct eight-digit codes and 16 six-digit groups. Ten groups match the eligible sample.
- For 3,198 later-only groups, use the [February 2020 notice](https://gss.mof.gov.cn/gzdt/zhengcefabu/202002/t20200221_3472600.htm) and [May 2020 notice](https://gss.mof.gov.cn/gzdt/zhengcefabu/202005/t20200512_3512030.htm). The three annexes have 144 entries, 49 limited by description, covering 138 eight-digit codes and 123 groups. Ninety-five groups match. Exclude 458 groups without prior listing.

The [reader](tariff_game_grants.py) verifies the notices, hashes, consecutive row numbers and “ex” markers. Count any covered subline once at six digits. These decisions involved both refundable and nonrefundable relief. A covered description may apply to only a fraction of a code. Requiring a literal match to an earlier eight-digit line preserves the sample's grant labels. HS vintages and technical scope can still differ.

Use the **broad-access** response evaluated at the original pressure, averaging priorities within product. The later-only cohort could not have filed by August 23 through the second portal. Its score tests whether the incentive to document the modeled exposure transfers to later relief. There is no model of how officials separately screened applications.

| Risk set | Grants in comparisons | Pairs | Prior p | Success given high t | Report pt | US sales | Frozen trade |
|---|---:|---:|---:|---:|---:|---:|---:|
| First, unrestricted | 10 | 1,700 | 28.53% | 30.82% | 20.41% | 89.00% | 89.94% |
| First, matched | 6 | 28 | 14.29% | 53.57% | 14.29% | 92.86% | 85.71% |
| Later, unrestricted | 95 | 294,785 | 54.82% | 62.75% | 62.05% | 88.19% | 77.74% |
| **Later, matched** | **88** | **2,208** | **35.19%** | **49.64%** | **40.35%** | **82.84%** | **77.36%** |

Match on chapter and presence in each of six earlier Chinese annexes. Pool grant–nongrant pairs, with ties worth half. The main later comparison uses 1,031 products in 19 chapters. Weighting chapters equally gives 46.71% for pt and 83.29% for sales. The advantage over the prior ranges from −1.90 to +11.71 percentage points on removing one chapter. The deficit to value stays between 39.21 and 45.15 points. Reversing the report ranking gives 59.65% pooled. Ranking by the number of earlier sublines gives 52.69%.

Restrict later grants to whole sublines. With 72 positives, 66 contribute to 1,667 matched pairs. The report score rises to 44.45% against 79.00% for sales. Also dropping partial-only groups from the comparison leaves 1,630 pairs and gives 43.93% against 80.00%. The first cohort has only four informative chapters even with partial coverage. Whole-line coverage leaves **no** matched pair there.

A high-value product can have more potential applicants and a larger benefit from successful relief. A technical constraint can make a grant costly for Beijing. No application denominator separates these channels. The sign reversal between unrestricted and matched pairs warns against interpreting the unrestricted ranking as confirmation.

## Alternative information and controls

The [second prediction run](tariff_game_challenge_predict.py) kept the original five sector holdouts. These additional tests followed the main scores.

- **Missing quantities.** The [original BACI archive](target-inputs.json) identifies HS17 V202601. Its Readme gives thousands of US dollars and tonnes. We use 2017 and 2018 only, including 157 groups without positive bilateral sales in 2018. At least one missing non-US weight in either year makes 1,692 outside-volume changes incomplete. The main fit marks these and uses neutral changes. Substituting outside value changes in these rows yields **1.02749** for the family control and **1.03684** for the game. On the 2,144 complete groups the original predictions give 1.05374 and 1.06536. Value changes also reflect prices.
- **Administrative controls.** Add six prior presence flags and reverse-direction US import shares in both years, with threshold indicators at 75% and flags for missing shares. Held-sector loss falls to **1.02128** for the family control and **1.03004** for the matched game. Counts plus presence alone yield 1.04624. All estimates use the original penalty without tuning.
- **What the buyer knows.** Hide priority from the buyer and solve for one attempt probability using the average load difference across the two states. Retain state-specific government choices. Broad-access loss changes from 1.03666 to 1.03646. The largest absolute listing shift is 0.318 percentage points.
- **Imperfect certification.** Give the low type success probability 0.35 on a paid attempt. Its gain from avoiding load is a tenth as large. With interior effort, the low certificate rate is 0.1 × (0.35/0.7)² = 0.025 times the high rate. Update Beijing's belief after both messages. Broad-access loss becomes 1.03662, with no listing shift over 0.084 percentage points. The [tests](tariff_game_exercise.py) independently iterate both types' best responses.
- **What the US action reveals.** In the [original selection checks](tariff-game-composition.md#what-does-the-list-reveal) 397 of 1,011 families have positive pressure somewhere. Giving those families ¾ high-priority weight and others ¼ yields 1.10019 for the family control and 1.12481 for the game. Reversing the association gives 1.04095 and 1.03622. That marginal gain of 0.00473 falls short of the original threshold. Joint family loss still favors the control, 0.90260 versus 0.90312. Neither assumed signal was estimated.

## Search scope

We searched local titles and abstracts across all years, both sources, newest first, without requiring available text. The snapshots were PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`. The queries `"trade war" tariff retaliation` and `tariff China retaliation` each returned only arXiv 2602.18938. `tariff bargaining` returned arXiv 2507.12848 and 2408.13706 and PubMed 32875360, 22686661 and 16208881. The limit was five for those searches. `"tariff exclusions" China` returned zero at a limit of ten. No hit supplied a calibrated parameter or application record. These indexes miss parts of the economics literature and administrative data. The empirical checks use the [original sources](target-inputs.json), [filing notices](target-calendar.json) and [award ledger](bargaining-awards.json).

[Replay all 35 originals](tariff-game.md#replay). The evidence most likely to change the conclusion is a linked register of applications including denials and the share of a product's trade represented by each applicant, with both filing and review dates.
