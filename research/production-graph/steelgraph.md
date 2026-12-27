# Who could add more crude steel?

**China adds more tonnes at equal positive adoption. The proportional result depends on the process.** A 1% gain confined to electric steelmaking raises total US output by 0.718% and Chinese output by 0.102% at full take-up. If the US realizes the full gain and China realizes half, the US adds **58,209 more tonnes** in one year. Emissions alone cannot tell us where this is feasible.

## A test that can reverse the ordering

Compare 2024 crude steel made in each territory, in millions of metric tonnes (Mt). The [earlier study](../domestic-output/physical.md) used USGS totals. [World Steel in Figures 2025](https://worldsteel.org/data/world-steel-in-figures/world-steel-in-figures-2025/) gives both quantity and process. Both rows carry an estimate flag. Use printed electric shares directly. China's rounded shares sum to 100.1%. Taiwan is separate.

| Territory | Crude Mt | Oxygen / electric | Extra tonnes, all routes | Extra tonnes, electric only |
|---|---:|---:|---:|---:|
| US | 79.5 | 28.2% / 71.8% | 795,000 | 570,810 |
| China | 1,005.1 | 89.9% / 10.2% | 10,051,000 | 1,025,202 |

Suppose nearly free software integration raises usable capacity by 1% at adopting mills. Let **a** be the adopted fraction of eligible tonnes times the fraction of the increment realized. For baseline tonnes Q and eligible share s, annual gain is **0.01 Q s a**, or **s a percent** of national output. Full realization needs maintained utilization, qualified orders, feed, power, casting and downstream space, with running costs covered and no displacement. A binding quota can give zero. Neither adoption nor slack is observed.

- **All routes.** For the US to add more tonnes its effective adoption must exceed China's by a factor of 12.643. At full US adoption China must fall below 7.91%. For proportional growth the higher effective adoption wins.
- **Electric only.** Suppose only electric furnace charge scheduling improves. The US needs over 1.796 times China's effective adoption to win in tonnes. China needs over 7.039 times the US rate to win proportionally. At full US and half Chinese adoption, the gains are 570,810 and 512,601 tonnes. Allowing ±0.05 Mt and ±0.05 percentage points on printed shares leaves a US lead of 54,914–61,504 t. This covers rounding alone. The same adoption pair across all routes favors China by 4,230,500 tonnes.

## Can the plants reproduce the filings?

We selected one issuer per country with reported tonnes and identifiable works for an exploratory bound. Can we rule out zero allocation error even after matching national totals? There was no prospective holdout.

| 2024 comparison | US | China |
|---|---:|---:|
| Climate TRACE asset IDs / positive output / distinct points | 75 / 70 / 75 | 409 / 361 / 408 |
| Modeled steel Mt / fraction of national total | 79.452 / 99.94% | 871.013 / 86.66% |
| Modeled CO₂ Mt / tonnes CO₂ per tonne steel | 43.583 / 0.549 | 1,458.237 / 1.674 |
| Domestic issuer steel Mt / fraction of national total | 10.707 / 13.47% | 53.210 / 5.29% |
| Matched model Mt before / after national scaling | 12.005 / 12.012 | 44.277 / 51.093 |
| **Minimum tonnes reassigned after scaling** | **2,017,994** | **1,867,209** |

[US Steel, PDF pp. 14–15, 24–25, 126](https://www.ussteel.com/documents/40705/12209565/FINAL%2BUSS_2024%2BAnnual%2BReport_with10K_%28no%2Bexhibits%29.pdf/113ee2e8-e195-469e-25dd-4406df13824e?download=true&t=1768301041262&version=1.0#page=126) gives six domestic rows in its unaudited operating summary. Convert net tons at 0.90718474 t each and reconcile to worldwide production less Slovakia. Match Mon Valley to Edgar Thomson, Tubular to Fairfield and Mini Mill to Big River. Its second mill started in Q4 and may be missing from the single model record. Excluding this match still forces **1,343,905 t** of reassignment. Treat the two idle steelmaking rows as zero. Granite City still processed slabs. The model assigns it 743,199 t of raw steel. The six absolute gaps total 2.739 Mt before scaling, against a net excess of 1.299 Mt.

[Baoshan Iron & Steel, PDF pp. 5 and 21](https://dataclouds.cninfo.com.cn/shgonggao/2025/2025-04-26/6f27dbe121e511f0921ffa163e957f7a.pdf#page=21) reports 53.21 Mt of steel against 54.73 Mt capacity. Match Baoshan, Qingshan (Wuhan), Dongshan (Zhanjiang) and Meishan jointly. Allow their output to differ from the issuer total.

The four-base disclosures on [p. 40](https://static.cninfo.com.cn/finalpage/2025-04-26/1223329096.PDF#page=40) and [p. 80](https://static.cninfo.com.cn/finalpage/2025-04-26/1223329096.PDF#page=80) give 106.22 Mt CO₂e at 2.00 t per tonne crude steel. Direct emissions differ (106.35 vs 106.34), and adding reported indirect emissions (−0.14) gives 106.21 or 106.20. Enclose all three totals, allowing ±0.005 per printed number. Dividing by the intensity extremes recovers **52.962–53.246 Mt** outward-rounded. This checks the denominator already used in reporting. Using only the printed total raises the floor to 1,879,678 t.

**Bound.** Scale [modeled tonnes](steelgraph.json) by national output divided by summed asset output, leaving missing plants at zero. Sum positive excesses of each disjoint group's lowest scaled value over its highest reported value. Repeat for shortfalls with opposite endpoints. At least the larger sum must move because excess equals shortfall including the rest of the country. Absolute error is at least twice that amount. Allow ±0.05 Mt nationally and ±500 net tons per active US row. Floors assume the matches, common boundaries, ordinary rounding and whole-tonne model inputs.

## Which evidence is independent?

**The asset sums give China 33.46 times US CO₂ but 10.96 times steel.** [Climate TRACE's steel method, pp. 4–15 and 29](https://raw.githubusercontent.com/climatetracecoalition/emissions-methodology/main/Sector-Methodologies/1-Sectors/manufacturing/iron-and-steel-manufacturing/IronandSteelProductionEmissions-ManufacturingandIndustrialProcessesSector-v5.11.0.pdf#page=11) starts with Global Energy Monitor's inventory (over 0.5 Mt capacity). Satellite heat informs some blast furnaces and direct reduction units. Electric furnaces can receive national utilization rates. Calibration uses national or Chinese provincial production. The separate national series also uses worldsteel. API rows lack exact method versions.

Modeled activity times its factor reproduces CO₂ for all 431 positive rows. The other 53 assign zero. Pure blast furnace/basic oxygen rows imply 1.40 US versus 1.90 Chinese t CO₂/t, pure electric arc rows 0.209 versus 0.301. Mixed sites stay separate. Inverting the factor returns the model input. A national match cannot validate plant allocation or count missing mills.

- The [US EPA GHGRP 2023 workbook](https://www.epa.gov/system/files/other-files/2024-10/2023_data_summary_spreadsheets.zip) paired with same-year issuer production gives 0.142–2.133 t non-biogenic CO₂/t across five reporting facilities. Facility boundaries vary, including coke and power. The method checked US factors against some of these same reports. [US Steel, pp. 117–118](https://www.ussteel.com/documents/d/home/uss_2024-sustainability-report_final#page=118) reports 2024 Scope 1 intensities of 1.68 integrated, 0.20 mini mill and 0.37 tubular in t CO₂e/t. Corporate 22.83 Mt includes overseas operations.
- Baoshan's annual report pp. 59–60 gives 18,094.7 t actual NOₓ across four bases. Switching from modeled steel shares to NOₓ shares moves 12.68% of the allocation (half the sum of absolute share gaps). Reconciliation requires a 2.20-fold spread in NOₓ per modeled tonne. Controls and process mix can explain different rates. These inventories and operating reports are separate disclosures, with no assurance of independent metering.

## Where does ownership change the count?

In the [US](https://api.climatetrace.org/v6/assets?countries=USA&subsectors=iron-and-steel&year=2024&limit=1000&gas=co2) and [Chinese](https://api.climatetrace.org/v6/assets?countries=CHN&subsectors=iron-and-steel&year=2024&limit=1000&gas=co2) snapshots, 73 and 410 links reach 31 and 403 owner IDs. Two US assets lack owners (1.044 Mt). One Chinese asset has two IDs (1.053 Mt). Count each asset once. All positive coordinates are distinct. Ownership dates and ultimate beneficiaries remain uncertain.

The six US matches span two owner IDs. Slovakia accounts for 3.476 Mt, **24.51% of US Steel's worldwide output**, outside the US count. The four Chinese matches span four IDs. Applying Baoshan's year-end stakes of 100%, 100%, 90% and 77.04% in the order above gives 41.840 Mt of modeled equity exposure versus 44.277 Mt geographically. China Baowu held 63.10% directly and indirectly in Baoshan (annual report pp. 131, 226–227). These weights cannot allocate national gains or income.

## Replay

Run from the repository root. The [ledger](steelgraph-files.json) records local paper searches, URLs, digests and the [API projection](steelgraph.py). Route arrays give assets, positive assets, steel tonnes and CO₂ tonnes. Private replay needs exactly nine files under `.local/steelgraph/v1`. It re-extracts the tables and checks site IDs, units, owners and totals offline.

```sh
python research/production-graph/steelgraph.py
uv run --locked --offline python research/production-graph/steelgraph.py --root .local
uv run --locked --offline python -m pytest -q research/production-graph/test_steelgraph.py
```

**Next test.** Freeze eligible furnaces, offers and deployment dates before managers choose sites. Collect independently weighed accepted tonnes, paid energy, scrap, downtime, orders and displaced output for adopters and non-adopters over the next year. Compare randomized rollout order within route and country. Test whether selecting only mills with spare power changes either ordering.

[Release steelgraph-v1](../../releases/steelgraph-v1.json) pins this calculation. Run `just replay steelgraph-v1 steelgraph`, `just replay steelgraph-v1 steelgraph-data` and `just replay steelgraph-v1 knowledge` with the pinned environment and inputs.
