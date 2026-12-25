# Europe absorbed part of the gas shortfall by filling storage more slowly

**Neither LNG prediction survived.** In April–June 2026 the EU reported 106.3 petajoules (PJ) less Qatari LNG than one year earlier. Other suppliers together delivered 69.8 PJ less as well. Yet observed deliveries of all gas inside the EU rose 41.9 PJ. Storage took 164.2 PJ less gas. In late summer the comparison reversed. One unflagged zero changes even the direction of the apparent recovery in imports.

[Protocol](windows-protocol.md) · [Frozen scorer](predictions.py) · [Flows](disruption.json) · [Member audit](gas_quality.json) · [Weather](temperature.json) · [World oil comparison](iran.md)

## Competing uses for the same gas

Subtract 2025 from 2026 for the same months. Positive injection puts gas away for later. Each row compares gross LNG imports with three **different** all-gas series, including piped gas. Never sum the first two columns. April–October includes July, which neither shorter test includes.

| Period, PJ | Gross LNG imports | Net gas imports | Gas put into storage | Observed inland deliveries |
| --- | ---: | ---: | ---: | ---: |
| April–June | −176.0 | −105.7 | −164.2 | +41.9 |
| August–October | −180.8 | −72.8 | +140.8 | −215.6 |
| August–October with Spanish proxy | −115.8 | +23.3 | +146.5 | −125.3 |
| April–October | −496.5 | −278.1 | −123.8 | −171.2 |
| April–October with Spanish proxy | −431.6 | −182.0 | −118.1 | −80.9 |

EU stocks **rose** by 1,880 PJ in April–October in the published balance. A smaller build helped current deliveries at the cost of inventory relative to last year. Closing stocks also reflect lower opening stocks. The observations cannot distinguish forced cuts from conservation, prices, weather or other changes.

In April–June, gains from the US (23.4 PJ), Russia (21.9), Algeria (20.2) and Norway (8.7) did not even cover Nigeria's decline of 101.3 PJ. Qatar is a named partner, never a synonym for the entire disruption. The April–October LNG total includes 383.2 PJ of unspecified partner and 12.0 PJ reported from EU members. Treat the series as member imports. Net all-gas trade uses imports less exports in the balance directly. Qatar's reported flow in this release is zero throughout April–October. The other-source decline over those months is 299.0 PJ, or 234.1 with the Spanish proxy.

The [locked test](windows-lock.json) required positive partial replacement and a later ratio above the earlier one reaching at least 95% of previous-year imports. Raw gross LNG ratios are 88.42% and 86.67%. All 24 cells used in these two tests lack flags. The records were available together. This is a historical test.

## A zero passing the usual checks

We summed all 27 members for 22 months, January 2025 through October 2026. The EU rows reconcile within one GJ for imports and deliveries. That check can still miss a common reporting gap.

- Spain has a single zero in observed deliveries, August 2026. Multiple imports, exports and stocks also show zero. Spain's [CORES bulletin, pp. 37 and 42](https://www.cores.es/sites/default/files/archivos/publicaciones/boletin-est-hidrocarburos-345-agosto-2026.pdf#page=42) instead reports 18,042 GWh of LNG, no Qatari volume, 25,080 GWh of deliveries and a net stock increase of 1,582 GWh. [Enagás, p. 3](https://www.enagas.es/content/dam/enagas/es/ficheros/gestion-tecnica-sistema/energy-data/publicaciones/boletin-estadistico-del-gas/Bolet%C3%ADn%20Estad%C3%ADstico_ago26.pdf#page=3) reports demand of 25,086 GWh. The difference between Spain's July close and September open in Eurostat implies a 5.69354 PJ increase, within 0.00166 PJ of CORES.
- Adding CORES at 3,600 GJ/GWh gives **91.46%** late LNG retention. [August 2025](https://www.cores.es/sites/default/files/archivos/publicaciones/boletin-est-hidrocarburos-333-agosto-2025.pdf) and [September 2026](https://www.cores.es/sites/default/files/archivos/publicaciones/boletin-est-hidrocarburos-346-septiembre-2026.pdf) controls match Eurostat LNG imports to within 0.002 PJ. Export discrepancies reach 1.91 PJ. The proxy for net imports and deliveries therefore deserves less confidence. Preserve the original data alongside it.
- Bulgaria reports zero gas imports in the October 2025 trade table, despite 73.96 PJ in the balance. If none was LNG, the Spanish adjustment improves the late comparison. If all was LNG, the late ratio falls to 86.73%. Omitting Spain and Bulgaria from both years and periods gives 90.22% early and 89.79% late. The direction is unresolved. The 95% prediction fails throughout.

[Studies.EnergyChanges](../../proofs/Studies/EnergyChanges.lean) checks the exact integer GJ thresholds. Holding the early comparison and late denominator fixed, `correction` requires an extra 23.786 PJ for improvement and 112.968 PJ for 95%. With 64.9512 PJ added to the numerator, `reversal_limit` allows at most 46.555 PJ missing in last year's denominator for strict improvement. `unchanged` shows the Spanish addition alone cannot reach the test even if there is an omitted nonnegative amount in the base. These are sensitivity bounds, conditional on the other data. [CheckTradeStop](../../proofs/CheckTradeStop.lean) compares the figures with the saved records.

## Weather can explain part of the movement

The [GECF November report, p. 9](https://www.gecf.org/Portals/0/xBlog/uploads/2026/11/23/GECFMonthlyGasMarketReport-November2026.pdf#page=9) discusses a mild October. Eurostat's [heating degree days](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/nrg_chdd_m?format=TSV&compressed=true) ended in 2025 in this vintage. We tried year-on-year changes in [Copernicus European temperature anomalies](https://climate.copernicus.eu/surface-air-temperature-october-2026) as a proxy for the EU. The [European series](https://climate.copernicus.eu/sites/default/files/2026-11/C3S_Bulletin_temp_202610_Fig4b_timeseries_anomalies_ref1991-2020_Europe_allmonths_DATA.csv) includes countries outside the EU. It misses the location of heating load.

[Exploratory fits](temperature.py) regress monthly changes in PJ through the origin on temperature changes grouping April with October, May with September and June through August together. Starting in 2020, refit on changes since 2014 through the prior year. Predict the next year's observations through 2025. Against a no-change prediction, mean absolute errors went from 135 to 122 PJ for April/October, 70 to 88 PJ for May/September and 39 to 37 PJ in summer (12, 12 and 18 tests). The last fit through 2025 maps August–October weather changes to −116 PJ. Actual change was −216 in the raw data and −125 with Spain. A close match after adjustment is weak evidence given those errors. No weather effect is deducted from the main estimate.

## Reproduction and scope

[Extraction](disruption.py) reads Eurostat EU27_2020, TJ gross calorific value, as integer GJ. Use [imports](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/nrg_ti_gasm?format=TSV&compressed=true) and [exports](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/nrg_te_gasm?format=TSV&compressed=true) by partner, [gas balances](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/nrg_cb_gasm?format=TSV&compressed=true) and [stocks](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/nrg_stk_gasm?format=TSV&compressed=true). G3200 denotes LNG and G3000 all gas. Following the [questionnaire, p. 23](https://ec.europa.eu/eurostat/documents/d/energy/monthly_oil_gas_questionnaire_instructions#page=23), calculated deliveries equal production plus other sources plus net imports less international marine bunkers and both stock changes. Subtract the statistical difference to get observed deliveries. Rounding residuals are at most 4 GJ here. [Member checks](gas_quality.py) preserve both published values and the substitution. Run [the study replay](README.md#replay) and recheck the revision when Spain and Bulgaria appear consistently across tables.
