# How many panels came from Indonesia?

[Study guide](README.md) · [Production survey](factories.md) · [Earlier origin counts](../reallocation/alternatives.md) · [Company evidence](contracts.md)

**An origin label cannot close a factory balance.** The US recorded 13.093 GW of 2025 module arrivals with Indonesian origin. [IEA PVPS](https://iea-pvps.org/wp-content/uploads/2026/09/Trends-In-PV-Applications-2026.pdf#page=50) reports about 8.36 GW of Indonesian production for all customers. This exploratory discrepancy survives several checks. It does not identify its cause.

## Two different goods

Use the [Census historical imports](https://www.census.gov/foreign-trade/data/IMDB.html), December files for 2023–25 and June for 2024–25. Use the four ten-digit lines `8541420010` and `8541420080` for cells and `8541430010` and `8541430080` for assembled cells in modules or panels. Each records items first and rated watts second. Use year-to-date fields once per period. The [definitions](https://www.census.gov/foreign-trade/reference/definitions/index.html) distinguish physical arrivals from entries for consumption, which include withdrawals from bonded storage.

| Calendar year | General cell imports, GW | General module imports, GW | Direct mainland cells, MW | Direct mainland modules, MW |
| --- | ---: | ---: | ---: | ---: |
| 2023 | 3.854 | 55.617 | 4.822 | 294.813 |
| 2024 | 14.222 | 54.487 | 1.282 | 182.443 |
| 2025 | 21.721 | 33.082 | 0.583 | 330.266 |

US cell arrivals rose by about 7.50 GW while module arrivals fell by about 21.40 GW in the last year. The [survey](factories.md#output-in-rated-gigawatts) shows US panel production up by 19 GW. This pattern fits additional assembly in the US with imported inputs. It cannot measure the fraction of that increase that used imported cells. Arrival, consumption entry, factory use, shipment and installation can all occur at different times. Cells used in a domestic panel have already contributed to its wattage.

Direct mainland origin was small in these customs rows. The three leading reported cell origins in 2025 were Indonesia, Laos and Malaysia. The leading module origins were Indonesia, Laos and Vietnam. The [supplier example](contracts.md#a-dated-chain) explains why these shares cannot settle ultimate ownership or upstream dependence.

## Chase the discrepancy

| 2025 module comparison | Indonesia | Laos |
| --- | ---: | ---: |
| Reported production, GW | 8.360 | 8.350 |
| US general imports, GW | 13.093 | 5.565 |
| US imports for consumption, GW | 13.065 | 5.465 |
| US general items | 23,442,321 | 9,628,979 |
| General watts per item | 558.5 | 578.0 |
| Arrivals less reported production, GW | +4.733 | −2.785 |

The positive difference is specific to one of the two origins. It gives no estimate of undeclared trade. A strict test says only that at least one assumption fails if every arriving unit must be part of that country's same-year measured production.

1. **Counts and totals.** [The first reader](pv.py) derives byte positions from the printed layouts. It requires correct period, NO and W units, four codes, record lengths and equality of general and consumption totals against the commodity table for both quantities. The [second reader](audit_inputs.py) repeats the country and commodity calculations with fixed offsets over 12,977,843 detail rows. In the five periods there are 5,713 relevant rows. No 2025 Indonesian module detail group with positive recorded watts averaged above 1,000 watts per reported item. This would catch some order-of-magnitude mistakes. Groups can mask errors.
2. **Timing.** Indonesian general arrivals were 1.823 GW in all of 2024 and 4.203 GW through June 2025. December 2025 less the June vintage gives 8.890 GW. The latter is a difference across releases, subject to revisions. The [Indonesian research institute IESR, p. 49](https://iesr.or.id/wp-content/uploads/2026/11/Indonesia-SOlar-Energy-Outlook-2027_IESR.pdf#page=49) describes a late-2025 surge using USITC data. That is partly the same trade evidence. Shipment bunching is plausible but is insufficient by itself to reconcile a full year without opening stocks, timing across years, other sources or measurement differences.
3. **Opposite reporter.** [Indonesia's UN Comtrade series](https://comtradeapi.un.org/public/v1/preview/C/A/HS?period=2025&reporterCode=360&cmdCode=854142,854143&flowCode=X&partnerCode=0,842&includeDesc=true) carries 455,582,308.4 net kg of 2025 module exports to the US and an estimated 21,005,681 items. [The US series](https://comtradeapi.un.org/public/v1/preview/C/A/HS?period=2025&reporterCode=842&cmdCode=854142,854143&flowCode=M&partnerCode=0,360,418&includeDesc=true) carries 23,923,088 items, 480,767 above the archived Census count, and flags estimated net weight. Both six-digit aggregates have `isReported=false`. Only the US item count and Indonesian net weight lack the respective estimation flags. There is no common independently measured watt total. Estimated counts cannot validate the discrepancy. Shipping weight and net weight are different quantities.
4. **Direction.** The US [2023](https://www.census.gov/foreign-trade/schedules/b/2023/c85.pdf#page=30), [2024](https://www.census.gov/foreign-trade/schedules/b/2024/c85.pdf#page=30) and [2025](https://www.census.gov/foreign-trade/schedules/b/2025/c85.pdf#page=33) export schedules give numbers of items on the corresponding lines. Subtracting these from import watts would require an unobserved mix and wattage. Gross arrivals remain gross.

IESR reports 98.2% of Indonesian solar exports went to the US. HS 854143 alone gives 87.5% by net kg in the Indonesian UN series. Do not merge the percentages until product scope, unit, direction, partner basis and vintage agree. The paper does not rely on either share for production.

## Test the origin rule

Two specific historical US customs decisions show exactly how stages can diverge.

- [HQ H298653](https://rulings.cbp.gov/ruling/H298653) treated panels assembled in China from German cells as German in the facts reviewed.
- [HQ H328752](https://rulings.cbp.gov/ruling/H328752) describes records of Chinese wafers entering Cambodia, formation of the cell junction there, and Cambodian cells and panels for the question before it. The [archived references](files.json) preserve text copies of both decisions.

Those decisions establish possible differences between where a wafer originates, where it becomes a cell and where a panel is assembled. They do not establish the origin of any 2025 shipment, the rule under another measure or intentional rerouting. Obtain case-specific determinations before using a code as evidence of a plant's activity.

## How to close the balance

Trace a cohort of serial numbers by production date, cell plant, wafer origin, final assembly, departure, arrival, customs regime, end use and opening and closing inventory. Match wattage and re-exports across those stages. Verify survey coverage and revisions with the reporting plants. Repeat on Laos with identical rules. A matched cohort can shrink, reverse or preserve the discrepancy. Until then classify the unexplained amount as unresolved.

[The saved calculations](stages-result.json) preserve each total, conversion and estimation flag. [SolarPower.us](../../proofs/Studies/SolarPower.lean) checks the two change signs and subtraction. [CheckAdvantage](../../proofs/CheckAdvantage.lean) checks the reported inputs. [Replay](README.md#replay) uses all five archives. No import amount is assigned to any specific US customer's fallback.
