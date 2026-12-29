# Can the US keep civilian services running during a worldwide Chinese export stop?

**An emergency order can fit even as the rest of the economy runs short.** In one 2024 production model, all Chinese exports stop and countries reserve some output for their own use. A US planner can still meet 98.98% of remaining US orders by value after protecting selected services, equipment investment and a new order. The best guarantee across every remaining class is only 69.76%. These are separate optima. Neither identifies a physical US operating minimum.

The sharper question is which *combination* of supplies must survive. Even a plant with ore and equipment can lose production when a supplier cannot process the material. First we check this in magnets. Then we show how to reject an infeasible bundle of orders using only the US accounts, even if every partner cooperates. [Results](civil-reserve.json) · [Proof](#a-domestic-bound-on-every-international-plan) · [Checks](#replay)

## The material has to reach an approved user

The [National Defense Stockpile mandate as described by GAO](https://www.gao.gov/assets/gao-24-106959.pdf#page=2) already includes essential civilian needs. The [Commerce investigation, executive summary and Table 2](https://media.bis.gov/media/documents/section-232-ndfeb-magnets-report-appendices-combined.pdf#page=32) also warns that defense contracts alone cannot sustain a domestic NdFeB industry. Its historical 2020 estimate for industrial motors was 4,900 tonnes including embedded magnets. That is a reason to examine the installed civilian base. It gives no emergency replacement rate.

**A real break in the chain.** USA Rare Earth [announced its first Stillwater sales](https://investors.usare.com/news-releases/news-release-details/usa-rare-earth-reports-third-quarter-2026-financial-results) of sintered blocks in September 2026 at a facility rated 600 tonnes a year. Its [September 10-Q, risk factors on feedstock](https://www.sec.gov/Archives/edgar/data/1970622/000197062226000072/usar-20260930.htm) also reported that delays in strip-cast feedstock from Less Common Metals had affected production at Stillwater. It disclosed dependence on third parties for fluorination, limited capacity outside China constraining the supplier, and a lack of its own commercial separation capacity. The report does not quantify the loss attributable to each cause. The [14 December capital plan](https://investors.usare.com/news-releases/news-release-details/usa-rare-earth-announces-fully-funded-2027-capital-plan-leverage) still listed finished prototypes as a year-end target and another 600 tonnes of annual capacity as a Q2 2027 target.

Three distinctions matter when reserving output.

* **Processing.** Trace the specific grade through mine or recycled material, separation, required reagents and conversion services, metal, alloy, magnet block, machining, approved assembly, transport and maintenance. Check power, labor and spares at each step, including the outside processors. The exact steps depend on the recipe.
* **Title and date.** In an [October EM&T exhibit](https://www.sec.gov/Archives/edgar/data/1866226/000121390026113580/ea031009601ex99-1.htm), only 42 of roughly 754 tonnes of neodymium metal were reported delivered at Pohang. The rest were pending or committed. Neither that metal nor the forecast represents US deliveries of finished magnets.
* **Qualification.** [MP reported completing GM qualification](https://www.mpmaterials.com/news/mp-materials-reports-third-quarter-2026-results). An approved source for one buyer cannot automatically fill a different buyer's order. The [shared campaign](../capital-worlds/magnets.md#the-stopping-rule) shows why competing buyers' commitments matter.

### A physical 180-day requirement

Repeat the average daily weight of the [January–October 2026 US entries for consumption](../reallocation/magnet-balance.md#the-us-ledger) for 180 days. The ten months have 304 days. Of 5,642.770 tonnes of sintered NdFeB magnets, 943.641 were recorded from origins outside China. Freeze incumbent domestic supply and all other requirements. Model only the additional amount needed to preserve a chosen share of this **import stream**. No imports from China arrive. Existing stock is initially zero. No US allocation of foreign production is guaranteed.

| Share of this import flow to preserve | Other origins surviving | New usable tonnes needed | Equivalents at 600 t/year |
| --- | ---: | ---: | ---: |
| 50% | All | 1,111.8 | 3.76 |
| 50% | None credited | 1,670.6 | 5.65 |
| 90% | All | 2,448.3 | 8.27 |
| 100% | All | 2,782.4 | 9.40 |

The [daily balance](civil_magnets.py) takes the positive difference between the target and surviving receipts. Every new line is additional, instantly qualified and at full yield whenever it runs. The 600 t/year rate is a scale comparison. Credit no new actual plant on this evidence. New orders could also be met by recycling, repair, stocks or substitutes, while a loss of domestic input supply or an interruption in embedded imports could raise the requirement. Repeating the earlier ten-month periods gives 1,245.4 tonnes in 2024 and 1,113.2 in 2025 on the first line.

**A calendar reversal.** Four such lines can make 1,184 tonnes in 180 days. Start them 30 days late and the first month requires 185.304 tonnes of opening stock, rounded up to a kilogram. The end-of-window deficit is only about 126 tonnes. Even a fifth late line cannot reduce the initial requirement. For constant daily shortage d, daily new rate r, horizon H and delay L at most H, minimum opening stock is the larger of Ld and Hd − (H − L)r. The cumulative deficit is linear on either side of the start date.

## What gets protected

The [world program](civil_reserve.py) extends the [previous bilateral model](economy.md#what-the-accounts-measure) using the same [Eurostat FIGARO](https://ec.europa.eu/eurostat/en/web/esa-supply-use-input-tables/database) 50 areas and 64 industries. We chose illustrative minima to expose trade-offs. None is a proposed standard of living or a military bill of materials.

1. **Remove all recorded Chinese exports worldwide**, including services and intermediate inputs. A supplier outside China cannot buy new inputs from China. No one must continue exports to China. Hong Kong and other territories follow the table's geography. Existing Chinese-origin assets outside China keep working. This assumption makes the calculation optimistic about maintenance.
2. **Require 90% in each of twelve US consumption groups.** Household, nonprofit and government consumption in agriculture, food including drink and tobacco, refined fuels, pharmaceuticals, utilities, water, waste, land transport, warehousing, telecom, health, and residential and social care. The groups are coarse. A hospital's purchases from other industries also enter its production bill.
3. **Keep 90% of five US equipment investment classes.** Computers and electronics, electrical equipment, machinery, motor vehicles and other transport. This stands in for replacement and investment. Gross fixed capital formation includes growth and existing government purchases. Its actual maintenance fraction is unknown.
4. **Reserve 50% of both baskets in each remaining trading area.** They can withhold output or ship it once. The joint solution coordinates all shipments. It is an upper limit even if firms would refuse the terms. There is no guarantee of equal treatment across buyers inside a class.
5. **Add the same fraction of each of the five US investment orders as a new priority program.** A 50% call raises the equipment requirement to 140% after the 90% reservation. This is an additional illustrative program. These accounts cannot isolate military orders. All other US final orders start without protection. We add them back in the next test.

Annual coefficients and ceilings scale proportionally to 180 days. The ratios therefore stay the same. This is a flow calculation with no lead time, new stocks, seasonal pattern, surge capacity or price change. The [separate physical calculation](#a-physical-180-day-requirement) tests timing. A fraction of basic-price orders in one year is neither a GDP forecast nor a physical service count.

## What a priority order crowds out

| US commitments during the global stop | Maximum additional equipment program, as % of the earlier investment basket |
| --- | ---: |
| No ordinary US final orders protected | 190.28% |
| Protect 90% of the twelve consumption groups alone | 185.94% |
| Also preserve 50% of the equipment basket | 135.94% |
| Preserve 90% of both baskets | 95.94% |
| Preserve 100% of both baskets | 85.32% |
| Preserve 90% of both and at least half of every remaining US class | 67.72% |

Reserving ordinary equipment orders accounts for the 90-point decline by construction. The separate 28.22-point decline as other orders return reflects shared production constraints. A quota that protects only current consumption can look cheap by postponing replacement.

**An uncomfortable check.** With the 90% reservations, open trade supports 105.13%, removing only Chinese deliveries to the US supports 95.9376%, and the worldwide stop supports 95.9372%. The last two nearly coincide. The model allows free substitution within each industry, drops unprotected orders and lets partners give up substantial consumption. It cannot represent an indispensable foreign process inside an industry. Raising the foreign floor to 80% makes the partner requirements alone infeasible even with no US final claim. This result challenges our floor assumptions. It does not predict a collapse.

## Can the rest of the economy keep going?

Lock the 50% extra program and the two 90% US reservations. For all remaining US final demand, maximize either the weighted sum or the common fraction deliverable in every industry with a positive remaining order. Two different allocations may attain these maxima.

| Availability of pre-stop non-Chinese imports to the US | Largest weighted total served | Largest common floor |
| --- | ---: | ---: |
| Each route can supply up to its full prior flow | 98.98% | 69.76% |
| Each capped at 50% | 68.81% | 23.15% |
| Each capped at 26% | 4.82% | 0.67% |
| Each capped at 25% | Initial commitments fail | Initial commitments fail |
| Flexible mix with 25% of the total value available | 95.54% | 60.91% |

The last two cases have the **same total import ceiling** at prior prices. In the first, every supplier area and industry can deliver at most a quarter of the old flow to the US. In the second, each can supply up to the full prior flow while all deliveries together remain under the same budget. No new routes open. The latter gives the planner exceptional bargaining power. Extra access is a sensitivity test after the China cutoff. We have no estimate that suppliers would offer either arrangement.

A common floor of 0.67% means that at least one remaining class cannot be raised above that fraction while all the others do as well. It does not describe a typical household. At 25% per route the largest priority program reaches 49.76%. At 26% it reaches 50.59%. The knife edge is specific to the accounts and selected call. Using 2022 instead gives 46.37% and 47.16%, while 2023 gives 51.29% and 52.06%. We chose the one-point comparison after the first 25% run.

### How much access changes the answer?

Take the same extra order and find the smallest whole percentage cap per remaining route that lets the US fill it. Then require at least half the ordinary final orders left over in **each** US industry. We still protect 90% of both original baskets and reserve half of both for partners in either test.

| Year of production accounts | No floor for remaining US orders | Half of each remaining US class |
| --- | ---: | ---: |
| 2022 | 30% | 88% |
| 2023 | 24% | 82% |
| 2024 | 26% | 79% |

In 2024 the extra commitments raise the required cap by 53 percentage points. These are limits on what can arrive from each supplier area in each industry. A feasible plan need not take that much from every supplier. With flexible sourcing under a single budget the previous table shows why these thresholds need not apply. A planner needs to learn **which receipts can be reserved**, even after the Chinese cutoff is stipulated.

This exploratory extension uses the same [solver](civil_reserve.py) and input as the release. It is separate from the 34 saved scenarios. Each entry has two numerical checks. One point below it, even the optimistic US-only ceiling falls short of 50%. At the entry, a simultaneous 50-area allocation clears 50%. A smaller cap cannot enlarge the feasible set. Only the earlier 2024 rejection at 25% has the [Lean check](#a-domestic-bound-on-every-international-plan). Reproduce the six brackets from the repository root with the local input.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=research/trade-stop:. \
  uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python - <<'PY'
from pathlib import Path
from civil_reserve import read, Policy, column, local, PPM
cases = {2022: (30, 88), 2023: (24, 82), 2024: (26, 79)}
seen = set()
for year, net in read(Path(".local/trade-stop/v1/io.tsv.gz"), sorted(cases)):
    assert net.audit()['balance_error_max_million'] == 0
    assert year not in seen
    seen.add(year)
    for residual, step in zip((0.0, 0.5), cases[year]):
        lower = local(net, Policy(access=(step-1)/100, residual=residual))
        upper = column(net, Policy(access=step/100, residual=residual))
        print(year, residual, step, round(lower[0]*PPM) if lower else None, upper, flush=True)
        assert lower is not None and lower[0] < .49999
        assert upper["joint"] > PPM // 2
assert seen == set(cases)
PY
```

## What a broad industry can hide

The [earlier acceptance rule](compatibility.py) restricts the amount a US producer can replace to 10% above its surviving purchases of each large input. We apply it to loss of direct Chinese inputs while joint balances still constrain the wider system. Count inputs of at least 1% of production value and the priority maximum falls to 81.75%. Lower the threshold to 0.1% and even the US floors alone fail.

The clearest warning comes from residential and social care (Q87_88). Textiles, apparel and leather account for 0.387% of its production value. China supplied 37.87% of this input by recorded value. With a fixed recipe the surviving amount plus 10% permits only 68.34% of baseline production. Even reserving all remaining imports of care services for these consumers and charging only the sector's own intermediate use gives at most 70.23% consumption coverage. The 90% target needs at least 40.98% extra eligible supply above the surviving textile purchases under this rule.

This is a reason to check inventories, washable substitutes, changing specifications and urgent replacement orders before accepting a modeled service failure. We have no evidence that every dollar of this input is indispensable to a day of care.

## A domestic bound on every international plan

A production unit uses the earlier industry's input shares. Each seller's exports fit within its output. Home production plus receipts must cover intermediate demand, exports, and protected and additional orders. Each shipment fits a surviving route. The joint LP checks the reconstructed ledger and compares the objective to a nonnegative dual bound. The US relaxation gives the country all allowed incoming supplies and cancels every export obligation, even dropping the shared budget if present. A failure of that relaxation rules out every more restrictive plan.

Let B be each domestic producer's prior output, A its matrix of input purchases, x its activity fraction in [0,1], I total prior non-Chinese imports, E protected consumption and K equipment orders. Let r cap every non-Chinese route as a fraction of earlier flow. Multiply the US balance by any nonnegative weights w and sum. Each producer can contribute at most its positive weighted net output.

```text
f w·E + g w·K ≤ Σⱼ max(0, wⱼ Bⱼ − Σᵢ wᵢ Aᵢⱼ) + r w·I
```

[ResearchLab.CivilReserve.bound](../../proofs/ResearchLab/Economics/CivilReserve.lean) proves this inequality over rational quantities for any finite set of industries. The solver suggests weights. The [certificate calculation](civil_reserve.py) rounds the weights to a nonnegative integer grid, reconstructs the four totals with integer arithmetic in thousands of euros and includes every industry. Given those totals and the stated balance, [Studies.CivilReserve.threshold](../../proofs/Studies/CivilReserve.lean) proves r must exceed **25.0378%** for f = 0.9 and g = 1.4. Thus the uniform 25% case fails however other countries allocate. The 26% plan is a numerical feasibility result. The proof does not impose this cap on an allocation with a pooled budget.

The [Lean reader](../../proofs/CheckCivilReserve.lean) compares four integers against the saved calculation. The input extraction, physical meaning of the account codes and LP witnesses remain outside the proof. Null entries denote numerical infeasibility. Only the stated cut has this formal check.

## What would make a reserve credible?

Set operational minimums in delivered units with the responsible service, including repair and replacement. For example, choose verified water deliveries, powered care beds and refrigerated transport hours. Follow each service to the actual parts, processes, technicians and recurring inputs needed to run it. For each date keep three records separate.

* **Guaranteed** quantities need a buyer right, approved specification and independent supply through every required stage. Include usable stocks by location and expiry. Check each supplier's other commitments and common upstream equipment.
* **Conditional** quantities depend on a foreign allocation, unresolved origin, new qualification or startup. Exercise them with a paid trial and a deadline. Record refusals and unusable output.
* **Unknown** links earn zero guaranteed credit and retain a possible upside. Test the plan again without them. An unidentified source does not establish that actual supply is zero.

Admit a new priority order only while the service minima and repair schedule still fit jointly. Infeasibility should identify which quantity to procure or which commitment to reconsider. At day 180, repeat without spending the same opening stock again. A requirement that cannot be replenished is a bridge with an expiry date.

## Replay

Run `just verify-civil-reserve` for [tests](test_civil_reserve.py) and physical calculations, `just verify-proofs` for Lean, and `just replay civil-reserve-v1 civil-reserve-data` with the [private release archive](../../releases/civil-reserve-v1.json). With local inputs use `just verify-civil-reserve-data .local`. The archive includes the unchanged [FIGARO input](files.json) from the bilateral study plus seven [readings](civil-inputs.json). MP is a full page. The other six are short excerpts manually selected from indexed documents because direct downloads returned HTTP 403 or 502. The text checks verify the excerpts. They do not authenticate the entire originals. The linked reports remain the authority.

The replay solves a domestic relaxation and a joint LP for 34 scenarios. The saved scales are millionths of each stated denominator. The scientific environment uses NumPy 2.5.5 and SciPy 1.18.1. The first exploratory interior-point run was stopped for speed. We used dual simplex for the reported results. This is a retrospective stress test selected after trying alternative floors. There is no prediction lock.

On 29 December 2026 we searched both local indexes using `lab-papers --json search QUERY --scope abstract --limit 5`, newest first, no year or availability restriction. PubMed snapshot `full-pubmed26n1767-e21942ab6af869c6`, arXiv `reading-04566c8439fd6f69`. The queries `"rare earth" "stockpile" "magnets"`, `"critical minerals" "defense" "stockpiling"` and `"critical inputs" "rationing" "supply"` returned zero. `"supply chain" "civilian" "defense"` returned eight. The first five (PMIDs 42593100, 41668379, 41234958, 40336273, 38191494) concerned health system response. None supplied an industry-wide minimum. Neither index covers all economic research.
