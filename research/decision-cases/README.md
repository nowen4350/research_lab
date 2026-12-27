# Would we have made a better decision?

**The simple rules won both comparisons overall.** In Texas, waiting five weekdays before chasing a record caught more billing peaks with fewer interruptions than the optimized rule. In US trade, the recent trend found 223 large declines in 344 reviews. Adjusting for the mix of Chinese and other suppliers found 220. A buyer with only a China exposure list would have found 159.

The most useful finding came from a failure. **All three screens missed all three large declines among five types of air conditioners.** Looking inside that market changes what a buyer should investigate.

[Supplier trace](suppliers.md) · [Honghai filings](honghai.md) · [Cooling](#which-air-conditioners-would-fit) · [Import desk](#who-gets-a-supplier-review) · [Texas](#when-should-a-data-center-pause) · [Future test](#what-will-fail-in-2027) · [Checks](#checks)

We committed the [plan](plan.md) in [3b9a9ad](https://github.com/nowen4350/research_lab/commit/3b9a9adf5884ec0ffe600077a49ae8ea93133099) and [decision digests](lock.json) in [33274bb](https://github.com/nowen4350/research_lab/commit/33274bb29d8454766f2d63383a2090d775abd2c5) before retrieving the July 2026 Census tape and scored ERCOT workbooks. Both tests are retrospective. The lab had already studied [hourly demand](../capital-worlds/power.md), [earlier import declines](../reallocation/) and [air conditioners through October 2026](../trade-stop/cooling.md). In particular, the five July 2026 AC quantities already appear in [earlier monthly series](../../proofs/Studies/ThaiClock.lean). The AC investigation below is exploratory. Removing those five lines leaves both primary budgets and every hit count unchanged. We compare explicit rules. Neither a manager's actual selections nor realized savings were observed.

## Which air conditioners would fit?

[Through October](suppliers.md), small imports fell 806,122 against 2025 yet stood 33,330 above 2024. The supplier study follows a Frigidaire item to Midea Thailand and a historical Hisense model to a customs ruling. [Studies.WindowLoss.protect](../../proofs/Studies/WindowLoss.lean) proves that 207,893 opening units cover every timing of a hypothetical loss of 262,377 units when maintaining the prior pace outside mainland China. This assumes ten monthly deadlines and free carry. [Check the evidence, arithmetic and Lean inputs](suppliers.md#checks).

A US distributor wants to repeat last year's deliveries. The July inbound report looks alarming. The year-to-date report looks reassuring. Both are accurate for the [Census](https://www.census.gov/foreign-trade/data/IMDB.html) window and wall AC family, HS 841510, first quantity in units.

| Arrival period | 2024 | 2025 | 2026 | Change from 2025 |
|---|---:|---:|---:|---:|
| January–April | 4,260,244 | 5,634,174 | 5,928,087 | +293,913 |
| January–June | 6,337,412 | 7,423,492 | 7,792,383 | +368,891 |
| July alone | 391,442 | 374,943 | 185,648 | −189,295 |
| January–July | 6,728,854 | 7,798,435 | 7,978,031 | +179,596 |

The [2025](https://www.census.gov/trade/downloads/2025/Merch/im_m/IMDB2506.ZIP) and [2026 June files](https://www.census.gov/trade/downloads/2026/Merch/im_m/IMDB2606.ZIP) agree exactly by code and origin with July year-to-date less July itself. We inferred June 2024 from July. Switching to imports for consumption preserves both directions in 2026, up 197,590 through July and down 189,316 in July.

Through July, reported arrivals from mainland China fell **1,299,028**. Other origins rose **1,478,624**, including Indonesia (+779,646), Thailand (+524,968) and Mexico (+137,697). Neither a switch of factory ownership nor independence from Chinese components follows. See the [earlier component evidence](../trade-stop/chains.md). Timing also matters. In July alone, non-China origins fell 66,670 units.

If everything can substitute, saving 189,295 of the earlier 368,891 net extra arrivals (51.3%) would bridge July. That calculation assumes the units were still free. Within the same code, even carrying **every positive early difference** would cover only 132,203 of 252,823 gross July losses. Other codes gained 63,528 in July. Calling those interchangeable would hide which specifications were short.

### How much reserve would have sufficed?

Take the five cumulative pairs from the [2025](https://www.census.gov/trade/downloads/2025/Merch/im_m/IMDB2507.ZIP) and [2026](https://www.census.gov/trade/downloads/2026/Merch/im_m/IMDB2607.ZIP) July archives and impose three deadlines using the April and June archives too. For each deadline treat 2025 arrivals as the target and 2026 arrivals as the available supply. Carry unused units forward without loss. A missed deadline cannot be repaired later. Assume instantaneous nationwide delivery within a permitted group and choose opening stock with hindsight. Exclude domestic supply, exports and all other competing uses.

| HS 841510 suffix and abbreviated description | Through July 2025 | Through July 2026 | Minimum opening units if separate |
|---|---:|---:|---:|
| 3040 · self-contained, smallest band | 5,327,939 | 4,627,625 | 700,314 |
| 3060 · middle band | 2,091,844 | 2,453,754 | 0 |
| 3080 · largest band | 189,506 | 416,755 | 0 |
| 6000 · reversible | 107,195 | 406,517 | 0 |
| 9000 · other | 81,951 | 73,380 | 19,591 |

**A procurement question worth asking first** is whether customers who ordered 3040 can accept a larger self-contained machine at the required date and location. Pooling the three self-contained sizes cuts the conditional reserve by 589,159. Even that generous substitution leaves a gap.

| Allowed substitution | Minimum opening units for all three deadlines |
|---|---:|
| Any of the five | 0 |
| Pool only 3040, 3060 and 3080 | 130,746 |
| Match all five separately | 719,905 |

Just matching July cumulative totals separately would require 708,885. The extra 11,020 comes from 9000's earlier April deficit. Actual lost sales could be zero. A change in the sizes customers prefer, inventories or real installation compatibility can reverse the recommendation. The next evidence is accepted substitutions, uncommitted inventory and open orders by size. The stock figures are conditional bounds under a prior-year benchmark, never purchase quantities.

[Lean application](../../proofs/Studies/WindowUnits.lean) `Studies.WindowUnits.budget` uses [the inventory identity](../../proofs/ResearchLab/Economics/Replacement.lean) `ResearchLab.Replacement.gap`. It proves that some allocation of a given stock budget can meet every deadline exactly when the budget covers the sum of the group reserves. Each reserve is the maximum positive cumulative deficit. `Studies.WindowUnits.required` specializes this to the three menus for **every** nonnegative integer budget. [The reader](../../proofs/CheckWindowUnits.lean) compares 30 cumulative quantities and the three thresholds against [the replay](results.json). Lean does not establish demand, the input records or which substitutions work.

## Who gets a supplier review?

A monitor on June 30 can inspect one in ten eligible lines in each physical unit. We score an alert if July US general imports from **all** origins fall at least 20% year on year. [Census definitions](https://www.census.gov/foreign-trade/reference/definitions/index.html) measure arrivals. A decline could reflect fewer purchases or earlier delivery. We give no credit for a causal story.

[April trade was announced on June 9](https://www.bea.gov/news/2026/us-international-trade-goods-and-services-april-2026). Assume access to January–April detail by June 30. The files available in December may incorporate revisions. Apply the [frozen screen](plan.md#one-investigation-per-ten-import-lines) before checking the outcome. Require at least 25% of 2025 quantity from China, at least 1,000 July 2025 items or kg, and stable code, description and unit on the input tapes. All 3,455 later labels matched. The selection excludes low-exposure and reclassified goods. All hits count equally. Adding counts across the two desks never adds units to kilograms.

| Desk | Large declines | Review slots | China share | Jan–Apr trend | Mix by origin |
|---|---:|---:|---:|---:|---:|
| Items | 793 / 1,888 | 188 | 83 | **120** | 114 |
| Kilograms | 683 / 1,567 | 156 | 76 | 103 | **106** |

The trend compares January–April quantities year over year. The mix applies separate China and outside growth factors to last July's source weights. Each factor is capped at two with one for a zero base. The decision rule [is executable](choose.py). These design choices change together. The comparison cannot attribute the difference solely to weighting.

The mix needed five extra hits per 100 reviews against **each** control in **each** unit. It beat exposure and failed against trend. For items the rules shared 135 selections. Among their 53 distinct choices per side, mix found 27 and trend 33. At equal value per fixed problem, mix would have to convert its unique hits into remedies at more than 33/27 times the trend rate to win. For kg, 109 overlapped. Mix won 24 to 21 on the rest. That advantage disappears if its relative conversion falls below 21/24. Fixability and supplier reactions are unmeasured.

### What changes the decision?

| Stress | Items, mix / trend | Kilograms, mix / trend |
|---|---:|---:|
| Review 5% | 62 / 59 | 58 / 56 |
| Review 20% | 217 / 222 | 195 / 183 |
| 15% decline | 118 / 125 | 108 / 103 |
| 25% decline | 111 / 115 | 104 / 99 |
| 30% decline | 109 / 110 | 101 / 97 |

The two budget rows use the same 20% event. Other rows use the original budget. We interpret the tolerance in the plan as five percentage points and floor each budget separately. With half the budget the mixed rule wins in both units. Those differences of three and two hits are small. We have one July and many correlated goods.

Separate 10% chapter budgets give 28/39 for both rules on counted machinery lines and 21/34 versus 22/34 on counted electrical lines. The kg desks tie at 4/6 and 2/2 respectively. The [sector tables](results.json) also show the chapter distribution of the national decisions. All methods spent zero national slots on the five eligible AC lines. The screen rewards relative declines, regardless of a line's absolute impact.

Other exploratory checks expose limits. The portable computer and residual industrial robot codes failed the input screen. Their unfiltered July receipts moved in opposite directions. Lithium-ion heading 850760 has two additional reported codes in the 2026 file. We cannot translate a count of batteries of different sizes and systems to stored energy.

## When should a data center pause?

A hypothetical Texas customer can move 1 MW of work for three hours, up to four weekdays per month. An interruption earns credit if it covers the actual 15-minute system peak for June, July, August or September. At noon the customer sees only that day's and preceding days' [EIA forecasts](https://www.eia.gov/electricity/930-content/about.html). Day-ahead forecasts are normally available that morning. Archive revisions and missed publication times remain possible.

Take each weekday's highest forecast ending 14:00–20:00 CDT. Act on new monthly weekday records. The simple controls take the first four or wait five weekdays before taking records. Both remember earlier observations. The lab policy saves a slot when the modeled value of waiting exceeds that of acting. With random arrival order on weekday i of n, a record lasts with probability i/n. Compare that with the extra chance of success from keeping one more slot for later. [Tests](test_decision_cases.py) check the recurrence against all permutations up to seven days.

We score against actual [ERCOT workbooks](https://www.ercot.com/mp/data-products/data-product-details?id=NP9-83-M) for [2023](https://www.ercot.com/misdownload/servlets/mirDownload?doclookupId=961277079), [2024](https://www.ercot.com/misdownload/servlets/mirDownload?doclookupId=1055377059) and [2026](https://www.ercot.com/misdownload/servlets/mirDownload?doclookupId=1304948690). Search revealed 2025 times before the lock. We excluded that year. None of the 261 forecast weekdays was missing. Sunday June 30, 2024 and Saturday September 12, 2026 were beyond the weekday contract. The highest forecast weekday coincided with the charged day in only **2 of 12** months. The policy optimized the wrong target for this customer.

### What is a pause worth?

Use the [reported 2025 wholesale rate, page 27](https://www.ercot.com/files/docs/2026/04/13/11.1-Strategic-Discussion-on-Resource-Adequacy-and-the-Role-of-Demand-Response.pdf#page=27) of $68.55/kW-year as a common scale. One full hit is $17,137.50 under complete pass-through. Subtract an assumed $250 per MWh moved. Ignore discounting, energy price changes and restart effects. Values below cover three summers together.

| Rule | Hits in 2023 / 24 / 26 | MWh moved | Net at $250/MWh | Break-even per MWh |
|---|---:|---:|---:|---:|
| Wait five weekdays | 2 / 0 / 2 | 99 | **$43,800** | $692.42 |
| First four records | 1 / 1 / 1 | 138 | $16,912.50 | $372.55 |
| Optimize forecast rank | 1 / 0 / 1 | 114 | $5,775 | $300.66 |
| No response | 0 / 0 / 0 | 0 | $0 | — |
| Every weekday, over budget | 4 / 3 / 3 | 783 | −$24,375 | $218.87 |

Waiting dominated the optimized rule on both hits and time lost in the pooled sample. In 2024 only the first-record rule covered a peak under budget. At zero interruption cost, waiting still wins under budget. At $1,000/MWh doing nothing wins. If all peaks shift an hour later, waiting loses one hit and retains its lead at $250. Moving an hour earlier or interpreting timestamps as starts leaves all three budgeted hit counts unchanged.

The customer must be small enough that its own response leaves the peak in the window. If coordinated curtailment moves every credited peak outside, waiting loses its entire $24,750 of interruption costs. At the chosen cost, waiting needs two surviving full credits. A site would need its actual tariff, the margin to competing intervals, deadline penalties and an archive of what it knew each morning before acting.

## What will fail in 2027?

The [forward lock](forward.json) at [ee7d4df](https://github.com/nowen4350/research_lab/commit/ee7d4df7861ef918cf22e82218cda76650faac43) fixes 201 item reviews and 165 kg reviews per method on 3,663 lines. The mixed rule and trend disagree on 94 choices per method. Score January–April 2027 against January–April 2026 using the [planned change of horizon](plan.md#a-fresh-decision). This is prospective. July 2026 is the signal month, so success would show transfer across seasons. The test leaves a buyer's ability to fix a problem unmeasured.

## Checks

Run `just verify-decision-cases` first. It reads Git alone with the locked environment. The [23-file manifest](inputs.json) includes hashes, locators, the two local paper snapshots, exact abstract searches and search limitations. The historical comparison uses the existing [Census detail reader](../reallocation/trade_tape.py). The [AC audit](air_imports.py) independently reconciles general and consumption totals. [Power scoring](power_case.py), [selection scoring](import_case.py) and [replay](replay_cases.py) contain the calculations.

```bash
just verify-decision-cases
just verify-decision-cases-data .local
just verify-proofs
```

For the private watchlist run `PYTHONPATH=. uv run --locked --offline python research/decision-cases/replay_cases.py --root .local/decisions/v1 --reviews`. It writes `.local/decisions/reviews-2027-04.csv` once. Filter to **Trend** or **Mix** to see the disagreements, or include **Both** for a full list per rule. A blank rank means outside the budget. The unit and precomputed event threshold apply to US arrivals across all origins.

The second command takes the manifest filenames under `.local/decisions/v1/`. It verifies digests and passages, reconstructs every ranking, then compares results and future choices. No network is used. After publication place only the new Census file `IMDB2704.ZIP` under `.local/decisions/future/` and run the following. The command checks the old digests before opening the new tape. Record its hash and publish the result separately.

```bash
PYTHONPATH=. uv run --locked --offline python research/decision-cases/replay_cases.py \
  --root .local/decisions/v1 --future .local/decisions/future
```

[Release decision-cases-v1](../../releases/decision-cases-v1.json) pins the checked code and 23 saved inputs. With the [restored archive](../../releases/), run `just replay decision-cases-v1 decision-cases`, `just replay decision-cases-v1 decision-cases-data`, `just replay decision-cases-v1 knowledge` and `just replay decision-cases-v1 cached-decision-cases proofs/.lake/packages`.
