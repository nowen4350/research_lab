# Do buyers who order early protect production or compete away the gain?

**A buyer can have a reason to join an inventory run even when the industry gains almost nothing once everyone joins.** In a simulation using the 2024 production accounts, US vehicle producers gain 4.31 full-rate days if they alone order early after a short delivery. They lose about 7.8 days if everyone else reacts and they stick to schedule. When all eligible buyers react, vehicle production gains only 0.02 days. This result assumes suppliers keep a limit on replacement sales.

If suppliers can divert more from other customers, the joint response recovers 3.70 vehicle days and costs 2.19 days of US electronics investment deliveries. Measuring requests alone would miss the difference.

This is an exploratory agent-based experiment. The actors are groups of buyers and suppliers in an industry and a trading area. Neither their decision rules nor their commercial limits were estimated from US purchase orders. [Program](order_agents.py) · [All comparisons](order-agents.json) · [Evidence](order-readings.json)

## The decision facing a buyer

Assume mainland China's goods exports stop worldwide. Orders for services remain outside this model. After 30 days, buyers can seek replacements for 80% of their former Chinese requirement from suppliers they already use elsewhere. A buyer that received less than 95% of its latest replacement request for an input asks for one extra installment next time. It knows only its own deliveries and schedule. Suppliers see simultaneous orders, ration proportionally and cannot ship the same lot twice.

Hold each supplier to its original volume of eligible replacement requests per period and at most 10% of available final sales. Keep this rule, the physical inputs and the other customers identical across four runs.

| US vehicle buyers | Other eligible buyers | US vehicle output in the first 180 days | Change from fixed schedules |
| --- | --- | ---: | ---: |
| Scheduled | Scheduled | 172.070 | 0 |
| React | Scheduled | 176.382 | +4.312 |
| Scheduled | React | 164.305 | −7.765 |
| React | React | 172.088 | +0.018 |

The unit is a day at the earlier average production rate. Figures are rounded before subtraction. In this restricted comparison, reacting helps the vehicle buyer under either response from others. When they already react, joining recovers 7.78 days relative to standing aside. This is a production comparison. We have no prices, financing costs, inventory penalties or payoffs for all other buyers to establish an equilibrium.

Across the network, requested replacement volume rises **78.49%** when everyone reacts. Delivered replacements rise **0.02%**. These are changes in sums weighted at the earlier basic prices. Neither number measures pieces, purchase order counts or total output. When suppliers fill documented current orders before advances, output returns to the fixed schedule. This follows from the cap. With no earlier advance outstanding, the entire available quantity goes to current claims, leaving no advance to carry into the next period. Enforcing that rule would require verifiable due dates.

## Who pays if suppliers can sell more?

Remove only the ceiling based on original replacement requests. Keep each supplier's 10% limit on diversion from final sales. These suppliers can serve more orders from the same physical output by selling less to other customers. Track gross fixed capital formation separately from household consumption for computers, electronics and optics (C26).

| Earlier production network | Vehicle days gained, original ceiling | Vehicle days gained, flexible | US household electronics days, flexible change | US electronics investment days, flexible change |
| --- | ---: | ---: | ---: | ---: |
| 2022 | +0.009 | +1.807 | +0.080 | −0.811 |
| 2023 | +0.029 | +2.800 | +0.246 | −1.183 |
| 2024 | +0.018 | +3.697 | +0.014 | −2.186 |

All buyers respond, relative to fixed requests in the first 180 days. Days in each column use that order class's own rate and cannot be added. Household and investment customers lose the same fraction of available final sales from any given supplier, but their supplier mixes differ. Higher upstream production can also offset some losses. There is no direct conversion from an electronics order to future productive capacity.

In 2024, flexible suppliers see 68.22% more requested and deliver 9.39% more replacements. Vehicle gains persist in days 181–360 (+5.946 days) and electronics investment deliveries remain lower (−0.949). Vehicle output with the response drops from 175.767 days in the first window to 172.178 in the second. The advantage grows because the fixed schedule deteriorates faster. We carry stocks, orders and production forward without resetting them. This does not demonstrate indefinite replenishment.

### Attempts to break the result

* **Use a simpler policy.** Every buyer asks early whenever possible, even without a short delivery. With flexible suppliers the gain reaches 3.935 vehicle days, more than the response rule's 3.697. The electronics investment loss grows to 2.474 days. With the original ceiling this policy doubles requested volume in the first window and leaves vehicle output unchanged. A short-fill signal has no demonstrated advantage for maximizing vehicle production here.
* **Change what a shortage means.** Measure a short fill against current needs only, excluding any advance request from the denominator. The flexible gain shrinks to 0.574 days. A buyer can perpetuate a run by treating a missed *advance* as evidence of a shortage. With the original ceiling and an 80% trigger on total requests, universal reaction instead loses 0.775 days.
* **Limit access to other customers' supply.** With only 2% of available final sales divertible, universal reaction gains less than 0.001 vehicle days in the flexible case. With 25%, the first-window gain is 1.004 days and US household electronics lose 1.644 days. The fixed baseline changes with the limit.
* **End all orders on day 180.** Buyers cannot seek a day-195 order. The flexible gain falls to 2.602 days and the gain under the original ceiling stays about 0.018 days. We also tested qualification on day 60 for 50% of lost purchases, half the initial stock, excluding inputs under 0.1% of output and adding inputs rated important. These are sensitivities selected during exploration. No frequencies are probabilities.

### Can protecting final buyers reduce later deliveries?

Suppose every supplier keeps all its final sales for the original customers. Compare that restriction to allowing suppliers to divert up to 10% for replacement orders. Ordinary intermediate orders continue in both cases. Hold buyer behavior fixed across the two caps. We chose this comparison after inspecting a range of diversion limits from 0% through 15%.

| Change when all extra diversion is prohibited | Investment days 1–180 | Investment days 181–360 | Household days 1–180 | Household days 181–360 |
| --- | ---: | ---: | ---: | ---: |
| 2022, reactive buyers | +1.906 | −9.555 | −1.188 | −15.985 |
| 2023, reactive buyers | +1.304 | −11.954 | −2.891 | −19.079 |
| 2024, reactive buyers | +2.841 | −9.058 | −1.335 | −17.795 |
| 2024, fixed orders | +0.655 | −10.007 | −1.321 | −16.374 |

These are **US electronics deliveries** in days of each class's normal flow. The restriction applies to all modeled goods in every supplying area. In the first window some investment deliveries are protected. In the second, output at the suppliers serving these buyers falls far enough to outweigh the protection. The only production feedback modeled here is through intermediate inputs and their inventories. Missed investment itself does not depreciate plant capacity in the model.

The sign reversal also occurs on fixed schedules in all three networks. **The network with fixed orders already reproduces the reversal.** The agents add the comparison between privately gaining a place in line and expanding deliveries after others respond. No scenario establishes the best actual diversion limit.

This supplementary calculation uses the released code and input. The 132 saved paths below exclude the additional runs. Reproduce the signs and magnitudes from the repository root.

```bash
OPENBLAS_NUM_THREADS=1 PYTHONPATH=research/trade-stop:. \
  uv run --locked --offline --with numpy==2.5.5 python - <<'PY'
from pathlib import Path
from order_agents import Case, ELECTRONICS, Production, inputs, read, run

root = Path(".local")
raw = inputs(root)
years = [2022, 2023, 2024]
seen = []
for year, net in read(root / "trade-stop/v1/io.tsv.gz", years):
    seen.append(year)
    def path(cap, who):
        rule = Case(qualification=30, replace=0.8, divert=cap)
        return run(Production(net, *raw, rule), net, who)
    zero = path(0, "all")
    for group in ("fixed", "all"):
        ten = path(.1, group)
        for use in ("investment", "household"):
            delta = getattr(zero, use)[:, ELECTRONICS] - getattr(ten, use)[:, ELECTRONICS]
            days = (15 * delta.reshape(2, 12).sum(axis=1)).round(3)
            print(year, group, use, *days)
            assert days[1] < 0 and (days[0] > 0) == (use == "investment")
assert sorted(seen) == years
PY
```

## What is an agent here?

The [earlier 180-day study](stop180.md#model-and-proof-checks) already propagates production losses and stocks through a network. It keeps replacement requests fixed. The [civilian requirements study](civil-reserve.md#what-gets-protected) asks what a coordinating planner could allocate across goods and services. This experiment asks how buyers change requests after their own experience. It uses a narrower goods model, different stocks and a different objective. Do not subtract its outcomes from the planner's upper bound.

The [2024 FIGARO accounts](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/naio_10_fcp_ii4?format=TSV&compressed=true) yield **1,050 industry-area buyers with 5,056 eligible input relationships** in 50 areas and 22 goods sectors. One US vehicle actor covers the whole C29 group. Each supplier represents one industry in one area. The model uses [Census manufacturing materials](https://www2.census.gov/programs-surveys/aies/data/2024/AIES31BASIC01.zip) from 2024 in all years and [published UK stock proxies and input ratings](https://zenodo.org/records/5881855) elsewhere. We use 111 critical industry pairs. This holds the inventory assumptions constant across trade years. The three runs are correlated stress tests.

Every 15 days the [existing production routine](stop180_network.py) and [order rules](order_agents.py) do the following.

1. Release standing shipments at the previous production rate, initially full. Pre-stop cargo arrives for 15 days. Chinese production and local demand remain fixed. New Chinese goods exports to every foreign customer are zero. Losing services, new suppliers, prices, order cancellations for baseline goods and plant closures are outside the experiment.
2. Each buyer splits eligible requests among its surviving suppliers in proportion to earlier purchases. A normal installment is one step's eligible replacement order. Subtract any advance received last period, then add zero or one installment using the previous fill for that input across suppliers. No borrowing beyond the last date. Unfilled claims expire. Unused goods stay in stock.
3. Each supplier adds the requests it receives. It fills the same share for each customer, or fills current claims proportionally before advances in the priority test. It deducts shipments from available final sales in proportion to the earlier customer mix. We check both the shipment budget and equality between deliveries and withdrawals.
4. Each buyer stores deliveries and consumes at most a normal batch, keeping variants for formerly Chinese purchases separate. The most restrictive critical input limits production. Next period's advanced credit in installment units is the positive part of old credit plus receipts minus one. The credit records what has been ordered ahead. It is distinct from physical stock. Orders react to supplier fill, even when another input has blocked production.

This deterministic experiment requires no language model acting as a firm. Twelve settings each compare one fixed schedule and five policies under each of two supplier rules, for 132 paths. All but the terminal test run for 24 periods. The controls share the same code for stocks and production. The previous fixed-request implementation separately reproduces the first window in every setting.

## Can we test the behavior?

* [Bray and colleagues, abstract and section 1](https://www.kellogg.northwestern.edu/faculty/bray/doc/marcello/ration.pdf#page=2) studied 3,251 products over 1,370 days at 73 stores served by a Chinese distribution center. They found stores accumulated inventory under scarcity. The [store directors could see distribution center stock and orders were filled in arrival order](https://www.kellogg.northwestern.edu/faculty/bray/doc/marcello/ration.pdf#page=4). Our buyers see their own fills and compete simultaneously. The reported 6–19% increase concerns measures of shipment variability relative to sales. We borrow the behavioral question only. That estimate cannot calibrate a US manufacturer's order threshold.
* [Inoue and colleagues, Fig. 7](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0288062) compared simulated and observed production after Japan's 2011 earthquake. In the establishment model, fitting three parameters gave mean squared error 3.55 versus 3.24 for eight. Real facility locations and outages deserve attention before adding behavioral parameters. This was historical fitting.
* [Pichler and colleagues](https://pmc.ncbi.nlm.nih.gov/articles/PMC9472492/) reported a size-weighted correlation of 0.75 for sector output reductions in a UK pandemic exercise. Vehicle manufacturing was among the difficult cases. [The Hungarian firm-network study](https://pmc.ncbi.nlm.nih.gov/articles/PMC10965025/) found that aggregating 243,399 firms understated simulated losses by up to 37% in its pandemic scenario. Those figures give no correction factor for US vehicle output.

**Next test.** Obtain a distributor's dated requests, promised dates, actual shipments, refusals, buyer stocks, final sales by use and independent records of supplier outages. Separate resubmissions of one purchase from new requirements. Before looking at later disruptions, freeze the eligible buyers and information available at each decision. Compare fixed schedules, automatic advances and reactive orders on next-period order and shipment errors separately. Use whole disruptions for holdout and report results by supplier. Test whether otherwise similar customers increase orders after short fills and whether final deliveries actually fall. Drop the behavioral rule from forecasting if it fails to beat both simpler rules on held-out shipments. This would test prediction. A causal effect would still require credible independent variation in rationing or information.

## Replay

Run `just verify-order-agents` from Git. [Six tests](test_order_agents.py) include 648 comparisons with exact two-buyer arithmetic. For the original inputs use `just replay order-agents-v1 order-agents-data` or `just verify-order-agents-data .local`. The [release](../../releases/order-agents-v1.json) contains hashes for three earlier data files and four full readings, with 13 passage checks. NumPy 2.5.5 is pinned. The [saved results](order-agents.json) store thousandths of a full-rate day, changes in basis points from the fixed schedule, and the count of buyer-input-period decisions to request early. One unit of an earlier purchase at basic prices proxies for one unit of usable supply. Grades, real qualification and physical volumes remain unobserved.

On 29 December 2026 we searched both local collections using `lab-papers --json search QUERY --scope abstract --limit 6`, newest first, no date or availability limit. PubMed snapshot `full-pubmed26n1767-e21942ab6af869c6`, arXiv `reading-04566c8439fd6f69`. The six searches were `"agent-based" "supply chain" "earthquake"` (PMID 37418421), `"production networks" "rationing"` (arXiv 2101.07818), `"supply chain" "order inflation"` (arXiv 2412.19506), `"agent-based" "supply chains" "empirical"` (PMID 42437025), `"supply chains" "Inoue" "Japan"` (zero hits), `"supply chain" "bullwhip" "shortage"` (PMID 36407940). The indexes miss much of operations research. Web searches supplied the retail study and cross-checks on aggregation and prediction.
