# Evidence and replay for the retaliation study

The [main report](retaliation-transfer.md) gives the economic conclusions. Dates below separate selection inputs, policy labels and later checks. An ex post fit to other chapters is a description of these decisions.

## Replay

Run `just verify-retaliation-transfer` for the public checks and 66 tests including the three numerical cases. Run `just verify-retaliation-transfer-data .local` with the 252 named inputs for the full reconstruction of twelve reports. The numerical environment is pinned in the recipes.

Run the [frozen versions](../../releases/retaliation-transfer-v1.json) with `just replay retaliation-transfer-v1 retaliation-transfer`, `just replay retaliation-transfer-v1 retaliation-transfer-data` and `just replay retaliation-transfer-v1 knowledge`. Only the middle command needs the 252 saved inputs.

From the repository root in the offline project environment, run the public consistency check first. It requires no individual observations. Use the two numerical packages in the locked offline cache for raw replay and all tests.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH=.:research/capital-worlds
S=research/capital-worlds
uv run --locked --offline python "$S/retaliation_replay.py"
uv run --locked --offline python "$S/retaliation_replay.py" --pin-spec
trade_research_python() {
    uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python "$@"
}
trade_research_python -m pytest -q "$S"/test_retaliation_*.py
trade_research_python "$S/retaliation_replay.py" --root .local
```

The last command expects the paths printed by `--pin-spec` under the supplied root. The [replay](retaliation_replay.py) checks each input, rebuilds scores, assignments, counterfactuals and flow summaries, and compares the twelve public JSON reports **byte for byte**. It persists disposable projections and receipts inside `.local/retaliation-transfer/v1` relative to the working directory. Source, DuckDB version and recipe key the mass projections. The archive has 252 distinct inputs totaling 2,794,223,687 bytes. The original tariff study supplies 14 of those inputs. A failed hash check is a failed replay. Never overwrite old observations to make a check pass. The [public check](retaliation_verify.py) tests method hashes, sample coverage, ranks, mass and accounting identities. It does not rerun raw comparisons.

Use the code at `1ca5630` or a tree containing the same study files, the lab environment and seven earlier study files from `7fa559c`. Those are `tariff_inputs.py`, `target-inputs.json`, `trade_signal_data.py`, `trade_signal_events.py`, `trade_signal_fit.py`, `trade_signal_prior.py` and `trade_signal_prior.json`. Also keep `data/evidence.py`, `pyproject.toml` and `uv.lock`. No executable or checkout from the bargaining branch is required.

| What was fixed | Design | Digest before the indicated comparison |
|---|---|---|
| Dated scores before composition | `fd22f8b`, `7d418e3` and numerical amendment `b192eac` | [`6d31710`](retaliation-lock.json) covering 399,672 scalar scores |
| Matched products before annual and Chinese monthly requests | [`d56bb65`](retaliation-flow-protocol.md) | [`1060c7c`](retaliation-flow-lock.json) |
| Canadian months after annual comparison | [`c06e3f5`](retaliation-timing.md) | [`3129d3b`](retaliation-timing-lock.json) |
| US monthly mirror after seeing China annual reports | [`0ee3b49`](retaliation-mirror.md) | [`2ce4c3c`](retaliation-mirror-lock.json) |
| Proposed alternatives after first versus later comparison | [`5d1bf90`](retaliation-shortlist.md) | [`9f60ee5`](retaliation-shortlist-lock.json) |
| Beef suppliers after observing the dominant loss | [`2ba0519`](retaliation-beef.md) | [`3f3ee35`](retaliation-beef-lock.json) |
| Brazilian dispatch offsets after annual discrepancy | [`867e3c6`](retaliation-alignment.md) | [`ae1a25a`](retaliation-alignment-lock.json) |
| Dominance and regret on already known alternatives | [`ffaa9c8`](retaliation-preference.md) | [`78328c1`](retaliation-preference-lock.json) |
| Full tariff schedule constraints after observing dominance | [`d89524d`](retaliation-scope.md) | [`f2a4cae`](retaliation-scope-lock.json) |
| Movable exposure after the tariff menu comparison | [`e415c87`](retaliation-mobility.md) | [`6b55021`](retaliation-mobility-lock.json) |

The [timing addendum](retaliation-gap.md) at `80f089e` records the failed annual reconciliation and a sensitivity fixed after the failure, before comparing errors. The preference and scope rows lock filters over known outcomes. The final row introduces six previously unqueried products. All chosen methods and the first policy test are retrospective. The sole purpose of the commits is to separate what was fixed from what we saw later.

## Policy clock

The [source ledger](retaliation-inputs.json) includes the four Chinese annexes and both countries' tariff schedules. The [February](https://www.mof.gov.cn/zhengwuxinxi/caizhengxinwen/202502/t20250204_3955222.htm) 10% and 15% annexes have 72 and 8 lines. The [March](https://gss.mof.gov.cn/gzdt/zhengcefabu/202503/t20250304_3959228.htm) pair have 711 and 29. We count membership, with no intensity weighting. [April 4](https://gss.mof.gov.cn/gzdt/zhengcefabu/202504/t20250404_3961451.htm) announced a general 34% increment. It was [revised to 84%](https://gss.mof.gov.cn/gzdt/zhengcefabu/202504/t20250409_3961684.htm) for April 10 and [125%](https://gss.mof.gov.cn/gzdt/zhengcefabu/202504/t20250411_3961823.htm) from April 12. [May 14](https://gss.mof.gov.cn/gzdt/zhengcefabu/202505/t20250513_3963684.htm) ended those increases and left 10 points of the original 34, suspending 24. [August](https://gss.mof.gov.cn/gzdt/zhengcefabu/202508/t20250812_3969806.htm) extended the suspension by 90 days. [Order 10](https://gss.mof.gov.cn/gzdt/zhengcefabu/202511/t20251105_3975756.htm) extended it for a year from November 10. That is separate from [order 9](https://gss.mof.gov.cn/gzdt/zhengcefabu/202511/t20251105_3975755.htm) stopping March's selective measure.

[Canada's February order](https://gazette.gc.ca/rp-pr/p2/2025/2025-02-12/html/sor-dors15-eng.html) and the [first order effective March 4](https://gazette.gc.ca/rp-pr/p2/2025/2025-03-12/html/sor-dors66-eng.html) yield the same 1,256 regular 25% items. Exclude special chapters 98–99. Of 841 touched groups, 767 are complete and 744 survive the bridge. The [March 13 order](https://gazette.gc.ca/rp-pr/p2/2025/2025-03-26/html/sor-dors95-eng.html) and [April 9 vehicle order](https://gazette.gc.ca/rp-pr/p2/2025/2025-04-23/html/sor-dors118-eng.html) add 539 and 19 ordinary items. [September 1](https://gazette.gc.ca/rp-pr/p2/2025/2025-09-10/html/sor-dors181-eng.html) repealed the first order and removed non-steel and non-aluminum goods from the March 13 order. Steel, aluminum and motor vehicle measures remained with amendments. This is no clean reversal of all treatment.

The [March 4 consultation announcement](https://www.canada.ca/en/department-finance/news/2025/03/canada-announces-robust-tariff-package-in-response-to-unjustified-us-tariffs.html) named a possible C$125 billion further package. The [archived table](retaliation-addendum.json) in both snapshots has identical item sets and a March 4 issue date. Of 4,416 proposed codes, one is absent from the schedule. Keep 3,372 of 3,442 groups after excluding 70 touched by earlier choices. None of the exact proposed lines had been acted on in the first order. Five of the 468 March 13 groups overlap earlier choices at six digits. The three-chapter exclusion omits five more items than the eventual legal split, which removed 245 of 539. The [independent audit](retaliation_audit.py) reads the nested amendment schedules. Dropping all of 72–83 still gives the game .855 against .869 static. Including all chapters gives .805 against .818.

## Classification and dates

Use BACI's own release notes, ZIP member dates and checksums for [HS17 V202501](https://www.cepii.fr/DATA_DOWNLOAD/baci/legacy/202501/BACI_HS17_V202501.zip) and [V202401b](https://www.cepii.fr/DATA_DOWNLOAD/baci/legacy/202401b/BACI_HS17_V202401b.zip), dated January 30, 2025 and April 9, 2024. These dates precede publication of the lists. V202501 has only two days' lead on the first Canadian announcement and five on China's. A legacy mirror cannot prove when an official first saw those exact bytes. We checked release dates and units in each Readme and required ZIP members no later than the stated release date. The archive server itself has later timestamps. The historical US mapping and election geography come from the [original manifest](target-inputs.json). Keep the 2017 US sales and geographical screen for China. A unique manufacturing industry with at least 20 establishments across at least five counties each wholly in one House district is required. The [original rule](tariff-protocol.md#menu-and-training) uses 2016 establishment and election geography and yields 3,836 groups before concordance losses. The electoral fraction itself has no weight in any rule. Canada requires positive local sales and a single manufacturing NAICS, independent of Chinese incumbency. No later denominator, 2025 roster or 2024 trade enters the scores. The UN catalog dates the 2024 China annual extract to June 14, 2025 with a July 4 update. Canada's first 2024 annual release was February 27, 2025 with an update in May 2026. Use neither for dated predictions.

From 5,384 BACI entries remove explicit transfers in both numeric columns of [WCO Table I](https://www.wcoomd.org/-/media/wco/public/global/pdf/topics/nomenclature/instruments-and-tools/hs-nomenclature-2022/table-i_en.pdf?la=en) (685 numbers across both editions, including all 313 extracted from [Table II](https://www.wcoomd.org/-/media/wco/public/global/pdf/topics/nomenclature/instruments-and-tools/hs-nomenclature-2022/table-ii_en.pdf?la=en)), a pooled oil code, a discontinued code and a residual. This gives 5,066 candidates. Prose changes and mixed grades can escape numeric checks. China and Canada show 8,960 and 7,265 ordinary national items over the same 5,612 groups. The [Chinese schedule](https://gss.mof.gov.cn/gzdt/zhengcefabu/202412/t20241230_3950785.htm) links a later PDF and [Canada's archive](https://www.cbsa-asfc.gc.ca/trade-commerce/tariff-tarif/2025/menu-eng.html) can incorporate changes. They audit labels only. All 40 sublines of the 12 partial Chinese groups agree across 2024 and 2025 schedules. In the UN tariff-line series, US partner 840 gives 154 records across eight partial groups. Every subtotal agrees exactly with the HS6 partner 842 series, including no trade returned in four. One wholly listed group changes internal codes and contributes $768.

The successful prediction run checked reads of 18 individual sources. These were the two CEPII archives, two WCO tables, Canada's 2018 list, five earlier US bridge and geography files, and eight older Chinese lists. [Independent streaming checks](retaliation_audit.py) on 674,276 relevant BACI rows for 2017 and 720,550 for 2023 reproduced the original menu and every dated US bill and share for 4,137 Chinese and 4,921 Canadian positions. The 2023 check found 22 tiny input deviations from integral kg or dollars, at most 0.00000001 in those units.

**Historical roster check.** Canada's [2018 announcement page](https://www.canada.ca/en/department-finance/programs/international-trade-finance-policy/measures-steel-aluminum-businesses/countermeasures-response-unjustified-tariffs-canadian-steel-aluminum-products.html) was modified on **June 19, 2025**. Its table reflects the pre-2025 amendment. After noticing the date we independently [checked](retaliation_history.py) the [2018 steel and aluminum order](https://gazette.gc.ca/rp-pr/p2/2018/2018-07-11/html/sor-dors152-eng.html) (150 lines), [other goods order](https://gazette.gc.ca/rp-pr/p2/2018/2018-07-11/html/sor-dors153-eng.html) (79) and [2019 deletion](https://gazette.gc.ca/rp-pr/p2/2019/2019-05-15/html/sor-dors111-eng.html) (four). All 225 resulting eight-digit items match the score input exactly. “Prior Canadian list” throughout means this amended set of 204 HS6 groups. The check sits after the score digest and changes no score. The WCO documents carry November 2020 metadata. The national schedules have later PDF dates and enter solely in retrospective classification and counterfactual constraints.

The [historical accounting](trade_signal.md#measurement) treats an absent origin as zero if any origin is present for that product in BACI. A missing product or a positive flow without usable quantity remains unknown. The later UN series uses a stricter convention for missing US records. Persistence asks whether the net outside gain still covers the initial fixed gap another year later, even if US exports recover.

The 2019–21 Chinese training history in V202501 contains 1,667 losses among 4,327 observable opportunities, with full coverage in 484 of 1,311 measurable losses. Allowing for missing observations and nonnegative partial quantities gives 36.3–50.5% for conditional coverage. The same recipe yields 509/1,344 in the earlier release and 474/1,319 in [V202601](trade_signal_prior.json), used solely for comparison along with the later 2017 and 2023 slices. [Revision audit](retaliation-revisions.json)

Refitting at the same 2022 reference year across the first two vintages gives Q rank correlation .710 on 1,128 common Chinese groups, gaining 51 eligible groups and losing 128. Updating only the 2023 slice in the January exercise to V202601 gives .980 on 1,084. In an ex post intersection of 718 March alternatives including 38 chosen, hold the earlier budgets, membership and dependence fixed. Among just 17 close alternatives the percentile of **unweighted** P goes from 41 to 94 solely on updating the 2022 data and fits. Q moves from 76 to 41 and then to zero using 2023 probabilities. Dollar-weighted P moves from 53 to 82 to 94, while the joint rank moves from 71 to 71 to 59. Neither robust percentiles nor precision can be inferred from this support.

## Strategic identification

Let B measure US sales, S their fraction of the buyer’s market and T the destination share of US exports. The control is .2 log B + T − S + .5 E + I + .5 log(1 + past appearances). E marks a single [Census end-use](https://www.census.gov/foreign-trade/guide/sec2.html) prefix of 0 or 4. I averages smoothed former-list fractions in HS4 and NAICS6. Earlier announcements count appearances, including delayed actions. China listed 118/120 eventual choices previously, but also 3,103/3,202 omitted products. The [protocol](retaliation-protocol.md#locked-alternatives) spells out the alternatives. The first reconstruction hit an endpoint on a rounded probability grid before any list comparison. We moved logits inward by half a grid unit at endpoints and included .01 trimming as a sensitivity.

Use the immediate full-pressure, no-report continuation of `ddfb6c0`, `research/capital-worlds/tariff-game-design.md` and `tariff_game_model.py`. The optional comparison to that source agreed on 61,206 evaluations. Its file SHA256 is `25451b73598346b72c235da143730603790d1af85caf61a8f190d0a61898dd4a`. The [local formula](retaliation_predict.py) assumes public vulnerability V, public cost index p and payoff N = V − 2.5(.1 + .9p). A US concession after learning a uniform cost up to H avoids .4V and yields reward R to the retaliator. With q = min(1, .4V/H) the increment is N(1 − .4q) + Rq. H = 1 and R = 2.5 are scenarios. We did not observe a concession, infer private costs or estimate either constant.

**Sharp rank ceiling.** For each product compute its game midrank minus its linear midrank against every peer, including selected peers. The pair differences are antisymmetric, so selected-versus-selected contributions cancel. For any k selected of n, sum their differences and divide by k(n−k) to obtain the chapter change in concordance. The sum of the k largest is its maximum. Average across informative chapters. The [bound](retaliation_challenge.py) is attainable allowing every assignment with the given chapter counts. No additional cost or family constraint can increase it.

* With one concession for the whole package, [exchange one item](retaliation_contest.py) within chapter with all other choices fixed. Among 7,708 swaps changing the bill by at most 5%, shared-response concordance was .634 versus .640 for the control. The response ranking disagreed with reweighting in just 21 swaps.
* Give each feasible within-chapter subset probability proportional to the exponential of its sum of scores. At unit scale the game cost .301 nats per eligible position in informative Chinese chapters against .266 uniform and .282 control, lower is better. Canada gave .286 against .318 uniform but .282 static. The subset exercise, exact whole-family budgets and rank limits followed primary scoring.
* In [explanatory logistic fits](retaliation_crossfit.py) holding out chapters modulo five, the change in chapter-averaged concordance from adding relief to a less flexible model was .0195 in China and .0065 in Canada. Squares and interactions of ordinary exposures span the strategic term. The gains became −.0001 and −.0006. Adding shipment terms to flexible controls gained .0390 in China but lost .0003 in Canada. Deleting one Chinese chapter at a time gave −.0032 to +.0500. Other 2025 labels trained these comparisons.

## Support and alternatives

The Chinese sales gain ranges from −.0161 to +.0003 across chapter deletions. The shipment gain ranges from −.2334 to −.0693. The corresponding central 95% ranges across 5,000 chapter resamples are [−.162, +.0003] and [−.402, −.0036]. They are perturbations of a few chapters in one episode. Within HS4 just 20 sales selections and 11 with physical scores are informative. Excluding partial groups changes shipment concordance to .565 versus .722 for the loss tilt. Relaxing the original geographic and incumbency condition gives .612 for the game and .617 for the control across 3,452 single-industry manufactures.

The [primary baskets](retaliation_baskets.py) draw 20,000 equal-probability subsets at observed chapter counts. Among 3,587 Chinese shipment baskets within 5% of the bill, mean Q is .356 on the actual list versus .378 median, percentile 0.56. Fix HS4 counts and the percentile rises to 65.8, but only 11 positions can move. For the first Canadian package actual mean Q of .296 exceeds all 6,076 retained baskets, median .272. Under a [whole-family rule](retaliation_blocks.py), 87 Chinese sales selections are in fully selected multi-item families against 49.6 expected under chapter quotas. The subsequent [exact check](retaliation_exact.py) uses suffix counts and minimum and maximum feasible expenditures to enumerate **separate** round budgets. It removes the observed basket and gives ties half weight. These percentiles are conditional on opportunities and constraints assumed by the researcher. They are not probabilities of selection.

Simple direct rankings also perform poorly. Across the six informative Chinese shipment chapters, ranking by B × P gives .595 and B × P × Q gives .587. Replacing B with tonnes raises .680 for tonnes × P to .688 for tonnes × P × Q. Using V changes .730 to .541. Applying the [matching rule](retaliation_match.py), the joint tilt wins 19 of 34 comparisons versus 20 for the control. An odds ratio of 19/15 from unobserved selection could generate the former fraction in expectation. Two flips erase the majority. Tightening to same heading, previous status, end use and a twofold value ratio leaves only two pairs. These failures of common support matter more than a conventional standard error.

## The feasible alternatives

Rank is sensitive to both the comparator and the support. Here are other prespecified controls, with each column scored separately on the row's support. The [complete choice tables](retaliation-choice.json) include separate dates, opposite buyers and top baskets. At random the ranking score is .500.

| Last year and sample | US bill | Old industry fraction | Appearances | Control | Control + P tilt | Control + Q tilt | Both tilts |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2023 China sales | .611 | .441 | .559 | .629 | – | – | – |
| 2023 China shipment support | .573 | .458 | .534 | .656 | .727 | .470 | .565 |
| 2022 China shipment support | .531 | .491 | .582 | .576 | .646 | .463 | .483 |
| 2023 Canada shipment support | .554 | .605 | .526 | .688 | .715 | .716 | .658 |
| 2022 Canada shipment support | .622 | .615 | .524 | .690 | .700 | .714 | .689 |

February's 26 listed sales positions have comparisons in two chapters. The game scores .192 versus .217 for the control and .500 for a constant. Its 18 shipment positions have just one informative chapter, scoring .208 for both tilts and .302 for the loss tilt. March's 94 listed sales positions include 68 comparable choices across eight chapters. Game and control scores are .732 and .733. On the two separate primary-production samples, game and linear scores tie at .952 in agriculture and related goods (eight informative selections out of 115) and .690 for mining (six out of six). Neither the three farm nor four mining matches has even one complete 2024–25 pair. Primary goods never receive shipment scores.

Within China on shipment support, US tonnes alone score .671, outside origin count .510, the combined rule with a simple share prior .605 and the combined rule after trimming .565. Looking nationwide for the 73 chosen products yields 17 hits with the combined rule against 18 for control plus P and 13 for the control. Supplying every chapter's actual count raises these to 48, 47 and 50. A constant achieves 46.34 with fractional ties. For the full 120 positions the game retrieves 11 nationally and 79 with counts. The control retrieves 14 and 81. The game scores .655 against control .670 on the earlier sales vintage.

The [trade-off](retaliation-preference.md) uses exactly the same shipment positions as the family exercise. Per US dollar, give a US loss score P a penalty a P(1 − Q) for outside growth falling short. The result interpolates between P at a = 0 and P Q at a = 1. For each alternative the difference from the choice is a straight line in a. The [calculation](retaliation_preference.py) scans the upper envelope over the closed interval [0, 1] for the smallest regret, the best alternative's remaining advantage. It compares exact integer totals and rational intersections, including simultaneous ties. It also counts the fewest necessary exclusions among additional families by removing every alternative containing an unavailable family. These hypothetical exclusions leave every actual item available.

| 2023 March scenario, dollar-weighted shares | Alternatives | Beat both | Higher P | Higher P Q | Minimum regret in basis points |
|---|---:|---:|---:|---:|---:|
| Chapter and family conditions, bill within 5%, both dependence means within .01 | 1,565 | 22 | 24 | 1,441 | 2.09 |
| Also one transferred rate per changed chapter and complete groups | 1,296 | 22 | 24 | 1,193 | 2.09 |
| Also preserve each chapter's number of national items at those rates | 114 | 9 | 9 | 103 | 2.09 |
| Also preserve six-digit NAICS counts | 2 | 0 | 0 | 0 | 0 |
| Tighten the first row to 1% and require no lower control and old listing count | 222 | 1 | 1 | 217 | 0.85 |
| Apply those tighter requirements to the national item comparison | 6 | 1 | 1 | 5 | 0.85 |

The [national constraints](retaliation-scope.md) freeze all tariff lines outside the changed manufacturing positions. Requiring complete movements of each HS4 heading on the **full** schedule, while preserving those decisions and item slots, leaves zero comparisons. An extra eight-digit line is never assigned to the score of an unmeasured product. All slots are [checked again](retaliation_robust.py) by transferring duties line by line. The check independently compares gains and searches combinations of family exclusions.

On the first row, the smallest count beating the choice at any single weight is 24. The set of winners can vary with the weight. With a fixed weight of zero, one half or one, excluding 3, 4 or 7 of the nine new families respectively would suffice for exact maximization. On the third row, two of six unavailable families could remove all nine examples improving both. The earlier data leave nine national alternatives and one beats both. February with the January release has only two initial alternatives and one after the slot check. The observed choice can maximize some blends there.

Using **totals** scaled by the observed bill instead of each basket's own bill rewards more expenditure. On the first row, 562 alternatives improve both, and minimum regret is 17.84 basis points. If one unmeasured benefit per dollar can vary by product, the largest necessary adjustment is concentrated on changed positions. Allow +d on all chosen positions and −d on all others. This favors the observed basket against every alternative at once. Common positions cancel. Divide each alternative advantage by the sum of changed dollars on both sides and minimize the upper envelope. The minimum allowance is .0994 objective units per changed dollar even under the tighter rule on row five. Such scores are hypothetical, without a conversion into dollars of welfare. [Trade-offs](retaliation-preference.json) · [National scope](retaliation-scope.json)

### How little can change

The [mobility check](retaliation-mobility.json) includes every eligible position in the latest nearby menus, 92 distinct groups across the two Chinese rounds. The combined requests repeat 477 earlier records and 39 earlier absences exactly. Six new goods add 36 observations. We saw most outcomes, the earlier basket comparisons and tariff constraints before choosing this test. It supplies a coverage audit.

For all 1,565 March alternatives, the same 37 of 55 choices remain in every basket. At most 4.49% of the 2023 bill can leave in any one comparison. All potentially changed choices carry 4.61% of that bill, 1.17% of its observed shortfall using the same 2023 weights, and 1.19% of the **entire** observed manufacturing shortfall using listed 2024 dollars. The alternative families introduce only 17 additional products. The February alternatives can change just one position worth 0.99% of their dated bill.

Take the 114 March alternatives with the national item and rate restriction. Compare added to dropped positions using 2023 US dollar weights and the actual 2023 bill as the fixed denominator. Unchanged goods cancel even where an outcome is missing. Let any missing or below-floor outcome take any value in [0, 1]. The [bounds](retaliation_mobility.py) use the actual outcome of an omitted good, which would be free to change if it received a new tariff. Each cell counts alternatives with the indicated difference in the weighted outcome under every allowed completion. Larger values need not be socially preferable.

| Observed outcome, alternative minus choice | Strictly positive | Strictly negative | Tied or unresolved |
|---|---:|---:|---:|
| 2023–24 US large loss | 21 | 63 | 30 |
| 2024–25 US large loss | 15 | 27 | 72 |
| 2023–24 loss with full coverage | 0 | 0 | 114 |
| 2024–25 loss with full coverage | 18 | 27 | 69 |
| 2024–25 fraction lost on large declines | 7 | 31 | 76 |
| 2024–25 fraction filled on those declines | 12 | 29 | 73 |

Only 35 of 1,565 alternatives and four of 114 have all changed positions measured in both intervals. None of the four uses the newly acquired products. With unestimated weights only, none of 1,565 is complete and 107 of the 114 post-period loss comparisons are unresolved or tied. The imbalance before the intervention and extreme overlap of alternatives defeat an interpretation as tariff effects.

## Flow evidence

The [annual assignments](retaliation-flow-lock.json) include 53 pairs for China, 34 on shipment support, 230 and 106 for Canada, plus three farm and four mining pairs kept apart. Samples overlap. Use **net kg**. Missing US or World is unknown, and nonpositive mass with trade is unweighed. On Chinese assignments 21 fail size, 11 first fail US presence and two first fail World presence. Only three of the 53 share HS4. Of 19 complete pairs, one shares HS4, 17 share end use and all share the previous-list indicator. The mean absolute difference in US market share is 9.91 percentage points. On losses four pairs favor the target against two favoring the control. On the joint event three favor the target against one. Dropping the size rule gives 13 versus 10 losses and **5 versus 6** joint events among 28 pairs. Counting a missing terminal US record as zero when World is present gives 9 versus 7 losses and 4 versus 3 joint events among 20. With all nonsmall pairs and each observed side fixed, missing outcomes can give listed minus control loss counts from −6 to +12 and joint counts from −9 to +9. On 11 pairs with alternate unestimated kg, the counts are 4 versus 2 losses and 2 versus 1 full. A separate match restricted to shipment support has 19 of 34 pairs complete in China, 88 of 106 in Canada. Compare Brier scores (mean squared probability errors, smaller is better) to the Chinese training frequencies on that vintage. The sector baseline uses only local information and chapter for conditional coverage.

| Buyer and outcome | Events / cases | Pooled rate score | Sector baseline | Dated P or Q |
|---|---:|---:|---:|---:|
| China, loss | 15 / 38 | .2390 | – | .2325 |
| China, full given loss | 6 / 15 | .2409 | .2322 | .2354 |
| Canada, loss | 45 / 176 | .2071 | – | .1856 |
| Canada, full given loss | 14 / 45 | .2177 | .1885 | .1830 |

Canada's apparent advantage on conditional coverage reverses under some single-chapter deletions. The comparison is selective and two years removed from the last predictor slice. It evaluates a historical propensity on realized losses. These scores say nothing about buyer-specific outside options under a counterfactual tariff.

The [annual China series](https://comtradeapi.un.org/public/v1/getDa/C/A/HS?reportercode=156) lists 2025 from September 22, 2026. Both [monthly](https://comtradeapi.un.org/public/v1/getDa/C/M/HS?reportercode=156) and [tariff-line monthly](https://comtradeapi.un.org/public/v1/getDaTariffline/C/M/HS?reportercode=156) stop at December 2024. The [US export mirror](retaliation-mirror.json) leaves six pairs in June–October, with three US declines against one. No pair has all weights unestimated. Only one remains on adding Hong Kong. Just 4 of 39 common annual destination-weight comparisons agree within 10%. Export versus import dates, origin, valuation, redistribution and estimation can all differ.

For [Canada](retaliation-impact.json) 155 complete annual pairs show 40 versus 24 losses but only 8 versus 7 joint events. The second order later touches four targets and 54 controls by HS6. Removing affected pairs gives 33 versus 20 losses and 6 versus 5 joint events among 128 pairs. Of 1,532 complete annual and monthly weight comparisons, 1,429 agree within 1%.

| Fixed 141-pair panel | Jan–Feb | Mar–Aug | Sep–Dec |
|---|---:|---:|---:|
| US losses on choices / controls | 17 / 19 | 52 / 24 | 49 / 24 |
| Loss and full apparent coverage | 6 / 4 | 15 / 8 | 10 / 5 |

The excess loss rate during implementation exceeds January–February by .213, with .180–.248 across chapter deletions. It exceeds September–December by just .021, with −.022 to +.072. The temporary-loss test fails. Only two pairs have unestimated net kg throughout. Unestimated alternative kg leave 34 pairs and losses of 4/4, 9/3 and 12/4. [Ontario suspended sales of US beverage alcohol](https://www.lcbo.com/content/lcbo/en/corporate-pages/about-LCBO/media-centre/press-releases/2025/03-04.html). Removing chapter 22 and later orders leaves 112 pairs with losses of 14/16, 37/18 and 39/16. Requiring identical unambiguous end use leaves 81 with the same lack of reversal. [Processing relief](https://gazette.gc.ca/rp-pr/p2/2025/2025-04-23/html/sor-dors119-eng.html) and [remission depending on use and claims](https://gazette.gc.ca/rp-pr/p2/2025/2025-05-07/html/sor-dors122-eng.html) also complicate exposure. An end-use label cannot identify receipt of relief.

## Quantity and revenue

The [shortfall account](retaliation_shortfall.py) keeps products distinct. For measured losses of at least 30%, let U be initial US kg, D the US fall, G the **net** outside gain and w the recorded 2024 US dollars on listed national items. Compare the sum of w min(D, max(0, G)) / U to the sum of w D / U. Other measured positions contribute zero to both sums. Net kg refer to goods mass. Every year's market measure is imports by origin. No subtraction of re-exports or domestic production is possible. This is a value-weighted comparison of within-product physical changes. There is no current-year price or realized 2025 weight in the exposure. Where some national items are excluded the changes still use the HS6 series.

* On [manufacturing support](retaliation-access.json), 63 measured groups account for 99.93% of the observed $3.11 billion. The five largest account for 77.72%, and the inverse sum of squared bill shares is just 5.68. Screened-out positive-weight positions could move the 35.73% filled share to 35.67–35.85% if they lost all initial trade and got either none or all back. These extremes do not cover unrecorded initial sales, different grades, timing, missing domestic demand or price error.
* Removing each HS4 in turn gives 26.54–42.01%. Using unestimated net kg gives 35.04%, alternative kg 36.16% and whole groups 35.73%. A check requiring outside unit values between half and twice the US in both years, and US unit values within a factor of two over time, gives 37.87%. Removing chapters 02 and 16 gives 47.28% but retains just 13.09% of the bill. With pre-decision **2023 BACI** weights across 60 measurable positions in both periods, the share rose from 9.91% for 2023–24 to 26.82% for 2024–25.
* The [March USDA report, p. 2](https://apps.fas.usda.gov/newgainapi/api/Report/DownloadReportByFileName?fileName=USA+Dairy+Pork+and+Poultry+Registrations+Renewed+while+Beef+Remains+Overdue_Beijing_China+-+People%27s+Republic+of_CH2025-0056.pdf#page=2) identified about 386 of 654 US beef establishments with overdue registration. The [September report, p. 19](https://apps.fas.usda.gov/newgainapi/api/Report/DownloadReportByFileName?fileName=Livestock+and+Products+Annual_Beijing_China+-+People%27s+Republic+of_CH2025-0165#page=19) reported over 400 with registrations still expired. Counts do not identify export weights. In these data four fresh and frozen beef groups represent 45.63% of the listed manufacturing bill and 73.98% of its observed weighted shortfall.

## The beef discrepancy

These [four groups](retaliation-beef.md) were selected after seeing their importance. The subsequent [partner results](retaliation-partners.json) test the interpretation of those observed losses. The full group comprises the intersection of March selections and the dated manufacturing menu in HS4 0201 and 0202. No claim about all beef, cattle or individual export establishments.

All 152 China-reported records in the separate extract have unestimated net kg and the same alternative kg. World and US mass and dollar totals agree with the earlier extracts in 24 comparisons. Summing every origin balances all 12 group-years, allowing zero for an absent origin in the decomposition only. China reported 138,136 tonnes from the US in 2024 and 55,783 in 2025. Outside suppliers grew by 10,374 net tonnes. Capping positive **net** growth at each product's loss gives 31,737 tonnes or 38.54%. Allowing negative changes to cancel across all four gives 12.60%. Capping only the positive origin increases gives 82,247 tonnes or 99.87%. No group individually closes its gap. In 2023–24 two groups lost at least 30%, one fully covered its loss and the capped net share was 99.14%.

Restricting to continuing suppliers with previous unit values 0.8 to 1.25 times the US price within the product gives **more** apparent coverage at 74.64%, while retaining just 4.55% of outside base kg. Widening to 0.5 to 2 gives 44.43% coverage on 10.04% of outside base kg. Screening away suppliers who lost sales can inflate coverage. Unit values cannot resolve cuts or grade.

**US reports.** All 12 annual export weights for 2025 in the US extract for China, Hong Kong and World are estimated. Taking those estimates literally, US exports to China fell 81,385 tonnes, while other destinations rose 147,527. Adding Hong Kong to China changes the fall from 51.73% to 27.72%. Annual US export **dollars** to China fell 68.79%, versus 0.87% elsewhere. Neither the estimates nor a geographic regrouping establish diversion.

| US export dollars, same two groups in all four windows, 2025 vs 2024 | Jan–Feb | Mar–May | Jun–Oct | Nov–Dec |
|---|---:|---:|---:|---:|
| China | +5.0% | −51.1% | −92.5% | −96.4% |
| Other destinations | +5.2% | +17.2% | −4.6% | −0.2% |

The monthly pattern points to a destination-specific disruption in reported value. There is no complete unestimated US mass panel. Several measures changed at once. Low November–December sales after the November 10 change cannot distinguish continued barriers, transport lags and reduced demand.

**Other exporters.** The five leading non-US suppliers from 2023 have 18 of 20 usable export routes. Argentina's 2023 report uses HS17, the rest use HS22 on these unchanged numbers. Exporters report 426,380 tonnes of gross gains to China. Pair every increase with any simultaneous decline in that supplier-product's sales to all other destinations. The sum of the smaller amounts is only 64.6 tonnes (0.015%). Unestimated data alone give 0.012%. Including Hong Kong gives 0.059% on 16 routes. Total trade to third markets can grow despite displaced shipments. This is a coincidence check, with no upper bound on diversion.

Among 15 routes covered on both sides, the exporters reported **+314,894** tonnes to China versus **+10,374** on China's side. Direction agrees on 12 routes, but only 20 of the 30 end levels are within 10%. An origin and an export destination can refer to different economic relationships.

**Dispatch dates.** We fixed six [calendar conventions](retaliation-alignment.md) on 2,011 Brazilian records from [MDIC](https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta). Use CO_PAIS 160 and KG_LIQUIDO by CO_MES and first six NCM digits. One common product covers over 99.99% of the Brazil-to-China mass in each year. Unshifted MDIC annual totals are within .006% of the UN export series. We committed 864 monthly kg calculations before opening the 24 China monthly records by origin. China's 2023 monthly sum exceeds the annual value by 56.1 tonnes in 1.177 million. The strict one-kg agreement test **failed**. The 2024 sum is exact.

In the separate [bounded sensitivity](retaliation-gap.md), use the 2023 sum of absolute monthly discrepancies to select a calendar. Its margin over second place was 15,603 tonnes. Changing the winner requires at least 7,801.7 tonnes of total absolute revisions by the triangle inequality. Every same-direction allocation of 56.1 tonnes preserves the ranking. Opposing revisions can exceed that amount. Averaging the previous two dispatch months cuts the 2024 error from 15.84% to 6.54% of annual arrivals. Omitting any one month leaves an improvement of 8.16–10.60 percentage points. Applying that rule only to this known Brazilian route still leaves 245,786 tonnes of the original 304,521-tonne difference on the 15 routes. All six calendars leave at least 73.97%. China monthly 2025 data remain missing. This [calculation](retaliation-alignment.json) cannot identify shipment dates.

## Sources and search

Read the local paper catalog before retrieving original material. The two snapshots were `full-pubmed26n1767-e21942ab6af869c6` and `reading-04566c8439fd6f69`. Searched newest first across all dates with `lab-papers --json search QUERY --scope abstract --limit 5`, no full-text filter. The query `"retaliatory tariffs" China` returned `arxiv:2506.00999` and `pmid:40544815`. The query `"tariffs" "trade diversion" China` returned `pmid:34826071`. None supplied a list, released trade vintage, buyer approval or premise used here. The catalog misses much of economics, legislation, agency archives and customs data.

The following abstract searches were empty.

```text
"trade war" "tariff retaliation"
"tariff targeting"
"retaliatory tariffs" political
"retaliation" "substitution" China
"beef" "US" "China" "market access"
"Canada" "boycott" "tariffs"
"tariffs" "125 billion" Canada
"counter tariffs" Canada
"beef" "trade diversion" China
"beef" "China" "import substitution"
"beef" "registration" "China" USDA
"Brazil" "China" "beef" "Comex Stat"
"beef" China "mirror statistics"
"shipping time" China "trade statistics"
"Canada" "surtax" "2018" steel
```

The policy and input links above lead to the primary sources. The official [UN Comtrade client](https://github.com/uncomtrade/comtradeapicall) documents public previews. Responses can be revised after retrieval. The [request builder](retaliation_plan.py) and subsequent plan modules recreate the parameters for comparing request hashes. Original responses, rosters and rankings remain private. Replay uses no network calls. Two Brazilian files `EXP_2025.csv` and `PAIS.csv` have the same bytes as in the [earlier Brazilian archive](../leverage/buyer-inputs.json), used for [other products](../leverage/buyers.md). They are included here under their own digests.

| Ledger | Files | Use |
|---|---:|---|
| [Earlier tariff study](target-inputs.json) | 14 | 13 early files plus BACI V202601 for revision checking |
| [Originals](retaliation-inputs.json) | 29 | Two dated BACI releases, WCO concordances, earlier Canada list, subsequent laws and annexes |
| [Supplements](retaliation-supplement.json) | 13 | Availability, Chinese tariff lines, earlier schedule, Canadian follow-up orders |
| [Buyer reports](retaliation-customs.json) | 81 | Annual and monthly UN Comtrade extracts |
| [US export records](retaliation-mirror-inputs.json) | 25 | US catalog plus 24 export months |
| [Candidate and access sources](retaliation-addendum.json) | 9 | Archived proposals, announcement, registration, remission and local sales restrictions |
| [Beef partners](retaliation-beef-inputs.json) | 45 | Buyer and exporter reports by origin or destination |
| [Brazilian dispatch records](retaliation-dispatch-inputs.json) | 6 | 2022–25 official exports, country table and definition |
| [China monthly records](retaliation-arrival-inputs.json) | 24 | Timing check for Brazil |
| [Alternatives](retaliation-mobile-inputs.json) | 3 | Repeated China annual reports on complete menus including six additional groups |
| [Canadian historical law](retaliation-history-inputs.json) | 3 | Confirm the dated content of a historical list on a later-modified web page |
