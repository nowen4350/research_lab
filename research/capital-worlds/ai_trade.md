# When does free software make a trade threat expensive?

**A country can improve its own fallback, lose power over its customer and have more to lose from retaliation.** A replacement that arrives 30 days late can be useless at six months and still force a price cut on a three-year contract. In the example below, by three years the original sellers have more income at stake in both directions, yet neither can impose a net loss on its customer by withholding supply.

Consider one investment decision in civilian parcel handling. Give both countries free creation of a better picking policy. Charge for running it. On a cohort sized to 2025 machinery imports, a hypothetical 60-day Chinese adoption lead can outweigh a nearly sevenfold US advantage in imported items at six months. At three years the same lead matters much less. **The direction at six months can turn on less than one day of acceptance delay.** There is no evidence here that either country actually leads by 60 days.

The calculation concerns **extra operating surplus on new orders**. It excludes what existing machines produce, the ordinary gains from trading them and the rest of each economy. The exercise is exploratory. I chose the numerical example after locating the reversal.

## What crossed the border

Use the same [handling machinery heading, p. 49](https://learning.usitc.gov/hts-docs/documents/Chapter%2084.pdf#page=49) in both countries. HS 2022 code 842870 covers industrial robots under lifting, handling, loading or unloading machinery. Take annual UN Comtrade reports by the [United States](https://comtradeapi.un.org/public/v1/preview/C/A/HS?period=2025&reporterCode=842&cmdCode=842870&flowCode=M&includeDesc=true) and [China](https://comtradeapi.un.org/public/v1/preview/C/A/HS?period=2025&reporterCode=156&cmdCode=842870&flowCode=M&includeDesc=true). Use imports from the world less same-reporter origin, including any subsequent re-exports. Require integral item counts, unit 5 and explicit false quantity estimation flags. Report primary value separately in current US dollars.

| Importer, 2025 | Foreign items | From the other country | From elsewhere | Partner value | Value per partner item |
|---|---:|---:|---:|---:|---:|
| US | 81,930 | 8,921 | 73,009 | $54,795,312 | $6,142 |
| China | 11,778 | 6 | 11,772 | $733,104 | $122,184 |

China's world total includes 190 own-origin items. The [Chinese export report](https://comtradeapi.un.org/public/v1/preview/C/A/HS?period=2025&reporterCode=156&cmdCode=842870&flowCode=X&includeDesc=true) shows 9,057 to the US. The [US export report](https://comtradeapi.un.org/public/v1/preview/C/A/HS?period=2025&reporterCode=842&cmdCode=842870&flowCode=X&includeDesc=true) shows **78** to China. Origin, destination, timing and classification can differ. Treat these as alternative counts, never a sum or a confidence interval.

| Partner share of foreign imports | US items | China items | US value | China value |
|---|---:|---:|---:|---:|
| 2022 | 1.23% | 1.16% | 0.57% | 6.20% |
| 2023 | unknown | 0.36% | 1.39% | 3.76% |
| 2024 | 6.54% | 0.04% | 4.28% | 3.64% |
| 2025 | 10.89% | 0.05% | 6.77% | 1.82% |

**A check against history.** In 2022 the country with higher exposure by count had lower exposure by value. In 2024 the item shares differed by over 160 times while the value shares differed by less than a point. The 2023 US world quantity is estimated. No conversion from these units to productive hours survives by assumption alone.

The [earlier two-code study](trade.md) tested net exports and compared Japan's reports. Here the narrow heading ties a specific task to a possible imported complement. It includes other uses and misses robots under other codes. As the [fleet comparison](fleets.md) illustrates, adding these flows to installations would mix populations. No claim that these shipments all went to civilian parcel lines is needed to compute the trade shares.

## What a working hour is worth

Take a prospective order book repeating those counts once, all available at day zero under exchange. In a reciprocal interruption both countries withhold new bilateral deliveries before investment. Other suppliers keep delivering. Existing machines continue. Follow the same order book for 180 or 1,095 days, with no renewal, discounting or residual value. A common eligible fraction scales all results. Tables show the **one eligible cell per item** stress. At 1% common eligibility divide dollar totals by 100. Allow different fractions below.

[Li et al., Tables 2–3, pp. 6–7](https://arxiv.org/pdf/2506.09765v1#page=6) compare two million physical test-cell picks, one million per arm. The control already used learned ranking. Misses fell from 22,310 to 18,015 while multiple picks rose from 0.84% to 0.89%. Use table labels where the text repeats C. This supplies an engineering comparison only. Free creation making such a policy available everywhere is a hypothesis.

Reuse the [recovery experiment](../productive-capacity/robotics.md#the-time-a-buyer-can-afford). Give one missed pick one extra cycle and separating multiple parcels six. Assume equal other losses, additive delays, a fixed accepted lot, and another paying use for released time. Control needs 1,072,710 cycles. At the printed rates the software saves 4,295 − 6 × 500 = 1,295 cycles. The share of hours released is `f = 1,295 / 1,072,710`, just **0.121%**. At nine cycles for separation the buyer declines. If dispatch binds and no hours can be redeployed, set the value of time to zero.

For a scale check, [NVIDIA's launch post and Table 1](https://developer.nvidia.com/blog/nvidia-jetson-orin-nano-developer-kit-gets-a-super-boost/) quote $249 and a 25 W module mode for a Jetson Orin Nano Super developer kit. Charge one incremental kit per cell and 25 W throughout scheduled hours at an assumed $0.10/kWh. This is a cost scenario. There is no benchmark here for running this policy on that board, production certification, actual wall power or access in either market. Add training, support, cooling, supervision and latency losses where incurred. Loss of compute access can make a cell ineligible.

Let `v` be the contribution from a released hour after other variable costs. A site accepts after `d` days including trials and integration, then schedules 16 hours daily. Let `F` be the old incremental creation expense allocated per cell.

    T = 16 max(H − d, 0)
    g(F) = max(0, T(f v − 0.0025) − 249 − F)
    gain from free creation = g(0) − g(F)

With positive time and saving, adoption requires **v > [0.0025 + (249 + F)/T] / f** for a strict gain. Add any remaining creation expense to the new cost too. Subtract old and new options separately if hours or access also change. The main comparison assumes creation used to be prohibitive. If both already deploy, the gain is capped at the fee removed. If the fee is a transfer, track the displaced seller.

## Who keeps the gain

Write `nᵢ` for other-origin items, `bᵢ` for partner items and `gᵢ` for the free option. Initially there is no replacement. Competitive other suppliers extract no extra rent. Each bilateral seller collects fraction `s` of the new gain through the equipment price, with zero alternative earnings on those sales. Assign buyer gains to users and seller gains to origin residents. This needs [actual ownership and pricing evidence](../constraint-tests/ownership.md) to become an income calculation.

    Oᵢ = nᵢ gᵢ                   own gain under mutual interruption
    Lᵢ = (1 − s) bᵢ gᵢ          buyer gain lost if j cuts supply
    Rᵢ = s bⱼ gⱼ                export rent lost if i cuts supply
    Eᵢ = Oᵢ + Lᵢ + Rᵢ           gain under exchange

A unilateral cut by i costs i **Rᵢ** and removes **Lⱼ** from j. Its capacity to impose that loss depends on the other country's buyers. Improving Oᵢ alone cannot raise it. Across countries the transfers cancel exactly. As in the [earlier power comparison](../advantage/power.md), a better fallback and the ability to extract a concession require separate tests.

For exchange set `Aᵢ = nᵢ + (1 − 2s)bᵢ`. For interruption set `Aᵢ = nᵢ`. Subtracting the two accounts gives a larger US gain exactly when `A_US g_US > A_CN g_CN`. Multiply each A by its own eligibility fraction if equal across origins within a country. With both active, common v and positive denominator the US leads above

    v* = [0.0025 + 249(A_US − A_CN)/(A_US T_US − A_CN T_CN)] / f.

Reverse the inequality for negative denominator. At zero or with inactive sites use the original comparison. A seller receiving half the surplus makes the bilateral terms disappear from the difference. Above half, additional bilateral business benefits the seller more than its customer.

## Where the ranking turns

Give the US a 90-day adoption lag and China 30 days. Set s to 25%. These are sensitivities. Every threshold is dollars per released hour.

| Horizon | US adoption | China adoption | US passes China in exchange | US passes China under interruption |
|---|---:|---:|---:|---:|
| 180 days | 145.31 | 88.01 | 164.74 | 166.36 |
| 1,095 days | 14.90 | 14.18 | 15.037 | 15.047 |

At **$165**, the US gains $34.24 per cell by day 180 before transfers and China $223.06. Here are the cumulative illustrative gains in millions of dollars.

| Horizon | US exchange | China exchange | US interruption | China interruption |
|---|---:|---:|---:|---:|
| 180 days | 2.729 | 2.703 | 2.500 | 2.626 |
| 1,095 days | 232.234 | 43.037 | 212.734 | 36.524 |

The narrow early reversal has several ways to fail.

* At $165 the US must qualify by day **90.11** under exchange or **89.45** under interruption to reach parity. Equal lags remove China's early advantage on the remaining orders. The US needs 99.03% of China's eligibility rate with exchange and 105.05% under interruption. At three years these ratios fall to 16.18% and 17.17%.
* With s at 75%, the early exchange crossing rises to $168.27 and China leads in both states. If the old code cost only $50 per cell, China already used the policy in the short case. Removing the fee adds $2.500m versus $0.589m under interruption, favoring the US.
* Rounding the multiple-pick rates allows roughly 400–600 extra events. The early exchange crossing spans **$112.58–306.97** and the interruption crossing **$113.69–309.98**. The central reversal is much narrower than this uncertainty. These are sensitivities, with no allowance for transfer error or statistical sampling.

To compare national gains, add each country's **other** gains net of displaced production and payments, counting each transaction once. Under the full eligibility example, a Chinese advantage elsewhere of just $25,723 erases the early US exchange lead. Under interruption an extra $126,319 on the US side erases China's lead. Even these hurdles shrink with common eligibility. To increase the US share of combined real income, total US gains divided by initial US income must exceed the corresponding Chinese fraction, all valued at common prices. Neither those residual gains nor their incidence are identified here.

## When retaliation pays

Suppose j has already cut exports. Country i can leave its exports open or commit to a reciprocal cut. Both know the quotes and fallback terms. Provided the first cut would otherwise persist, the prize from reopening is the buyer's lost gain. The response costs K regardless of outcome. With conditional probability p the first mover restores exchange immediately and the response lapses. Otherwise both cuts last through the horizon. Given the initial cut, responding adds

    p Lᵢ − (1 − p) Rᵢ − K.

The break-even probability is **(Rᵢ + K)/(Lᵢ + Rᵢ)** when the denominator is positive. With no exposure only K matters. More income from selling to the other side raises the cost of an unsuccessful response. More reliance on its supplies increases the prize for restoring trade. Scaling both equally leaves the threshold unchanged at K = 0. With pre-existing exposure add ordinary buyer and seller losses to L and R respectively. At fixed p and K, cheaper creation makes response less attractive exactly when `(1 − p) ΔRᵢ > p ΔLᵢ`.

| Respondent, 180 days at $165 | Buyer loss L | Export rent R | Required p at K = 0 | Using exporter counts |
|---|---:|---:|---:|---:|
| US | $229,065 | $335 | 0.146% | 1.84% |
| China | $1,004 | $76,355 | 98.70% | 85.59% |

The last column replaces bilateral counts only. The day-180 exchange crossing barely moves to $164.80, yet the implied incentive to respond changes substantially. At three years the importer-based thresholds are 0.024% and 99.79%. These are **incremental stakes only**, never estimated probabilities of backing down.

Why would j reverse? If j can observe the commitment and undo its cut, let Dⱼ be its private net advantage of continuing over reopening before the response, already net of its lost sales. It reopens on strict preference if **Dⱼ < Lⱼ**. Thus p depends on the distribution of Dⱼ *among initiators*. A first mover anticipating reversal may never start. If it cannot react in time, p is zero and a costly reply cannot pay through restoration alone. A demand, concessions, future deterrence or domestic political rewards need separate evidence. This is a continuation decision, with [selection into the observed dispute](../trade-stop/selection.md) unresolved.

## A backup changes the offer

Now let a third supplier quote before commitment, able to deliver the same service after an extra h days. Both parties see the offer. Give the incumbent a ceiling of s times the gain and let it match the buyer's best alternative. The buyer accepts a tie. Let z be the free option after that delay, net of replacement costs, between zero and g. The incumbent takes the largest feasible premium.

    rent per item = min(s g, g − z)
    buyer loss per item = g − z − rent

Add b z to the buyer's fallback and send the rent to the exporting side. This adapts the [competing offer calculation](../advantage/offers.md#one-plant-and-several-possible-uses). For a positive gap, a cut costs the seller more than the buyer precisely when **g − z < 2s g**. At **z ≥ (1 − s)g** the buyer loses nothing at the negotiated price. A seller can still lose its entire premium. A different bargaining rule sharing the residual g − z would leave positive buyer exposure whenever the backup is slower, g is positive and s < 1.

At $165, with no extra replacement bill, a day costs 16(f v − 0.0025). The maximum delay that eliminates buyer loss is s g divided by this daily amount. It rises from **2.72 days in the US and 17.72 in China** at six months to **231.47 and 246.47 days** at three years. A 30-day backup fails both early tests and passes both later ones.

| 30-day backup, direction of withheld supply | Seller cost at 180 days | Buyer loss at 180 days | Seller cost at 1,095 days | Buyer loss at 1,095 days |
|---|---:|---:|---:|---:|
| China to US | $76,355 | $229,065 | $842,250 | $0 |
| US to China | $335 | $232 | $566 | $0 |

With zero buyer loss there is no strictly profitable response through restoration alone. The buyer still waits for the backup. Savings on the premium exactly cover its lost time. This result requires simultaneous binding offers, spare capacity and independence of the contested supply. A quote contingent on somebody else's unfilled order can fail those tests.

## What would settle it

**Public forecast to revisit.** In the first annual 2027 HS 842870 reports available for both countries by 31 December 2028, expect the partner share of foreign items above 5% in the US and below 1% in China. Both must pass. Use the same flags and denominators, record a missing or reclassified series as unresolved. This extrapolates 2024–25. Failure rejects persistence of the exposure pattern. Success alone says nothing about lost service.

**More decisive observation.** At the next comparable parcel-line tenders in both countries, record all bids before award, including refused orders. Price ordinary and improved control on the same hardware. Require a binding independent option and witness its first accepted lot. Within matched parcel and shift blocks randomize policies, measure released paid hours net of retries, compute, support and quality losses, then repeat at 180 and 1,095 days. Check whether a better fallback actually reduces the premium one for one once the ceiling stops binding. If buyers still suffer verifiable losses at that boundary, reject the matching rule. If non-partner sites share a dependency, reprice O too. The exercise cannot determine national balance without domestic capacity, other sectors, ownership and price responses.

## Replay

Run `just verify-ai-trade` for public calculations and tests. For the pinned layout, `just verify-ai-trade-data .local` reads the twelve SHA-256 objects and jetson.html together under `.local/ai-payoffs/v1/`.

From the repository root in the locked environment, the first command uses Git only. The last also checks twelve existing archive objects by reference and one new file under `.local/ai-payoffs/v1`. See the [input manifest](ai_trade_inputs.json), [calculation](ai_trade.py), [tests](test_ai_trade.py) and [lineage](../../frontier/lineage/ai-trade.json).

```sh
PYTHONPATH=. .venv/bin/python research/capital-worlds/ai_trade.py
.venv/bin/python -m pytest -q research/capital-worlds/test_ai_trade.py
PYTHONPATH=. .venv/bin/python research/capital-worlds/ai_trade.py --archive /srv/data/research-lab/repo/.local/releases/sha256
```

Search on 27 December 2026 used lab-papers with PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, both sources, all years, abstract scope, newest first. Queries `"industrial robots" productivity` (23 hits, limit 4), `"trade war" retaliation` (2, limit 4) and `"robotic picking" "parcels"` (0, limit 5) supplied no matched bilateral cell accounts in the inspected results. Followed the earlier study to `lab-papers show arxiv:2506.09765` and checked v1. A follow-up abstract search for `"robotic" "induction" "amazon"` returned three arXiv hits (limit 4), including the same work. Live 2025 import data arrays matched both archived reports. Two empty Chinese monthly previews for January and December cannot establish monthly timing. No held-out outcomes scored.

[Release ai-trade-v1](../../releases/ai-trade-v1.json) keeps the input hashes together. Run `just replay ai-trade-v1 ai-trade`, `just replay ai-trade-v1 ai-trade-data` and `just replay ai-trade-v1 knowledge` with the pinned tools and inputs.
