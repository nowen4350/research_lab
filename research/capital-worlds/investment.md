# Is more of American or Chinese investment exposed?

27 December 2026 · [Repricing](repricing.md) · [Script](software_shares.py) · [Exact test inputs](repricing-evidence.json) · [Results](investment.json)

**The US spends a larger fraction of recorded fixed investment on software under a weak but explicit overlap assumption.** In the first nine months of 2026, US software accounts for **13.51%**. China's software and databases can account for **5.59–9.90%** if the first seven months are carried through in full. Retain only half the established Chinese nonsoftware IP amount and the ceiling rises to **12.78%**. Different statistical boundaries limit the comparison. No exchange rate enters.

Inside *intellectual property investment* the impression can reverse. The first seven months imply a Chinese share near **49.3%**, above each adjacent US quarterly share of 42.3–42.8%. Extending China to the same nine months admits either ranking within IP. Using just the IP share as a proxy for overall investment would drop much of China's investment base.

## Recover a hidden component

The [September 1 People’s Daily interview with an NBS representative](https://xinwen.bjd.com.cn/content/s6a964eb4e4b0e45f3fd6c4b5.html) reports January–July growth of 10.7% for computer software and databases, contributing 5.2 **percentage points** to IP investment growth. It describes the start of IP investment monitoring in 2021. [NBS investment commentary for July](https://www.stats.gov.cn/sj/zxfbhjd/202608/t20260817_1965048.html) gives IP growth of 9.1%, a 14.8% share of total investment, a share gain of 2.1 points and a contribution to total growth of 1.2 points. The [main release and notes 2 and 7](https://www.stats.gov.cn/sj/zxfbhjd/202608/t20260817_1965054.html) give RMB 26.0328 trillion of fixed investment excluding rural households, down 6.7% on a comparable basis. Our translation interprets 拉动 as an additive contribution on the same comparable basis. We use the reported amounts in current national units and assume no unreported category-specific deflation in this bridge.

Write S for software and databases, I for IP and F for fixed investment. Subscripts 0 and 1 refer to the same months in successive years, including revisions. Let g be component growth, k the component's contribution to IP growth, j and t the IP and total growth **factors**, u the new IP share. The two pieces of information give

```text
S₁ − S₀ = g S₀ = k I₀
S₀ / I₀ = k / g                         = 48.60%
S₁ / I₁ = (k/g + k) / j                 = 49.31%
S₁ / F₁ = u (k/g + k) / j               =  7.30%
S₁      = F₁ u (k/g + k) / j            ≈ RMB 1.900 trillion
```

A contribution determines the *old* weight first. Using k/g for the current one loses the change in composition. A different shortcut also fails. The [original 2025 seven-month release](https://www.stats.gov.cn/xxgk/sjfb/zxfb2020/202508/t20250815_1960788.html) gives RMB 28.8229 trillion, which would imply a 9.68% fall. The revised base implied by 6.7% is about RMB 27.9023 trillion. Mixing vintages materially changes the comparison.

## Use all the rounding information

Condition on printed currency levels and allow each rate to vary by 0.05 percentage point either way, including endpoints. This is a rounding sensitivity, with no probability attached. At center the implied increase in the IP share is 2.1434 points and the contribution to overall growth is 1.1518 points. Both round correctly.

| January–July component | Center | Closed range |
|---|---:|---:|
| Software and databases as % of IP, prior comparable year | 48.60 | 47.91–49.30 |
| Same, current year | 49.31 | 48.61–50.02 |
| Same, as % of all F in current year | 7.30 | 7.17–7.43 |
| Same, RMB trillion | 1.900 | 1.867–1.934 |
| Other IP, RMB trillion | 1.953 | 1.920–1.987 |

One tempting corner fails. Minimizing u and j together would leave the contribution below 1.15 points. The relevant remainder N = I₁ − S₁ must respect both releases. Put x = k/g + k and a = u t (j−1)/j. Then

```text
N / F₁ = (1−x) u + x a/t
```

Since 0 ≤ x ≤ 1 and a/t ≤ u, the lower envelope uses the smallest u and a, largest t and x. The implied j = u/(u−a/t) is in its reported interval and the share change u(1−t/j) also fits. This gives RMB 1.920299 trillion of other IP. For every other endpoint in [the output](investment.json) a monotone corner already fits both extra reports. The [tests](test_software_shares.py) include 3,150 exact constructions and a separate 3,125-point input grid before filtering. These ranges depend on the definition of the contribution. They cannot absorb unknown revisions.

## Months we did not observe separately

Suppose a fraction r of each July component floor remains in the longer period. For an upper bound only the nonsoftware floor matters. At the largest allowed IP share U and later total F, even if all additional IP is software,

```text
software share ≤ U − r Nmin / F
US reference share z exceeds this ceiling iff r > (U−z) F / Nmin
```

These are outer bounds using the listed totals and the earlier composition alone. They allow a different monthly mix, recording delays and revisions through r. They are intentionally generous and need no inference about industrial strategy.

| China frame | IP share printed | Full carry, % of fixed investment | Half carry ceiling | Fraction of prior nonsoftware floor needed to put ceiling below US |
|---|---:|---:|---:|---:|
| 2025 all society | 14.1% | 3.43–10.52% | 12.33% | >23.57% |
| 2026 Jan–Sep | 15.6% | 5.59–9.90% | 12.78% | >37.32% |
| 2026 Jan–Nov | 16.9% | 4.72–12.09% | 14.52% | >70.88% |

The 2025 case uses the *prior comparable* seven-month floors against the interview's all-society share and [annual communiqué](https://www.stats.gov.cn/sj/zxfbhjd/202602/t20260228_1962662.html) total of RMB 49.1109tn. Its different rural coverage and vintage make carry an assumption. The 2026 longer periods both exclude rural households. Inputs are [RMB 33.4115tn through September](https://www.stats.gov.cn/sj/zxfb/202610/t20261019_1965616.html), [the IP update](https://www.stats.gov.cn/xxgk/jd/sjjd2020/202610/t20261019_1965634.html), [RMB 39.5107tn through November](https://www.stats.gov.cn/sj/zxfb/202612/t20261215_1966082.html) and [December’s IP update](https://www.stats.gov.cn/sj/sjjd/202612/t20261215_1966089.html). The November reference stays at the US nine-month rate. The [August press conference](https://www.stats.gov.cn/zwfwck/sjfb/202609/t20260915_1965332.html) gives software and database growth of 10.9% and R&D growth of 7.8%, with a combined weight over 95%. Treating the remaining categories as zero or assigning them the same growth could narrow the interval spuriously. We did neither. The intervals above use no August growth restrictions.

At full carry, China could spend between 35.70% and 63.28% of January–September IP on software and databases. Either side of 42.50% is possible, despite a clear ordering for **total** investment in the same accounts. At zero carry even the comparison of total investment becomes ambiguous.

## US numerator and denominator

Use the December 23 US quarterly snapshot. Add the three seasonally adjusted annual rates for [private software](https://fred.stlouisfed.org/series/B985RC1Q027SBEA) and [public software](https://fred.stlouisfed.org/series/Y056RC1Q027SBEA), then divide by the matching sums for [private](https://fred.stlouisfed.org/series/FPI) and [public](https://fred.stlouisfed.org/series/A782RC1Q027SBEA) fixed investment, including housing. The common factor of four cancels. The US numerator is $718.128bn of software on $5,317.374bn of fixed investment when divided by four. [Private IP](https://fred.stlouisfed.org/series/Y001RC1Q027SBEA) and [public IP](https://fred.stlouisfed.org/series/Y055RC1Q027SBEA) determine the second denominator. Cross-check Q2 and Q3 against tables [5.6.5](https://fred.stlouisfed.org/release/tables?eid=1231314&rid=53), [5.3.5](https://fred.stlouisfed.org/release/tables?eid=8128&rid=53) and [3.9.5](https://fred.stlouisfed.org/release/tables?eid=16400&rid=53). The Chinese cumulative investment statistics are on a different seasonal basis.

| US figures | Software | IP | Fixed | Software / IP | Software / fixed |
|---|---:|---:|---:|---:|---:|
| 2025, $bn | 883.970 | 2,086.764 | 6,649.359 | 42.36% | 13.29% |
| 2026 first 9 months, $bn at quarterly rates divided by four | 718.128 | 1,689.575 | 5,317.374 | 42.50% | 13.51% |

The 2025 bridge uses [$751.336bn private software](https://fred.stlouisfed.org/release/tables?eid=1231282&rid=53), [$84.248bn federal](https://fred.stlouisfed.org/series/Y060RC1A027NBEA), [$48.386bn state and local](https://fred.stlouisfed.org/series/Y072RC1A027NBEA), [private fixed investment](https://fred.stlouisfed.org/series/FPIA) and [government table 5.9.5](https://fred.stlouisfed.org/release/tables?eid=1231728&rid=53). The three government table components together add $1m more than the two series. The software amount equals 2.86% of [2025 current-dollar GDP](https://fred.stlouisfed.org/series/GDPA) as a scale comparison only. Imports and reallocations alone prevent interpreting this as the GDP effect. The live annual table was also indexed with $754.773bn in an earlier view. Use [the archived vintage](repricing-evidence.json) and [the BEA check](repricing.md#who-holds-the-stock).

## How the comparison can fail

The Chinese project survey covers investment projects planned at RMB 5m or more and real estate development. IP includes software **and databases**. A [technical explainer on The Paper](https://www.thepaper.cn/newsDetail_forward_33777529) describes a supply-side estimate using seller revenue and a buyer-side pilot. We have no verified bridge from this method to US own-account production. Do not apply the project threshold to each software purchase. Do not equate FAI with harmonized gross fixed capital formation. Buyer-level investment, GDP expenditure and employment can each differ.

For scale, holding fixed investment constant, removing about **26.68%** of the US software numerator would erase the gap to the September full-carry ceiling. That calculation reclassifies dollars elsewhere within fixed investment. A change removing the spending altogether changes the denominator too. Conversely, omitted Chinese own production could raise the numerator. The best next observation is a reconciled buyer-side annual breakdown including own production, databases, real-estate costs and revisions on both bases. No assumption about which economy is more productive follows from these comparisons.

## What is proved

The reusable [InvestmentShare](../../proofs/ResearchLab/Economics/InvestmentShare.lean) results `recover`, `increasing`, `floor`, `envelope`, `threshold` and `reversal` cover the weight identity, monotonicity, rounding floor, longer-window bound and two orderings. [Studies.Repricing](../../proofs/Studies/Repricing.lean) proves the July center relation `mix`, the conservative 19,202 floor `other` in RMB 100m and the `nine` and `eleven` comparisons with their stated overlap assumptions. [Reader and replay](repricing.md#checks) bind printed totals and rate rows. Statistical definitions, currency levels, category comparability and rounding conventions remain premises.
