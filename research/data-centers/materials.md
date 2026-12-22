# What goes into a data center?

## The annual construction flow

[S&P Global's 2025 scenario, slide 28](https://www.spglobal.com/content/dam/spglobal/s1/en/documents/general/investor-client-council-h1-2025-presentation-slides.pdf#page=28) puts 2026 material demand from data center growth at roughly **26 million metric tonnes of concrete, 6.5 million of steel and 1.4 million of copper**. These are modeled annual amounts for industry growth. The slide assumes steel-based facilities and shows an upper range for the building shell. The figures are useful for scale, with no measured 2026 total in that publication. Concrete includes aggregates and water. The figure is for concrete as a product, so counting its mass again as cement would overstate cement demand.

For scale, the copper number is 4.8% of [2025 world refinery output of 29 Mt](../production-graph/robotics.md). This compares different years. Finished copper demand is supplied in part by recycling. The ratio is neither spare capacity nor the share that has to come from new mines.

[S&P Global's January 2026 study, pp. 45–48](https://www.spglobal.com/content/dam/spglobal/global-assets/en/special-reports/copper-in-the-age-of-ai/Copper%20in%20the%20Age%20of%20AI_Full%20Report_January%202026.pdf#page=45) puts typical non-crypto data centers at 30–40 metric tonnes of copper per installed MW. For 100 MW on the same basis that is 3,000–4,000 t. The study's scenarios vary with redundancy, cabling, cooling and power distribution. Its broad series includes crypto and projects 1.1 Mt in 2025 growing to 2.5 Mt in 2040. Treat this as another estimate from the same research group. Do not add it to the 2025 scenario, or add separate power infrastructure estimates without reconciling their boundaries.

## Two buildings

| Record | IT capacity | Steel | Concrete | Other recorded inputs |
|---|---:|---:|---:|---|
| [TeraWulf CB-4, December 2026](https://investors.terawulf.com/news-events/press-releases/detail/151/terawulf-delivers-168-mw-ai-data-center-at-lake-mariner-increasing-average-annual-run-rate-lease-revenue-to-approximately-500-million) | 168 MW across four halls | Over 6,100 tons as reported | Nearly 25,000 yd³ | About 870 miles of cabling and 122 miles of conduit |
| [Data4 life-cycle inventory, p. 10](https://www.data4group.com/wp-content/uploads/2026/01/Data4-English_LIVRE-BLANC-ACV_LONG_FINAL.pdf#page=10) | 5 MW, operating scenario at 70% | 500 metric tonnes | 5,200 m³ | 30,268 m wiring, 23 chillers, 2,800 kg batteries, four diesel generators |

TeraWulf describes installed quantities. Data4 describes the scope of a life-cycle study. For CB-4, interpreting the US release's unspecified tons as short tons gives a lower bound of about 5,534 metric tonnes of steel. Interpreting them as metric tonnes would give over 6,100. One cubic yard is 0.76455 m³.

For comparison per 100 MW of IT capacity, the CB-4 figures are about 11,400 m³ concrete and over 3,290 metric tonnes steel (short-ton assumption). Data4 scales to 104,000 m³ and 10,000 t. A roughly ninefold difference in concrete intensity is enough to reject a universal conversion based on these cases. The two inventories have different scope and design. Neither gives the copper content of all cables. Measuring it would require the conductor material, cross-section, count and length by cable type, plus busbars, cooling and power equipment.

## From equipment to the electricity meter

[NVIDIA's DGX GB rack guide](https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html) gives 18 compute trays with four GPUs and two CPUs each, nine NVLink switch trays, two management switches and about 120 kW per rack. The power shelves are redundant. Summing the nameplates of 48 power supplies would overstate typical rack demand.

Take **100 MW of IT capacity**. Allocate 85% to reference racks and reserve the rest for other IT. At 120 kW each, 708 whole racks fit, holding 50,976 GPUs. For a scale check, [Oracle's disclosure](https://www.fool.com/earnings/call-transcripts/2026/12/15/oracle-orcl-q2-2027-earnings-call-transcript/) works out to about 54,700 GB200s per 100 MW IT. We do not know the exact rack design, headroom or simultaneous draw behind that ratio.

Assume power usage effectiveness (total facility energy divided by IT energy) is 1.20 and average IT draw is 70% of rated IT load. This gives 84 MW at the meter on average, **0.736 TWh per year**. At continuous full IT draw that rises to 120 MW, or 1.051 TWh. Average IT draw includes idle equipment. It is different from GPU utilization. Changing cooling efficiency changes the facility draw without changing the number of devices.

Try another scenario and trace the equipment through the [production graph](../production-graph/).

```sh
uv run --locked --offline python research/data-centers/buildout.py size 100 --share 0.85 --pue 1.2 --load 0.7
PYTHONPATH=. uv run --locked --offline python research/production-graph/product_graph.py 'design:DGX GB200 NVL72' --centers --hops 2
PYTHONPATH=. uv run --locked --offline python research/production-graph/product_graph.py material:copper --reverse --centers --kit --hops 3
```

The [32 links](components.json) include the reference rack, the [Chennai B200 and Axe B300 deployments](projects.md), both construction examples and generic electricity and copper dependencies. The existing graph roll-up multiplies counted requirements only. A copper backplane belongs on the graph without an invented mass. A reference design never identifies the supplier to a particular campus. [Tests](test_buildout.py) reconcile graph counts with the extracted design and the published deployment counts. The Chennai cluster also needs 1,024 compute network interfaces and 256 BlueField-3 management devices according to the [operator’s design](https://www.e2enetworks.com/blog/nvidia-b200-cluster-validation-benchmarks). See [inputs](build-inputs.json), [manual references](references.json) and [outputs](build-results.json).

## What operators consumed

| Worldwide disclosures | 2024 electricity | 2025 electricity | Change | 2025 water withdrawal | 2025 water consumption |
|---|---:|---:|---:|---:|---:|
| [Google, pp. 93–96](https://sustainability.google/files/google-2026-environmental-report.pdf#page=93) | 30.64 TWh | 42.42 TWh | +38.4% | 13.562 bn gal | 10.523 bn gal |
| [Meta, pp. 74–76](https://sustainability.atmeta.com/wp-content/uploads/2026/08/Meta-2026-Sustainability-Report.pdf#page=74) | 18.06 TWh | 24.52 TWh | +35.8% | 1.145 bn gal | 0.753 bn gal |

These are reported data center categories using each company's 2026 report for both years. They cover more than AI. Both can include estimates and leased facilities. Reporting boundaries for electricity and water may differ. Water withdrawal includes water later discharged, so adding the two water columns would double count. The comparison does not support ranking the companies' cooling efficiency.

The two electricity series rose **18.24 TWh** in one year, reaching 66.94 TWh together. In Meta's table, all 18 named campuses reporting electricity in both years increased consumption. Those continuing rows explain 64.0% of the net change, leased facilities 29.3%, other related facilities 5.9% and two newly reporting rows 0.8%. We use a dash as missing and give newly reported rows zero prior contribution only for this reconciliation. Annual discrepancies are at most 2 MWh in the five years. Expanding an existing campus and running it harder are indistinguishable here.

For a separate national meter check, [Ireland's statistics office](https://www.cso.ie/en/releasesandpublications/ep/p-dcmec/datacentresmeteredelectricityconsumption2025/keyfindings/) measured 6,973 GWh in 2024 and 7,663 in 2025. That was 23.2% of 2025 metered electricity and 63.7% of the year's net metered increase. The national total overlaps some operators. Do not add these rows to get a world total.

See the [operator calculation](operators.py), [aggregates](operator-results.json) and [replay](README.md#replay).
