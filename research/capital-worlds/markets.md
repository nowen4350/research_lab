# Would we have looked in the right places for Chinese competition?

**No.** Selecting ten customers where the US and China both sold heavily in 2020 captured **31.3%** of the subsequent simultaneous US share loss and Chinese share gain. Picking the ten biggest US customers captured **38.9%**. One market accounts for the difference. A reassignment of **0.73%** of estimated Chinese sales can make the first list win.

This is a test of where to look. A China-based producer can adopt free tools and sell a physical good without exporting a dollar of computer services. The [robot fleets](fleets.md) and [software fees](payments.md) measure different channels.

## What was fixed

[The plan](markets-plan.md), [predictions](markets-lock.json) and [rule](market_calls.py) were sealed at `8f15384` before reading amounts from [the OECD–WTO BaTIS BPM6 file](https://www.wto.org/english/res_e/statis_e/daily_update_e/OECD-WTO_BATIS_data_BPM6-1.zip). Then `b7eecd7` sealed a [digest](market-selection.json) of both lists and all eligible 2020 inputs, using [a 2020-only query](market_selection.py). Related national data and broad regional statements were already visible. The [December 21 announcement](https://www.wto.org/english/news_e/news26_e/serv_21dec26_590_e.htm) covers 2005–25. The [bulk table](https://www.wto.org/english/res_e/statis_e/trade_datasets_e.htm) and embedded workbook say November 2026. We also compared the older [standalone codes](https://www.wto.org/english/res_e/statis_e/daily_update_e/OECD-WTO_BATIS_codes_BPM6-1.zip). The revised matrix can use future observations to fill earlier years. This is a retrospective rule comparison, with no real-time information advantage claimed.

Take SI2, computer services. It includes much more than licenses and misses some software rights. Use balanced exports to 198 third economies in each comparison year. From 203 economy codes remove the US, mainland China and rest of world. Two historical entries (AN and YU) lack current rows. Hong Kong and Macao remain separate. Import totals include rest of world. All amounts are nominal current US dollars.

For a destination with exports u and c from each seller, sum min(u,c) over destinations. This is a ceiling on amounts that could match one for one at observed spending in the same market. Without product-level evidence the actual substitutable amount could be zero. Dividing each vector by its own total before summing minima gives geographic overlap O. It equals one minus half the sum of absolute share differences.

## The four aggregate calls

| Balanced estimate | 2015 | 2020 | 2025 |
|---|---:|---:|---:|
| Smaller amount per market, summed ($bn) | 6.890 | 12.207 | 20.379 |
| Multiple of direct US sales to China | 6.42 | 4.13 | 6.02 |
| Geographic overlap | 59.96% | 55.24% | 57.59% |
| Destinations with reports for both suppliers | 25 | 32 | 3 |
| Share of matched dollars in those destinations | 20.30% | 20.77% | 5.55% |

Two calls held. Overlap exceeded half and less than half its dollar value had reporting support on both sides. Two failed. It did not reach ten times direct sales and geographic overlap declined from 2015. Omitting any one 2025 market still yields 5.25–6.02 times direct US sales and 54.23–67.29% geographic overlap.

A report means a numeric export or corresponding import **for that supplier**, even zero. It need not equal the reconciled amount. Of the 198 in 2025, US exports have 70 direct reports, Chinese exports zero. Importer reports cover five US links and three Chinese links. Their unions with the supplier reports cover 72 and three. Only two markets support both supplier sides in both 2020 and 2025.

## Who is ahead depends on the series

| 2025 world computer services exports ($bn) | US | China |
|---|---:|---:|
| Reported by exporter in this release | 81.252 | Missing |
| Final estimate before balancing | 81.252 | 108.078 |
| Balanced estimate | 99.271 | 33.343 |

The [methods paper](https://www.wto.org/english/res_e/statis_e/daily_update_e/OECD-WTO_Batis_methodology_BPM6.pdf#page=39) defines E3, attached to the Chinese world amount, as estimation using earlier or later shares. All 198 Chinese third-market export entries carry gravity codes M2.1, M2.2 or M2.3. Some importers also report a value. Reconciliation can combine two estimates. The [balancing procedure](https://www.wto.org/english/res_e/statis_e/daily_update_e/OECD-WTO_Batis_methodology_BPM6.pdf#page=17) also reconciles hierarchies. The PDF is dated January 2025, including the identical copy inside the November 2026 archive. It does not document each revision separately.

The [US source](payments.md) gives $81.252 billion too. The broader Chinese reported SI total agrees with the [$113.120 billion Commerce series](accounts.md#two-official-exports). Neither provides an independent confirmation of Chinese SI2. On final unbalanced export estimates, 2025 matched dollars reach $49.990 billion or 26.78 times direct US sales, with 61.55% geographic overlap against 60.02% in 2015. Both failed aggregate calls would pass on that other measure. We retain the original scores.

Broader IP charges (SH) have 43.42% geographic overlap in 2025. On 197 common markets, the US and India score 72.50%, compared with 56.41% for the US and China there. The corresponding Japan comparison is 58.20% versus 54.23%. These exploratory comparisons change which home market is excluded.

## The fifth call

For each destination let D be 2020 SI2 imports from the world and U and C each seller's share of total imports there, with the denominator updated in 2025. Count only movements that coincide.

```text
score = D × max(0, min(U_2020 − U_2025, C_2025 − C_2020))
```

There were 29 positive scores among 198 destinations, totaling $413.765 million at **2020 market size**. This quantity is constructed. Both sellers could increase their actual sales, or price changes alone could move shares.

| Ten reviews selected by | Score captured ($m) | Fraction of all scores |
|---|---:|---:|
| Smaller of the two sellers' 2020 amounts | 129.505 | 31.30% |
| US sales in 2020 | 160.764 | 38.85% |
| Largest realized score, known only afterward | 407.750 | 98.55% |

Five selections coincide. Only Switzerland in the other five US-sales selections has a positive score. None of the other five overlap selections does. Its presence explains the whole $31.259 million gap. Deleting one market and refilling both lists never makes the overlap rule win. Restricting to reports in both years leaves the question open. At 3, 5 and 15 reviews the totals tie. At 20, 40 and 80 the sales rule wins. Reversing the question to US gains alongside Chinese declines gives 86.54% versus 29.37% in favor of overlap.

### What the loss function does

In exploratory rolling five-year comparisons ending 2010–25, the overlap list wins just **one of sixteen** on amount. But the starting US amount is itself the greatest loss each destination can score. With independent market limits and unlimited Chinese supply the biggest US customers maximize total possible exposure. The same guarantee breaks under a joint supply constraint.

Divide each list's loss by its own initial US sales and the result is **eight wins each**. For 2020–25 the fractions are 0.532% for overlap and 0.487% for sales. Giving each destination equal weight instead yields 0.572% versus 0.692%. Analogous dollar comparisons replacing China with India give two wins, ten ties and four losses. Japan gives six wins, six ties and four losses. The windows overlap heavily. These counts carry no independent-trials interpretation.

## What the missing reports permit

Keep the balanced US vector, Chinese total over third destinations, each destination's imports, bilateral US–China flows and every Chinese link with a report fixed at its **balanced** amount. Let estimated Chinese sales move between the other destinations. A destination can take at most total imports minus its fixed US purchases. Other suppliers absorb the residual. Their separate bilateral reports, totals and product constraints are **not** preserved. These are feasible scenarios in that specific aggregate model.

| Year | Minimum to maximum matched dollars ($bn) | Minimum to maximum geographic overlap |
|---|---:|---:|
| 2015 | 1.730–8.824 | 17.35–85.64% |
| 2020 | 3.981–17.382 | 19.66–74.82% |
| 2025 | 1.850–28.176 | 4.61–94.94% |

The two columns optimize different functions. The 2025 dollar maximum is still below ten times direct US sales. That failure survives **every** permitted reallocation, yet changes under the other national series. To reduce geographic overlap to half takes exactly 7.589% of Chinese third-market sales ($2.140 billion). Matching the 2015 published overlap takes 2.372% ($668.910 million). The minimum moved fraction is at least the change in overlap by the triangle inequality. Explicit transfers attain these thresholds.

### Switching the decision

Hold the 2020 lists fixed. The Chinese shares in Switzerland and South Korea have no supplier or matching importer report in 2025. Moving $51.013 million (rounded) from Switzerland to South Korea eliminates the Swiss gain and ties the score. To win, a market unique to the overlap list must gain Chinese share while losing US share. Only two qualify on the US side. South Korea is closest to the required Chinese share. The first whole-dollar transfer that clears it is **$204,900,239**, 0.727% of the $28.199 billion Chinese total. The same transfer erases the Swiss contribution. Both moves fit the receiving capacity.

These are changes to an estimate, with no claim about rerouting, misreporting or which transactions displaced each other. The most informative check is a later vintage with independent importer reports, followed by matched contracts and service quantities. We already know the provisional outcomes, so a revision study needs a fresh lock.

## Exact allocation and checks

For each movable destination, x denotes its assigned Chinese sales, r its residual capacity and t the amount that saturates the match. For dollar overlap, t equals US sales. For geographic overlap multiply US sales by the ratio of total Chinese to total US sales in the same population. Divide the final sum by total Chinese sales in that case.

The maximum fills each market up to min(t,r) before spending any remainder. For the minimum, each term min(t,x) is the cheaper of a fixed charge t and a linear charge x. If a set takes the fixed charge, fill it first. Branch only where a fractional relaxation splits a market. For any price p between zero and one, a free choice contributes at least `p x + min(0,t − p r)`. A fixed choice contributes at least `p x + t − p r`, and a linear one at least `p x`. Sum and substitute the known budget for the sum of x. Different branches can use different prices. This works for continuous sales.

[The solver](overlap_bounds.py) returns a feasible plan and a tree of price bounds. A separate verifier visits both children of each split, recomputes all lower bounds and checks the actual plan. Six searches use 4,372 terminal checks including 850 for 2025 geography. [Tests](test_markets.py) enumerate 1,152 small cases on grids that include every breakpoint and reject altered certificates. The [generic Lean proof](../../proofs/ResearchLab/Economics/MarketOverlap.lean) proves `floor`, `sound` and `verified` for the tree rule. Python verifies the six private trees. No private rows or rankings enter Git.

The same module proves `split`, `accounting`, `normalized`, `triangle`, `stability`, `ceiling`, `chord`, `positive_iff`, `bounded`, `complete` and `exposure`. The [application](../../proofs/Studies/Markets.lean) checks `calls`, `moves`, `amount` and the conditions `cannot_win`, `still_loses` and `blocked`. The reader compares five numeric rows. Country assignments, reporting status and the hypotheses selecting the decisive markets are checked in [the metrics](market_metrics.py) and [the scorer](markets.py).

Use [the common replay](payments.md#checks). For selection alone run `PYTHONPATH=. uv run --locked --offline python research/capital-worlds/market_selection.py .local`. [Data extraction](market_data.py) verifies [six inputs](market-evidence.json) and 17 passages. An optional `--cache .local/services-markets/cache` on `markets.py --root .local` reuses the verified projection. The full command rebuilds from scratch. [Results](markets.json) include 123,016 projected rows by digest, 33,352 equal balanced mirrors and 8,380 import totals rebuilt from importers' partner rows including rest of world. Maximum discrepancy is $17. The selection-only query lacks exporter rows for rest of world, so it cannot perform this last check. Mirror equality is by construction.
