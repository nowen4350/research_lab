# What can a new panel factory actually deliver?

[Study guide](README.md) · [US trade and origin](origin.md) · [Supplier and owner](contracts.md) · [Earlier doubling tests](../trade-stop/doubling.md)

**In 2025, estimated production of solar modules outside mainland China rose by nearly 50 GW. Estimated wafer production there fell by about 5 GW.** More assembly can coincide with a larger upstream requirement. This is a check on how to measure a physical option. There is no identified software intervention here.

## Output in rated gigawatts

The table reports the nameplate wattage of goods produced in a year. It gives neither electrical generation nor electricity consumed. A cell embodies upstream work, so adding the three columns would count the same material at several stages. The final US row is a subset of the outside row.

| Location and year | Wafers | Cells | Modules |
| --- | ---: | ---: | ---: |
| World 2024 | 804 | 753 | 725.900 |
| Mainland China 2024 | 776 | 695.1 | 627.5 |
| Outside 2024 | 28 | 57.9 | 98.400 |
| World 2025 | 742 | 779 | 722.467 |
| Mainland China 2025 | 719.3 | 689 | 574.5 |
| Outside 2025 | 22.7 | 90 | 147.967 |
| US 2024 | — | — | 23 |
| US 2025 | — | — | 42 |

**Source choices.** Count PDF pages from the cover. Use [IEA PVPS Trends 2025, pp. 58–60](https://iea-pvps.org/wp-content/uploads/2025/10/IEA-PVPS_Trends_2025-.pdf#page=58) for 2024 wafers, global cells and US modules. Use [the 2024 China survey, p. 34](https://iea-pvps.org/wp-content/uploads/2025/10/IEA-PVPS-Task-1-NSR-China-2024.pdf#page=34) for cells and modules. For 2025 use [Trends 2026, pp. 47–52](https://iea-pvps.org/wp-content/uploads/2026/09/Trends-In-PV-Applications-2026.pdf#page=47) and the [2025 China survey, pp. 31–33](https://iea-pvps.org/wp-content/uploads/2026/11/IEA-PVPS-NSR-China-2025.pdf#page=31). Take both global module totals from [Table 4.2](https://iea-pvps.org/wp-content/uploads/2026/09/Trends-In-PV-Applications-2026.pdf#page=51). Prefer the more precise national module output to the rounded 575 GW. The two reports share underlying statistics.

[Transcribed inputs](stages.json) retain MW for reproducible subtraction. Digits in residuals do not measure precision. On page 47 the report gives mainland wafer output of 719.3 GW, world output of 742 GW and a share near 96.6%. Division gives 96.94%. Using the printed share alone would leave about 25.2 GW outside, versus 22.7 from the volumes. Both lie below 28. Country boundaries, estimates and revisions can easily matter to small residuals. No error model is fitted.

## Two different shortfalls

**Cells.** Under a fixed one-for-one requirement and no inventory use, outside module output less outside cell output rises from 40.5 to 57.967 GW. The shortfall as a fraction of modules **falls** from 41.16% to 39.18%. There are more watts to find even as each watt of modules is better covered.

Let a module watt require `k` usable cell watts in both years. Let `ΔS` be the change in other usable cell supply, including stock release, in GW. The signed shortfall widens exactly when

`49.567 k > 32.1 + ΔS`.

At fixed other supply the cutoff is `32100/49567 ≈ 0.648`. At one-for-one, 17.467 GW extra would remove the growth. At three quarters, 5.07525 GW would do. Varying the required ratio by year changes the left side to `147.967 k₂ − 98.4 k₁`. Actual imports require a separate measurement.

**Wafers.** For a one-year feasibility calculation let W, C and M be compatible wafer, total cell and module limits. B is a technology that avoids the wafer step but still uses cell and module capacity. Then the greatest jointly matched amount is `min(W+B,C,M)`. A unit of usable outside cell inventory relieves both upstream constraints. A target n within module capacity needs at least `max(0,n−W−B,n−C)` such units. Summing the last two deficits double counts.

For illustration allocate a bypass equal to 2% of global reported module output entirely outside mainland China, rounded down to a whole MW. [Trends 2026 p. 52](https://iea-pvps.org/wp-content/uploads/2026/09/Trends-In-PV-Applications-2026.pdf#page=52) puts 2025 global thin film at approximately 2%. Using that fraction for 2024 and assuming full availability in one region are scenario choices. Thin film is already in the global cell series. Deduct no cell requirement for it.

At reported annual production as the available pool, the matched run is 42.518 GW in 2024 and 37.149 GW in 2025. Relative to 2025 module production that leaves 110.818 GW unmatched in the simplified pool. Doubling only reported cell or module quantities cannot increase the matched run. Doubling wafers would bring it to 59.849 GW. These are counterfactual calculations. World cells less world wafers swing from −51 to +37 GW over the two years. Technology mix, conversions, timing and stocks make a literal closed same-year material balance untenable.

## What doubling could do

Now allow one year at the **end-2025 reported rates**, in GW/year. Assume continuous operation, all resources available and full qualification. Use the same 14.449 GW bypass allowance. Hold the target at 147.967 GW.

| Location | Wafers | Cells | Modules |
| --- | ---: | ---: | ---: |
| World | 1,319 | 1,405 | 1,531.087 |
| Mainland China | 1,271 | 1,214 | 1,089.4 |
| Outside | 48 | 191 | 441.687 |

Even with double the outside wafer rate, the one-year result is **110.449 GW**, short by 37.518. The required total wafer rate is 133.518 GW/year, about **2.78 times** the reported 48. If only whole multiples are available, three suffice in the model. At double the rate, bypass or compatible stocks must cover 51.967 GW in total. Removing all bypass gives 96 GW, raising bypass to 30 gives 126 GW. These are different assumptions from doubling observed annual production.

US module capacity rose from 42.1 to 73 GW/year. The reported end-2025 US cell rate of 20 GW/year would still be 22 GW below producing another 42 GW of panels from domestic cells in a year at parity. Check thin-film coverage, opening stocks, deliveries, new lines and operating rates before inferring actual imports. The [customs check](origin.md) keeps cells and finished products apart. Complementary upstream processes can also share foreign owners and engineering services.

## Proofs and failure tests

[StageShare](../../proofs/ResearchLab/Economics/StageShare.lean) proves `exact_max`, `attain`, `extra_line`, `expand_first`, `missing`, `surplus` and `widens`. [SolarPower](../../proofs/Studies/SolarPower.lean) checks `output`, `deficit`, `carry`, `elasticity`, `fixed_rates`, `double`, `bypass` and `us` in MW with customs observations in W. [Results](stages-result.json) and [replay](README.md#replay) include the public arithmetic, selected page checks and a brute-force small flow comparison. The extraction checks locate passages. A reader still needs to check context, vintage and definition against each table.

This simple maximum assumes divisible lots, uniform quality, no lead time and complete interchangeability. Obtain monthly wafer area, thickness, cell efficiency, rejected lots, nameplate yield, stocks by age, contractual allocations and actual customer approvals. Check [matching under qualification constraints](../../proofs/ResearchLab/Economics/Qualification.lean) before assuming an available unit can serve every order. The binding stage can change even if gross global production is unchanged. A firm with better software could use idle capacity, lower scrap or shorten qualification. The data here estimate none of those effects.
