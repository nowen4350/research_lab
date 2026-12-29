# Did Beijing target US goods it could replace?

**We found no reliable evidence that Beijing picked goods combining high US loss risk with easy replacement.** We compared the March manufacturing choices with 1,565 alternative baskets of similar size, sector mix and dependence. The actual choices ranked at the **98.5th percentile** of dollar-weighted US loss risk. Requiring the loss to coincide with enough additional imports from outside the US put them at the **7.9th percentile**. Every alternative retains the same **95.4% of the actual bill**. The ranks describe small differences on the remaining positions and change with the trade vintage or the assumed set of choices.

Neither the shipment rule nor the bargaining rule beat simple controls within sectors. The two early Chinese lists covered **$36.14 billion** of reported 2024 imports from the US at listed national tariff items. The historical manufacturing menu captures **$3.11 billion (8.61%)**. Shipment scores cover 7.41% of the total. The primary matched comparison of 2025 quantities covers only **$244 million (0.68%)**. A tariff choice reveals little about particular buyers, available factories or the value negotiators placed on relief.

This is a **retrospective reconstruction**. We knew the categories, rates, episode and some marginal counts. We committed [rules](retaliation-protocol.md), [comparisons](retaliation-comparisons.md) and [dated scores](retaliation-lock.json) before scoring composition. Each subsequent test discloses what was already known. The [evidence and replay notes](retaliation-evidence.md) give the exact sequence, methods, sensitivities and data requirements.

## What Beijing chose

* The [February 4 notice](https://www.mof.gov.cn/zhengwuxinxi/caizhengxinwen/202502/t20250204_3955222.htm) took effect February 10. It added 15% on coal and liquefied natural gas and 10% on crude oil, agricultural machinery, large-engine cars and pickups. Its 80 items touch 55 HS6 groups.
* The [March 4 notice](https://gss.mof.gov.cn/gzdt/zhengcefabu/202503/t20250304_3959228.htm) took effect March 10. It added 15% on chicken, wheat, corn and cotton and 10% on goods including soybeans, sorghum, pork, beef, aquatic products, fruit, vegetables and dairy. The transit rule covered earlier departures imported through April 12. Its 740 items touch 518 other HS6 groups. March alternatives exclude February selections.
* April brought blanket increases and May a partial suspension, later extended. The [November action](https://gss.mof.gov.cn/gzdt/zhengcefabu/202511/t20251105_3975755.htm) stopped the March increment from November 10. It names order 2. It does not say order 1 ended. The [timeline](retaliation-evidence.md#policy-clock) keeps those decisions out of the selection labels and inside the interpretation of subsequent flows.

A choice is one HS6 with any listed eight-digit line. A dollar counts only on listed lines where the distinction is observable. The following [audit](retaliation-impact.json) uses reported US-origin imports before implementation. It measures nominal exposure, with no claim about collection or exemptions.

| 2024 US dollars in billions | February | March | Both |
|---|---:|---:|---:|
| Observed on listed lines | 13.838 | 22.299 | 36.137 |
| Stable primary production including fishing | 0 | 18.136 | 18.136 |
| Stable mining and extraction | 10.399 | 0 | 10.399 |
| Historical manufacturing menu with dated sales | 0.073 | 3.038 | 3.111 |
| Of which eligible for shipment scores | 0.071 | 2.607 | 2.679 |

Rows overlap or omit other classifications. Vehicle groups that map to both manufacturing and Census export class 930000 account for $3.16 billion. They fail the single-industry test. Of 573 groups, 561 are fully listed. Counting all trade in touched groups gives $39.82 billion. Restricting to whole groups gives $21.16 billion. The [national line check](retaliation_valuation.py) reconciles the 12 partial groups and allocates $14.97 billion of their $18.66 billion to listed items. Only 215 groups have a reported US record and 145 lack even a World record. We have no bound on hidden trade outside reported totals.

After the [HS bridge](retaliation-evidence.md#classification-and-dates), 539 listed groups survive. Of 202 stable single-industry manufactures, 136 had positive US sales in 2023 and 120 are in the [original menu](tariff-protocol.md#menu-and-training). Of these, 36 miss size thresholds and 11 lack complete outside mass. On separate primary-production menus just 8 of 115 selected farm, forestry or fishing products contribute within-chapter comparisons in three chapters, and six mining products in one. Fitting those markets to manufactured inputs would give spurious precision.

## What had already happened

The most recent BACI archive dated before the decisions was released January 30, 2025 and ended in 2023. A loss means US net weight fell at least 30% from a base of at least ten US tonnes and $100,000, with complete initial outside weights. Apparent full coverage means the **net** increase from all other exporters equals or exceeds the US shortfall in that product. This is equivalent to total imported mass holding up or rising during the US loss. Demand growth, grade mix and rerouting can produce the same outcome. A domestic switch can leave no import evidence.

In 2018–23, 108 of the 120 later choices had an observable opportunity, 94 ever lost that much, 87 had a measurable loss and outside change, 53 ever fully covered it and 33 ever sustained that gain another year. The [history](retaliation-choice.json) looks favorable when pooled.

| Product-years on the original menu | US losses / observable | Full / measurable losses | Still covered / followed full events |
|---|---:|---:|---:|
| Subsequently listed | 172 / 449 | 71 / 155 | 39 / 57 |
| Omitted | 2,652 / 7,505 | 645 / 2,034 | 312 / 467 |

That is 45.8% of measurable losses covered on eventual selections versus 31.7% elsewhere. A product can contribute several losses. Giving each product one historical fraction ranked the choices at .637 inside eight chapters among codes with measurable losses. A simple control reached .636. Within previous-list status and dollar bands the historical fraction fell to .389, with only three informative chapters. Neither repeated observations nor the absence of a previous loss identify an ability to substitute.

## Which signals survived

Use the unchanged [shipment equations](trade_signal_fit.py) with Chinese **2019–21** training outcomes remeasured in the dated archive. Estimate a local loss propensity P and a separate propensity Q for full coverage given loss. Q adds information on supplier depth, concentration, dependence on the route, growth and sales to other destinations. These are one-year historical relationships. A count of origins measures recorded participation. Spare production, buyer qualifications and private costs are unobserved.

The exposure control rewards bilateral scale and US reliance on the buyer, penalizes buyer reliance on the US, and adds end use, past lists and industry. The shipment rule adds half the sum of the logits of P and Q. The strategic rule adds the payoff from threatening immediate pressure when Washington can respond. Each competes against the strongest applicable simpler rule, including its own components.

Within each chapter, compare every selected product with every omitted product, half credit for ties, then average chapters equally. A win required +.020 over the best baseline, positive gains after every chapter deletion with the baseline reselected, ten informative chapters and 50 informative choices. The middle counts distinguish selected from comparable. [China and Canada results](retaliation-choice.json) and [proposal results](retaliation-shortlist.json) use identical rules.

| Decision and support | Selected / eligible | Comparable / chapters | Tested | Best comparison | Gain |
|---|---:|---:|---:|---|---:|
| China, game | 120 / 3,322 | 94 / 10 | .624 | .629 control | −.005 |
| China, shipments | 73 / 1,109 | 47 / 6 | .565 | .727 control plus P | −.162 |
| Canada first, game | 640 / 3,945 | 358 / 38 | .690 | .703 static | −.013 |
| Canada first, shipments | 224 / 1,787 | 182 / 29 | .658 | .728 control plus historical share band | −.070 |
| Canada proposed, game | 149 / 1,972 | 116 / 11 | .868 | .878 static | −.009 |
| Canada proposed, shipments | 31 / 823 | 23 / 7 | .794 | .929 static | −.135 |

Gains use more precision than displayed. China's Q alone scored .398. Reversing its sign in the combined rule raised .565 to .650. On 737 common products, substituting Canada's shipment probabilities for China's raised .582 to .689 with Chinese history fixed. The opposite substitution raised Canada's .728 to .744. The China-specific loss term did much better than its wrong-buyer counterpart (.770 versus .520). The combined rule loses this advantage.

**One favorable result is fragile.** March's control plus P scored .812 against .721 for the control and .637 including Q. Only 29 selections in five chapters contributed. February had just one informative shipment chapter. Machinery supplies 2,592 of 2,734 pairs jointly. Pooling pairs gives .324 for control plus P against .350 for the control. Changing the weight assigned to a sector changes even the apparent loss signal.

## Alternative baskets and bargaining

We [enumerated alternatives](retaliation-falsifiers.json) after the primary test. Hold fixed each chapter's selected count among the 55 March positions scored for shipments. Keep partially chosen HS4 families on that support as observed and move other families as units. Of 3,233 alternative March baskets within 5% of the 2023 US bill, 1,565 also match mean dependence on both sides within one percentage point. The constraints use observed quotas and pre-decision exposures. These are analyst-imposed menus.

| Measure | March | Median of 1,565 | Percentile |
|---|---:|---:|---:|
| Average P | .4435 | .4215 | 99.1 |
| Average Q | .3635 | .3667 | 23.1 |
| Dollar-weighted P | .2368 | .2352 | 98.5 |
| Dollar-weighted P × Q | .04838 | .04888 | 7.9 |

P × Q is a proxy for joint incidence. Dollar weights use the prior US bill B. The calculation omits severity, diversion of US exports elsewhere and lost profits. February leaves just two similarly constrained alternatives. Even before matching dependence, its dollar-weighted joint score goes from the 99.4th percentile with an earlier release to the 8.8th with the January release. The [same-year revision check](retaliation-evidence.md#classification-and-dates) also moves the March loss result sharply with the budget held fixed.

**Could the government have improved both scores?** In the [exploratory trade-off test](retaliation-preference.json), 22 alternatives beat both dollar-weighted scores. No blend of the two puts March first. Yet on loss risk alone the best alternative improves by just 0.021 percentage points. All 1,565 alternatives draw from only nine additional HS4 families. Three unavailable families could erase all 22 counterexamples.

Keep every decision outside the changed positions fixed and require the [same number of national items and rates in each chapter](retaliation-scope.json). Of 114 alternatives, nine still beat both. Add the same six-digit US industry counts and just two remain. Neither wins. Insist on moving entire HS4 headings across the full tariff schedule and there are **zero** comparisons. The [menu checks](retaliation-evidence.md#the-feasible-alternatives) show how easily a hidden constraint could change the answer.

Across all 1,565 alternatives, [only 18 of 55 choices ever move](retaliation-mobility.json). They carry just 1.17% of the observed 2024–25 shortfall on that March menu, weighted by 2023 US sales. Only four of the 114 alternatives matching national item counts have usable before-and-after weights on every changed product. Requiring unestimated kg leaves none.

The game has a separate identification problem. Write V for public US vulnerability and N for static payoff after buyer costs. In this scenario Washington learns its concession cost after the choice. At the stipulated scales its response changes the payoff to **N + V − .16 VN**. Only the last term distinguishes a response from simply giving V more weight. It changed 24 of 8,123 Chinese selected-versus-omitted comparisons, all in one chapter, adding .00029 to the rank score. **Even the most favorable possible labels at these chapter counts could improve by only .012 over N + V.** The corresponding ceilings are .018 in the Canadian first order and .012 on its proposal menu. The .020 hurdle was unreachable for this comparison. This limits what the test can say about strategy itself. Separate checks allowing a single concession for the whole basket and scoring probabilities also failed to give a distinctive advantage. [Derivation and adverse models](retaliation-evidence.md#strategic-identification)

## A publicly named alternative set

Canada's [first order rationale](https://gazette.gc.ca/rp-pr/p2/2025/2025-03-12/html/sor-dors66-eng.html) specifically mentions US advocacy, low dependence and finished goods with alternatives. It provides a harder test against the same exporter and period across more sectors. First-order coverage propensities were unusually high among hypothetical baskets of similar cost. A simple share band beat the full shipment rule. This is a different government and a shared shock.

The current [consultation page](https://www.canada.ca/en/department-finance/programs/consultations/2025/notice-intent-impose-countermeasures-response-united-states-tariffs-on-canadian-goods.html) no longer shows its table. Two dated captures of the March 4 notice recover 4,416 proposed items. The notice allowed early action. **All 539 standard March 13 items were among them.** After the [shortlist protocol](retaliation-shortlist.md) and [digest](retaliation-shortlist-lock.json), we compared enactments against still-unused proposals, excluding earlier HS6 choices and the iron, steel and aluminum chapters. The last two table rows show the result. The static advantage over the game survived removing every chapter in turn. Only three shipment selections were comparable within HS4. An announced possibility carries more evidence of eligibility than a hypothetical omission. Neither reveals the rejected bids or the internal shortlist.

## What moved afterwards

The [paired flow check](retaliation-flow-protocol.md) froze assignments before fetching reported quantities. Among 53 assigned Chinese pairs, 19 meet both size and measurement rules. Eight listed products suffered large US losses versus six controls. Four versus two also showed full net gains from outside. Among the 17 pairs measurable in both intervals, the US loss gap was **three products both before and after**. Only two pairs survive excluding estimated weights. Missing data allow either sign. The [timing and mirror checks](retaliation-evidence.md#flow-evidence) cannot isolate either Chinese round.

On separate pairs with shipment scores, P beat a constant historical rate on both markets. Q lost to a simpler sector model on 15 observed Chinese losses. It won on 45 Canadian losses but that result reversed under some chapter omissions. Canada had a larger listed-versus-unlisted US loss gap during its first order than before. It persisted after repeal.

Dollar coverage is the more serious problem. Complete pairs span **7.85% of the listed manufacturing bill and 2.54% of its observed weighted shortfall**. Across the 93 listed manufacturing codes with positive measured 2024 exposure, 63 pass the quantity screen, 30 incur large losses and 11 appear fully offset. Those 11 account for only 2.34% of the bill. Clipping gains at the within-product gap, outside growth covers 35.7% of observed weighted losses. Removing fresh and frozen beef lowers it to 15.9%. [USDA documented](https://apps.fas.usda.gov/newgainapi/api/Report/DownloadReportByFileName?fileName=Livestock+and+Products+Annual_Beijing_China+-+People%27s+Republic+of_CH2025-0165#page=19) over 400 expired US beef registrations. The [access audit](retaliation-access.json) cannot separate these restrictions from price, demand and tariff changes.

[Four beef groups](retaliation-partners.json) account for 74% of the observed weighted shortfall. In China's records, US supply fell 82,354 tonnes. Other origins gaining sales added 231,435 tonnes, but other origins losing sales shed 221,061 tonnes. Within products, counting only gains makes 99.9% of the loss look covered. Netting the outside declines cuts that to **38.5%**. Pooled across these four groups, China's total imports fell 71,980 tonnes. None of the four showed full coverage.

Large discrepancies remain even between the two sides of the same routes. A [Brazilian timing check](retaliation-alignment.json) failed its strict annual reconciliation. Allowing for that discrepancy improved monthly alignment, yet 81% of the annual gap remained. The [origin audit](retaliation-evidence.md#the-beef-discrepancy) separates reported quantities, estimated weights and export dollars.

A stronger falsifier would be a dated Chinese candidate list with rejected alternatives, a binding budget and contemporaneous objections from importers. Freeze supplier approvals, grades and delivery deadlines before selection. Compare accepted and rejected candidates within the same eligibility and budget constraints, then check timely replacement against orders including cancellations. Until then, keep **targeting, US loss and conditional outside gains separate**. Nothing here licenses inferring a successful replacement or a private bargaining state from adoption.

[Fast check and full replay](retaliation-evidence.md#replay) · [All input sources and evidence limits](retaliation-evidence.md#sources-and-search)
