# Does a Chinese production share imply a Defense cooling dependency?

**There is a documented commercial route and one China-coded equipment award. We cannot join them.** Different tests answer three separate questions. A manufacturer can produce for several brands. Its group can contract with a US group that sells to Defense. And one of the latter's divisions can buy particular parts for an unrelated customer. What would close the gap is product-specific delivery evidence, followed by an estimate of alternatives available in time.

## Follow the supply agreement

1. [CPSC recall 25-320](https://www.cpsc.gov/Recalls/2025/Midea-Recalls-About-1-7-Million-U-and-U-Window-Air-Conditioners-Due-to-Risk-of-Mold-Exposure) identifies GD Midea Air-Conditioning Equipment Co., Ltd. as manufacturer, ten brands and Chinese and Thai production. The [locked crosswalk](models.json) has 42 model strings. Nine of the ten brands carry a different name.
2. [Midea's 2025 report, subsidiary table](https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0424/2026042400678.pdf#page=246) records 73% direct and 7% indirect interests in that company. [The connected transaction section](https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0424/2026042400678.pdf#page=152) describes the other 20% held by Carrier Global through Toshiba Carrier Corporation. The two groups have additional ventures, also acknowledged in [Carrier's annual report](https://s205.q4cdn.com/164393362/files/doc_financials/2025/ar/Annual-Report-2025.pdf#page=21). A minority interest is different from operational control.
3. The September 2024 agreement provides for supply by the Midea group to Carrier Global and associates. It covers HVAC products, compressors, motors, parts and **other** products through December 2026 in the initial term. [The transaction table](https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0424/2026042400678.pdf#page=153) records RMB 5.0 billion in 2025 against a 5.6 billion cap. We use the amount only to establish activity. No physical mix, US allocation, manufacturing company or final buyer follows.
4. The [registry comparison](companies.md#follow-the-corporate-rights) and [reviewed graph](relationships.json) connect Carrier Corporation to Carrier Global. In [the award windows below](purchases.json), the exact normalized parent occurred on eight and six awards, including five and four under Carrier Corporation. **Zero** of those actions had either cooling code. A separate search on the cooling codes found the word Carrier on two awards and one award, all US origin, none mentioning Midea. The word has other meanings. We cannot assign those awards to the company.

Separately the [name screen](companies.json) finds 180 first-applicant matches for the GD name, 124 with HVAC terms. [Midea describes North America as a market for Thai output](https://www.midea.com/sg/news/midea-building-technologies-asia-pacific-partner-conference) and [Thailand's Board of Investment documents local sourcing efforts](https://osos.boi.go.th/article_attach/PR130_2568EN.pdf#page=1). These corroborate capability and efforts to change the sourcing mix. Neither ties a particular factory to a recalled unit or measures local content.

## A failed prediction about hidden brands

[Protocol](cooling-protocol.md) locked at `57a7a40`. In Defense-awarded contracts compare October through March of FY2025 and FY2026. Use distinct awards with positive obligations on actions in PSC 4120. The [query](defense_records.py) runs against 7,019,465 actions in the two August 2026 archives. One award can appear in both periods.

| Observation | FY2025 | FY2026 |
| --- | ---: | ---: |
| Eligible awards, all with descriptions | 108 | 95 |
| With a description of 30 characters or fewer | 63 | 66 |
| Other recall brand adds a qualifying lead | 0 | 0 |
| Complete recalled model token, before or after exclusions | 0 | 0 |
| Coded Chinese origin, US recipient and Defense funding | 0 | 1 |
| Same condition in broader component code 4130 | 6 of 1,006 | 4 of 992 |

The joint prediction **failed** because the other brands added nothing. One excluded Keystone description had Thai origin. Daikin and Trane appeared on two and three award descriptions in the first period. Neither comparison brand produced a qualifying additional lead. Both invented labels stayed absent. These short descriptions offer little power to exclude a component or a maker. The recall concerns a narrow consumer segment.

The exploratory FY2026 China-coded equipment observation contains an air conditioning term. The wider component class includes refrigeration. Across all product and service codes, 1,417 of 1,421 and 1,325 of 1,326 awards with a China-origin action had US recipients on such actions. None had mainland recipients on them. A supplier-country search misses this population almost entirely. [GAO describes limitations of the procurement fields](https://files.gao.gov/reports/GAO-25-107283/index.html). We count codes as filed, without adjudicating origin, authorization, performance, subcontractors or individual contents.

## When use is unavoidable

Consider a common pool of interchangeable units in a single period. There are `a` units on the route, `b` elsewhere and demand `d ≤ a+b`. How many units `x` on that route must a buyer use?

> **max(0, d − b) ≤ x ≤ min(a, d)**. Both endpoints can occur. Use is forced exactly when **d > b**.

[Exposure](../../proofs/ResearchLab/Economics/Exposure.lean) proves feasibility, the interval, attainability, the equivalent two-way table and the exact shortfall after losing the route (`possible`, `interval`, `endpoints`, `necessary`, `joint`, `shortfall`). With 99 of 100 units from one source, a one-unit buyer could use either supplier. A two-unit buyer must take at least one from the dominant source. No random allocation assumption is needed. For two overlapping channels in the same population, their union ranges from the larger count to the capped sum. Forcing exposure for **all** overlaps requires beating even the nested case (`union_range`, `unavoidable`). Never add percentages for equipment, chemicals and ownership across different populations.

US imports in units, HS 841510, from [2018](https://comtradeapi.un.org/public/v1/preview/C/A/HS?period=2018&reporterCode=842&cmdCode=841510,841430,860900&flowCode=M&includeDesc=true), [2022](https://comtradeapi.un.org/public/v1/preview/C/A/HS?period=2022&reporterCode=842&cmdCode=841510,841430,860900&flowCode=M&includeDesc=true) and [2025](https://comtradeapi.un.org/public/v1/preview/C/A/HS?period=2025&reporterCode=842&cmdCode=841510,841430,860900&flowCode=M&includeDesc=true) UN Comtrade extracts. The line covers selected fixed self-contained and split equipment. These are counts across ratings. The [reader](quantities.py) checks 1,241 rows over eight years and three products, annual classifications H5 then H6, descriptions, unit codes, estimation flags and partner sums.

| Year | All units | China | Thailand | China share | Both together |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2018 | 10,696,892 | 10,374,882 | 32,581 | 96.99% | 97.29% |
| 2022 | 10,335,182 | 7,147,812 | 2,743,086 | 69.16% | 95.70% |
| 2025 | 8,590,542 | 2,582,832 | 5,066,235 | 30.07% | 89.04% |

For this **imports-only** pool in 2025 the threshold is 6,007,710 units. Suppose anywhere from zero to every Thai unit shares a second dependency on the first source. The alternatives then run from 941,475 to 6,007,710. Even counting every Thai unit keeps the combined share below China's 2018 share alone. This sensitivity leaves the other countries untouched. [TradeExposure](../../proofs/Studies/TradeExposure.lean) proves `ninety_nine`, `room` and `thailand` via `route_bounds`. We have neither a measured Thai attribution nor a Defense demand in this pool. The alternative count could grow with domestic capacity or shrink with prior commitments, deadlines and specifications. Check the [qualified matching condition](../../proofs/ResearchLab/Economics/Qualification.lean) (`covers_iff`) before treating alternatives as available.

The refrigeration compressor line 841430 is broader still. China accounts for 4,308,503 of 23,694,151 in 2025. We cannot attach these components to the equipment above. For the [container comparison](companies.md#keep-the-contradiction), line 860900 has **missing counts** in 2018–19. The reader preserves the gap.

## Follow the refrigerant, including the blends

[EPA's archived hub](https://www.epa.gov/hfcs/hfc-data-hub-1) and the [current hub](https://www.epa.gov/hfcs/hfc-data-hub) report US imports by **exporting party**. We count each bulk total once in the [2024](https://www.epa.gov/system/files/documents/2025-09/2024_data_hub_dl_all_090525.xlsx) and [2025](https://www.epa.gov/system/files/documents/2026-09/2025-hfc-data-hub.xlsx) workbooks. China's share falls from 57.52% to 27.78%. In 2025 summing the repeated country totals down the 115 lines gives a spurious 404,668.9 metric tonnes. Deduplication gives 49,508.27 tonnes across 23 exporters. Product weight includes other constituents in blends.

The hub displays at most ten products per exporter. For an omitted product use zero to the lesser of the last displayed amount and the residual. Allow the residual half a gram per rounded cell, rounded up to whole grams. Assume complete coverage below ten rows. Divide the lower China numerator by itself plus the other routes' upper bound, and reverse for the upper share. [Exposure](../../proofs/ResearchLab/Economics/Exposure.lean) proves `omitted`, `omitted_range` and `share`. A known maximum count of hidden products could also raise the floor. These are separate bounds for each product. Several products cannot all use the entire residual.

| Product sold in bulk in 2025 | China share of that product's import weight, approximate endpoints |
| --- | ---: |
| HFC-32 alone | 0–0.935% |
| R-454B | 43.826–43.865% |
| R-410A | 0–1.262% |
| HFC-143a alone | 89.954–90.152% |
| R-404A | 68.482–72.846% |

[Recomputed table](quantities.json). `TradeExposure.neat` and `blend` check the first two comparisons in grams. The [separate customs prediction](customs-protocol.md), locked at `80a8ae7`, **stays open**. The four non-world rows of [HS 290342](https://comtradeapi.un.org/public/v1/preview/C/A/HS?period=2025&reporterCode=842&cmdCode=290342&flowCode=M&includeDesc=true) exactly account for 11,518,964 kg. The China row is absent. Our rule requires a reported mass. Even a zero residual cannot replace that row under the rule.

**Which number describes HFC-32?** Neither the first nor the second captures the component across products. [EPA's blend table, PDF page 53](https://www.epa.gov/system/files/documents/2021-09/ria-w-works-cited-for-docket.pdf#page=53) specifies 68.9% by weight for R-454B and 50% for R-410A. Apply ten nominal recipes in [mixtures.py](mixtures.py). Keep unmatched names, including R-507A as distinct from R-507, unresolved.

- China's listed 4,075.4 tonnes of R-454B alone account for **2,807.9506 tonnes** of HFC-32. Other exporters account for at least 19,454.06291673 tonnes across displayed products.
- The chemical worksheet gives 22,426.26728 tonnes for the same year. Subtract both known amounts to leave 164.25376327 tonnes unallocated. Unclassified mixture weights of 979.44541 tonnes for China and 238.2819 elsewhere each exceed this residual. Assigning it anywhere between the two gives **12.52–13.26%** with outward rounding.
- For each of eleven categories let `T` be unexplained chemical mass, `C` and `O` the unclassified bulk capacities. Add between `max(0,T−O)` and `min(C,T)` to the known China amount. The combined chemical residual fits, leaving 44.977 tonnes for other constituents. [Mass balance](mixtures.json) checks this necessary condition. `Exposure.component_range` and `TradeExposure.contained` and `fractions` check the HFC-32 arithmetic in milligrams. These are bounds after relaxing blend compatibility.
- This comparison assumes the two schedules cover the same flows, the nominal fractions apply, and the displayed amounts can be taken at face value. Allow each positive blend fraction for HFC-32 to fall by a percentage point and use only the two resulting known minima. The wider interval is about 12.34–13.88%. Neither calculation tracks where the molecules were made. Commerce's specific determinations on blends from [India](https://www.govinfo.gov/content/pkg/FR-2020-10-01/pdf/2020-21730.pdf#page=1) and [Türkiye](https://www.govinfo.gov/content/pkg/FR-2024-07-11/pdf/2024-15263.pdf#page=1) show why that distinction matters. They confer no finding about the companies or current shipments above.

## Where the 99% claim works and where it breaks

[EPA's preliminary consumptive-use series, tables 29 and 32](https://www.epa.gov/system/files/documents/2026-07/analysis-of-2022-2025-hfc-allocation-program-data-report_0.pdf#page=44) counts a different universe, including chemical content of blends. Use the production and import columns together and the [leading exporters](https://www.epa.gov/system/files/documents/2026-07/analysis-of-2022-2025-hfc-allocation-program-data-report_0.pdf#page=54) on that same basis.

| Chemical | Imports in tonnes | China share of imports | US production in tonnes |
| --- | ---: | ---: | ---: |
| HFC-227ea | 589 | >99% | 1,425 |
| HFC-236fa | 231 | 99% | 0 |
| HFC-143a | 4,408 | 90% | 0 |
| HFC-152a | 3,002 | 99% | 28,910 |

With 227ea, even assigning every imported kilogram to China gives **less than 30%** of imports plus domestic production. `Exposure.dilute` and `TradeExposure.gross` formalize the comparison. With 236fa the import concentration survives this correction. Neither denominator measures use. These chemicals have different uses including fire suppression. Do not transfer the headline to room cooling.

There are also stocks and recovery. For 236fa the hub records 156.853 tonnes of year-end inventory. The [reclamation series](https://www.epa.gov/section608/summary-refrigerant-reclamation-trends) gives 10.72835 tonnes reclaimed in 2025, neat and blended combined. These quantities have no guaranteed allocation, quality or delivery date. Inventory is a point-in-time stock. Do not add it to annual flows as another production source. We use the [worksheet's kilogram fields](https://www.epa.gov/system/files/documents/2026-08/section-608-quantity-of-neat-hfcs-and-hfc-blends-reclaimed-2017-2025.xlsx) and flag four 2024 blend rows with inconsistent displayed pounds and kilograms. No cross-year inference uses them.

## Which part is domestic?

[A protest over Defense purchases of HFCs](pressure.md#a-refrigerant-company-and-an-unresolved-name) makes this distinction concrete. The gas and its cylinder can have different origins. A certification about one leaves the other unresolved. We confirmed a refrigerant supplier and a named US parent. We could not confirm that the group is the subject of a similarly worded foreign designation or that it delivered Chinese gas.

## What is credible leverage?

The evidence supports possible **cost and delay** in a civilian market shared with institutional buyers. A licensing constraint, higher export prices or a switch to a qualified alternative can reduce effective availability or raise the cost of meeting a deadline. The [2025 trade account](https://www.achrnews.com/articles/166001-a2ls-advance-despite-regulatory-uncertainty) describes a cylinder shortage in the service channel even as factories had refrigerant, and restrictions on substitution. A price shock can pass through a reseller with no Chinese parent. Conversely spare stocks, reclamation, local parts, qualified substitutes and longer lead times can reduce exposure. The [magnet comparison](trade.md) tests whether a different licensing episode actually coincided with a physical interruption.

[EPA documents continuing military need for HFCs through at least 2030](https://www.govinfo.gov/content/pkg/FR-2025-08-26/pdf/2025-16357.pdf#page=22). [DOE describes the role of cooling in data centers](https://www.energy.gov/sites/default/files/2022-10/OES%202022-03%20HFC%20Operational%20Impacts.pdf#page=2). Neither supplies an equipment list, a route share or a loss of service. No national inability to cool facilities, dependence at a particular site or willingness to change Taiwan policy follows.

**Next test.** On a civilian, model-matched sample compare committed and delivered quantities, time to fill, qualified second sources, stock already held and actual prices paid. A shortage hypothesis loses force if the same service is filled on time without a premium. A verified factory link would update the corporate graph without resolving that economic test. [Replay and limits](README.md).
