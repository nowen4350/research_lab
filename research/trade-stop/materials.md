# What would another million air conditioners consume?

**The tight constraint depends on which purchases share a supplier.** Two reference designs can each meet one of two illustrative material budgets. No mix can fill the million-unit order. The exact best mix supplies 998,700. Count the wire inside the electronics against the same copper budget and the limit falls to 888,911. Neither number is an estimate of actual industrial capacity.

[Calculations](molecules.json) · [Input definitions](molecules.py) · [Lean applications](../../proofs/Studies/CoolingMix.lean) · [Capacity](doubling.md) · [Refrigerant accounts](refrigerants.json)

## The bills and their boundaries

Use the German Environment Agency's [reference designs, Tables 21–23](https://www.umweltbundesamt.de/system/files/medien/1410/publikationen/2018-03-15_texte_22-2018_blue-angel-airconditions.pdf#page=69) and [initial charges, Table 29](https://www.umweltbundesamt.de/system/files/medien/1410/publikationen/2018-03-15_texte_22-2018_blue-angel-airconditions.pdf#page=71). These are engineering scenarios from a life-cycle assessment. They do not identify current US products, imply legal substitutability or guarantee the same service.

| Per appliance | A | B |
| --- | ---: | ---: |
| Compressor, kg | 6.70 | 13.80 |
| Steel components, kg | 12.48 | 7.23 |
| Aluminium components, kg | 3.30 | 3.34 |
| Copper components, kg | 6.07 | 6.79 |
| Electronics, kg | 1.34 | 1.48 |
| Of which wiring, kg | 0.94 | 1.03 |
| Initial refrigerant | 1.10 kg R410A | 0.55 kg R290 |
| Manufacturing electricity, kWh | 35.7 | 40.1 |

Use the published lines for plastics and rubber too. The listed component total differs from the stated weight by +260 g for A and −60 g for B. Leave these discrepancies visible. Electronics includes its own wire, boards and capacitors. The compressor is an assembly. Its internal materials have no additional mass entry here. A separate [European Commission reference, Table 136](https://eplca.jrc.ec.europa.eu/uploads/Consumer_BoP_appliances.pdf#page=213) reports 44.785 kg of product including refrigerant and 11.76 kg of combined copper and aluminium. A combined line cannot determine either metal independently. Do not blend the two references into a single bill.

## Feasibility of the additional order

Suppose an existing million-unit line receives an order for another million and only the extra orders face budgets of **6,400 tonnes of copper components** and **10,000 tonnes of steel components**. Treat both products as acceptable. Let a and b be nonnegative whole units. Assume all other inputs, labor, approvals, time and line capacity are available for this exercise.

- With a + b = 1,000,000 the copper bill 6,070a + 6,790b grams requires a ≥ 541,667. Steel at 12,480a + 7,230b grams requires a ≤ 527,619. It would be a mistake to approve the order on two separate feasible mixes.
- [Studies.CoolingMix](../../proofs/Studies/CoolingMix.lean) proves `single`, `best` and `attainable`. At the optimum of 998,700 total machines any A count from 529,407 through 529,409 works. Theorems `extra_copper` and `extra_steel` give the exact minimum **if only one budget can rise**. Another 10.114320 tonnes of copper or 73.751750 tonnes of steel suffices. The precision describes integer arithmetic. Raising both limits by only 0.2% permits 1,000,697 units. The sign of the shortfall is fragile.
- If the same source must also supply 10%, 50% or all of the listed wire mass as copper, the maxima are 986,277, 940,016 and 888,911. This changes the copper constraint while leaving total mass intact. Under the last assumption, `common_budget` and `wire_witness` prove the optimum and the A range of 680,598–680,604. The wiring split is itself an assumption in the source. Replace it with actual conductor content, inventory rights and yields before using this comparison in procurement.

[The interval solver](molecules.py) intersects integer ranges and searches for the greatest total. Tests compare against complete enumeration for 250 generated examples, including invalid unbounded cases. [CheckTradeStop](../../proofs/CheckTradeStop.lean) reads the bills, budgets and optima. The [study replay](README.md#replay) separately checks the computations and cited tables.

### A different shared pool

[The window and rooftop rulings](chains.md#tests-on-customs-rulings) pose a separate hypothetical. Suppose w window units each require a Chinese compressor, t rooftop units each accept either two Korean compressors or one Korean and one Chinese, and c and k units of those respective origins are actually available and interchangeable within their country pools. Doubling those orders requires and suffices for 2w ≤ c, 2t ≤ k and 2(w + 2t) ≤ c + k. With zero Chinese supply only the all-Korean rooftop alternative survives and needs two per unit.

[Combinations](../../proofs/ResearchLab/Economics/Combinations.lean) and `required`, `stopped`, `doubled` in the [application](../../proofs/Studies/CoolingMix.lean) prove the count conditions. Interchangeable compressors across these very different machines are an optimistic relaxation. Models, pressure classes and vendor qualifications can invalidate sufficiency in practice. No country quantity was assigned to either model.

## From molecules to upstream inputs

For the aluminium line, use ideal atom balances for [calcination, p. 98](https://iea.blob.core.windows.net/assets/cd1eac26-6a3e-415a-94fd-3afda4d4ac42/IEA-The-resilience-of-coal-based-industries-in-the-transition-to-net-zero-March2023.pdf#page=98) and the [carbon-anode accounting reaction, p. 49](https://ghgprotocol.org/sites/default/files/ghgp/aluminium_1.pdf#page=49). Use [CIAAW abridged weights](https://ciaaw.org/abridged-atomic-weights.htm) as fixed milligrams per mole. The equations conserve atoms. They do not give plant yields, operating conditions, capacity or actual emissions.

```text
2 Al(OH)₃       → Al₂O₃ + 3 H₂O
2 Al₂O₃ + 3 C   → 4 Al + 3 CO₂
4 Al(OH)₃ + 3 C → 4 Al + 6 H₂O + 3 CO₂
```

For one million A units, **3,300 tonnes of aluminium** would require at least 6,235.107 tonnes of alumina, rounded to the nearest kilogram, if all metal comes through this primary route. [MaterialBalance](../../proofs/ResearchLab/Economics/MaterialBalance.lean) permits scaling and cancellation of the shared intermediate. The application proves `calcination`, `electrolysis`, `combined` and the gram inequality `feed`. At the [2015 global smelting reference, footnote 825](https://www.usitc.gov/publications/332/pub4703.pdf#page=333) of 14,829 kWh per tonne that is 48.94 GWh for smelting alone. At half primary sourcing and 90% retention the primary input falls to 1,833.33 tonnes and that electricity term to 27.19 GWh. The separate factory estimate is 35.7 GWh. Neither number is peak load. Recycled input, energy at other stages, scrap and transport remain outside these two terms.

### What the blend conceals

Use molecular formulae from NIST for [R32, CH₂F₂](https://webbook.nist.gov/cgi/cbook.cgi?ID=C75105&Units=SI), [R125, C₂HF₅](https://webbook.nist.gov/cgi/cbook.cgi?ID=C354336&Units=SI), [R1234yf, C₃H₂F₄](https://webbook.nist.gov/cgi/cbook.cgi?ID=C754121&Units=SI) and [R290, C₃H₈](https://webbook.nist.gov/cgi/cbook.cgi?ID=C74986&Units=SI). The [EPA compositions, p. 53](https://www.epa.gov/system/files/documents/2021-09/ria-w-works-cited-for-docket.pdf#page=53) are by mass. Equal masses of R32 and R125 in R410A imply 69.76% R32 by mole. R454B is 68.9% R32 and 31.1% R1234yf by mass. A million A charges imply 550 tonnes each of R32 and R125. This is inventory accounting. The gases are not assumed interchangeable in installed equipment.

Rebuilding the [prior blend calculation](../leverage/cooling.md#follow-the-refrigerant-including-the-blends) on the [EPA 2025 data](https://www.epa.gov/hfcs/hfc-data-hub) gives the following distinction. The China exporting-party share is at most 0.935% on the standalone R32 product line. Across all imports containing the chemical it is bounded at **12.52–13.25%**, or 2,808–2,972 tonnes, under the nominal compositions and unresolved residual allocation. The supplier of the finished blend need not be the synthesizer of its components.

The [workbook's year-end inventory](https://www.epa.gov/system/files/documents/2026-09/2025-hfc-data-hub.xlsx) for HFC-32 is 29,652.6 tonnes. Covering a year of that loss would require 9.47–10.02% of reported inventory to be immediately free, compatible and available on time, with no new competing claims. At 5% usable the gap is 1,325–1,490 tonnes. At 10% it is zero to 6.94 tonnes. For HFC-125 the analogous gross requirement is 0.84–1.38% of inventory. The [rebuild](refrigerants.py) keeps [reclamation](https://www.epa.gov/system/files/documents/2026-08/section-608-quantity-of-neat-hfcs-and-hfc-blends-reclaimed-2017-2025.xlsx) and existing production separate. Neither is automatically spare. The decisive measurement is the uncommitted quantity in the right form at the needed date.
