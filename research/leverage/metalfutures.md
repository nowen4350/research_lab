# Which minerals grow fastest and which steps remain concentrated?

**Lithium grows fastest in all three IEA scenarios. Magnet manufacturing shows a larger geographic mismatch than mining.** On [p.183 of the IEA's 2026 outlook](https://iea.blob.core.windows.net/assets/19c60aa0-ee07-4a20-a138-33c967ac5008/GlobalCriticalMineralsOutlook2026.pdf#page=183), current facilities and planned expansions outside China could cover about half of 2035 demand outside China at the mining stage, a quarter at refining and **well below a fifth** at the magnet stage. The mining comparison also excludes Myanmar. These are alternatives at successive steps. Do not add or multiply those shares. A globally sufficient market can still leave customers with few options if trade stops.

## Physical paths

[IEA Global Critical Minerals Outlook 2026, annex](https://iea.blob.core.windows.net/assets/19c60aa0-ee07-4a20-a138-33c967ac5008/GlobalCriticalMineralsOutlook2026.pdf#page=347), total demand, **thousand tonnes per year**. The middle columns use stated policies (STEPS). The last shows current policies and high demand. These paths have no assigned probabilities. Growth compounds from 2025 to 2040. Source pages are PDF pages. IEA data used under CC BY 4.0, selected and transformed by Research Lab.

| Material | Page | 2025 | 2030 | 2040 | Annual growth | 2040 other paths |
|---|---:|---:|---:|---:|---:|---:|
| Refined copper | 347 | 27,775 | 31,370 | 34,984 | 1.55% | 33,580–35,719 |
| Lithium content | 350 | 275 | 476 | 932 | 8.48% | 748–1,227 |
| Nickel | 353 | 3,532 | 4,464 | 5,832 | 3.40% | 5,361–6,523 |
| Cobalt | 356 | 259 | 305 | 343 | 1.89% | 306–385 |
| Natural and synthetic graphite | 359 | 5,779 | 8,650 | 10,947 | 4.35% | 9,529–13,254 |
| Nd, Pr, Dy and Tb | 362 | 93 | 116 | 140 | 2.76% | 131–160 |

The last row includes neodymium, praseodymium, dysprosium and terbium only. The graphite series combines raw natural and synthetic demand. Avoid substituting lithium carbonate equivalent, rare earth oxides or finished magnets. Each [saved row](metalfutures.json) lists 2021 and 2025, then 2030/40/50 for current policies, stated policies and high demand in order.

The [IEA project balance](https://iea.blob.core.windows.net/assets/19c60aa0-ee07-4a20-a138-33c967ac5008/GlobalCriticalMineralsOutlook2026.pdf#page=135) puts the 2035 copper gap at around 25% of primary requirements. It accounts for secondary material and refining losses. Announced projects may change and prices can induce substitution. A separate projection on [p.182](https://iea.blob.core.windows.net/assets/19c60aa0-ee07-4a20-a138-33c967ac5008/GlobalCriticalMineralsOutlook2026.pdf#page=182) puts China's global share in 2035 at 55% of magnet rare earth mining and 73% of refining in the base case. These have different denominators from the coverage figures above.

## Compare independent projections

[S&P Global, January 2026, Figure 3](https://www.spglobal.com/content/dam/spglobal/global-assets/en/special-reports/copper-in-the-age-of-ai/Copper%20in%20the%20Age%20of%20AI_Full%20Report_January%202026.pdf#page=20) projects world copper demand from 28.4 to 42.3 million tonnes, 2.69% annually over 2025–40. China's contribution of 4.8 million tonnes is about 35% of that growth. This path exceeds even the IEA high-demand endpoint. The IEA specifically excludes direct scrap use. We lack a verified reconciliation of scopes, vintages, technology and substitution. Keep separate scenarios. A pooled average or a confidence interval across these sources would be misleading. Compare with the lab's [mine and delivery studies](../material-pressure/) before interpreting any total as local availability.

The [World Bank October 2026 forecasts](https://thedocs.worldbank.org/en/doc/2ac43f46629cf90c2ea5b8929a343593-0050012026/commodity-markets-outlook-october-2026) are annual price levels. These are **nominal USD**, deliberately kept outside the physical comparison. The first column includes a forecast for the remainder of 2026. There is no matched four-element magnet price in this table.

| Commodity | Unit | 2026f | 2027f | 2028f |
|---|---|---:|---:|---:|
| Aluminum | tonne | 3,250 | 3,100 | 3,000 |
| Copper | tonne | 13,200 | 13,000 | 12,500 |
| Nickel | tonne | 17,200 | 17,250 | 17,500 |
| Gold | troy ounce | 4,600 | 4,250 | 4,000 |
| Silver | troy ounce | 70 | 62 | 58 |
| Platinum | troy ounce | 1,950 | 1,750 | 1,610 |

Score the 2027–28 forecasts against the same World Bank annual series after each year, with absolute log error against holding the issuer's 2026 forecast flat. For quantities, record the next reported 2030 total on the same material basis and separately score changes in the scenarios. Copper prices can fall over two years while demand grows over fifteen. To test leverage, track commissioning and qualified output at the most constrained stage plus inventories, trading partners and contract priority. The scenarios alone imply no conflict probability.

## Replay

`just verify-metalfutures` recomputes the [metrics](metalfutures.json) and runs [tests](test_metalfutures.py). `just verify-metalfutures-data .local` checks [two archived files](metalfutures-files.json) in `.local/metalfutures/v1/` and verifies 66 demand entries against the space-grouped text on six pages. It reads 30 prices with units from rows 82–88 and 91–93, columns K–M of [the forecast workbook](https://thedocs.worldbank.org/en/doc/2ac43f46629cf90c2ea5b8929a343593-0050012026/related/CMO-October-2026-Forecasts.xlsx). [Calculation](metalfutures.py). The S&P PDF returned HTTP 403 on archival download. Its figures are a manual transcription from the public viewer. Replay checks the arithmetic only for that source.

27 December 2026, `lab-papers --json search '"rare earths" "forecast"' --scope abstract --source both --order newest --limit 5`, no date limit. PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69` returned [PMID 26818182](https://pubmed.ncbi.nlm.nih.gov/26818182/) only. Neither database supplies the new institutional tables. This comparison is a targeted synthesis with one matched metal by name across volume projections. Neither the World Bank nor S&P independently replicates the rare earth path.

[Release race-v1](../../releases/race-v1.json) pins the code and inputs. Run `just replay race-v1 metalfutures`, `just replay race-v1 metalfutures-data` and `just replay race-v1 knowledge`.
