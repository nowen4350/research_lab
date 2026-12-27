# What does saving a developer hour do to food inputs?

For one person on an average US day in 2025, **5.54 oz of wheat flour disappearance** corresponds to 7.23 oz of wheat and 6.16 ft² of harvested land at US yield. If AI saves a coding hour while meals, waste and restocking stay the same, **the household saves zero wheat**. The developer still eats lunch.

| Basis | Flour proxy (oz) | Wheat (oz) | Harvest equivalent (ft²) |
|---|---:|---:|---:|
| One person-day | 5.539 | 7.227 | 6.156 |
| Split that day over 8 work hours, per hour | 0.692 | 0.903 | 0.770 |
| Split the same day over 7, per hour | 0.791 | 1.032 | 0.879 |

## What changes after the hour

Suppose the same code passes review in seven hours. Going home early raises the allocation per remaining hour. Redeploying the developer to review another change keeps the eight-hour split. Neither allocation is a purchase by the employer.

The US series covers residents of **all ages** plus Armed Forces overseas. It cannot tell us a developer's intake or the difference in calories burned between coding and the replacement activity. Even the sign of that difference is open.

A large spending change could reflect prices, restaurant service or a different basket. Check quantities by product, waste and stocks before and after redeployment. An order filled from stock need not change milling. If mills actually produce **one extra pound of flour** at the 2025 US mix, the gross input is 1.300 lb of wheat, equivalent to 17.72 ft².

## From flour to a harvested acre

The [USDA ERS Wheat Data workbook, December 10, 2026](https://www.ers.usda.gov/media/5706/wheat-data-all-years.xlsx?v=45217) provides two balances for the same population. Use 2025 because the 2026 flour series was incomplete.

1. **Flour.** Production plus imports less exports gives 432.023 million hundredweight. Divide by 341.890 million people and multiply by 100 for **126.36 lb per person-year**. Table29 row 39 and notes 2–4 include semolina and count traded pasta, bulgur and couscous at product weight. Disappearance includes subsequent waste.
2. **Grain.** Table14 rows 430–441 span January–December across two marketing years. In million grain-equivalent bushels, 907.207 ground + 49.695 food imports − 17.486 food exports = **939.416**, or **2.748 bu per person-year**. This excludes 24 million nonmilled bushels. Charge gross grain once, with no separate allocation to millfeed.
3. **Land.** Divide by 53.2649 bu per harvested acre (Table01 row 162, all wheat, June 2025–May 2026) for **0.05159 acre per person-year**. Divide annual quantities by 365 for the day. One US yield across origins and harvests gives an equivalent area. Actual planting response remains unknown.

**Why use two balances?** US mills made 418.590 million hundredweight at 76.90% extraction (Table28 row 40). Applying that domestic ratio to all disappearance gives 936.32 million bushels, **0.33% below** the 939.42 million used here. Table14 converts traded products to grain directly.

[ERS conversion factors and food use](https://www.ers.usda.gov/data-products/wheat-data/documentation) give 60 lb per wheat bushel. [NIST Handbook 44, Appendix C, pp. 7 and 25](https://www.nist.gov/system/files/documents/2024/01/14/NIST%20HB%2044%202024%20Appendix%20C%20General%20Tables%20of%20Units%20of%20Measurement.pdf#page=7) give 16 oz/lb, 100 lb/cwt and 43,560 ft²/acre.

## Replay

Run the [calculation](workerfood.py) on [public totals and scenarios](workerfood.json) first. With [three archived inputs](workerfood-files.json) under `.local/workerfood/v1/`, the second run checks hashes, unit passages, the four tables and all twelve monthly balances. [Tests](test_workerfood.py) · [Dependencies](../../frontier/lineage/workerfood.json)

```sh
export UV_OFFLINE=1 PYTHONPATH=.
uv run --locked --offline python research/production-graph/workerfood.py
uv run --locked --offline python research/production-graph/workerfood.py --root .local
uv run --locked --offline python -m pytest -q research/production-graph/test_workerfood.py
```

Exploratory. Before web verification, `lab-papers search` on PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69` (both abstract indexes, all years, newest first, limit 3) returned one Canadian study (PMID 1117338) for `"wheat flour" "disappearance" "per capita"` and zero for `"wheat flour" "food availability" USDA`. Neither supplied the US balance.

[Release workpaths-v1](../../releases/workpaths-v1.json) pins the code and inputs. Run `just replay workpaths-v1 workerfood`, `just replay workpaths-v1 workpaths-data` and `just replay workpaths-v1 knowledge`.
