# What would a billion extra robots require?

**Timing changes the answer.** In this stress test, delaying adoption reduces the cumulative number of robots that need replacement by 2040. It also compresses orders into a busier final year. For a billion additional robots, peak requirements rise from 357,000 to 485,000 tonnes of finished magnets a year even though lifetime builds fall by 245 million.

The endpoints below are hypothetical. This is a test of material accounting, separate from the [purchasing evidence](procurement.md). No company in that study is assumed to make these robots.

## Try a different design

Run from the repository root. The first example prints every year. In the second, each new cohort has 25% five-year, 50% eight-year and 25% eleven-year lives.

```sh
python research/production-graph/robot_demand.py --millions 1000 --kg 2.5 --annual
python research/production-graph/robot_demand.py --millions 100 --path backloaded --ages 5 8 8 11 --kg 6
```

## What we can document

- In one [Poppy Humanoid configuration](https://github.com/poppy-project/poppy-humanoid/blob/7e2d9c73c51d5868aeea4b2a9f4c6892d328c149/software/poppy_humanoid/configuration/poppy_humanoid.json), two controllers reference 25 unique motor positions. The [MX-28](https://emanual.robotis.com/docs/en/dxl/mx/mx-28/) occupies 19 and the [MX-64](https://emanual.robotis.com/docs/en/dxl/mx/mx-64/) occupies four. Both ROBOTIS specifications identify a Cortex-M3 controller and a Maxon motor. Two AX-12 slots remain outside that count. The [partial assembly guide](https://docs.poppy-project.org/en/assembly-guides/poppy-humanoid/bom.html) has a different parts list. The count is specific to the software configuration.
- The [RoArm-M2-S documentation](https://www.waveshare.com/wiki/RoArm-M2-S) links to a [driver board schematic](https://files.waveshare.com/wiki/RoArm-M2-S/General_Driver_for_Robots.pdf). It names an [INA219 power monitor](https://www.ti.com/product/INA219), a [TB6612FNG motor driver](https://toshiba.semicon-storage.com/info/TB6612FNG_datasheet_en_20141001.pdf?did=10660&prodName=TB6612FNG) and an ESP32-WROOM-32UE module. [Espressif](https://documentation.espressif.com/esp32-wroom-32e_esp32-wroom-32ue_datasheet_en.pdf#page=3) lists two possible chips, ESP32-D0WD-V3 or ESP32-D0WDR2-V3. Choose at most one. A schematic cannot show which parts were populated in a shipment.
- The [Universal Robots UR5e manual](https://www.universal-robots.com/manuals/EN/HTML/SW10_15/Content/prod-usr-man/complianceUR5e/disposalAndEnvironment_en.htm) connects joints to iron-core motors with copper wires, steel gears, wiring and boards. It supplies no masses for this calculation.

The [graph](graph.json) keeps these designs separate. Component counts refer to the configuration, manufacturer links to documentation and market links to broad trade categories. No traversal implies a sale or a shared supplier.

## Fleet and materials

For 2027–40, let the target be additional **operating stock** in the final year. At year `t`, starting at one, the path is `floor(target × (t/14)^p)` with `p = 1` for steady growth and `p = 2` for later growth. Build the change in stock plus the cohorts retiring this year. Replacements also retire. There is no initial fleet.

For a full-sized humanoid, use the midpoints of two published estimates. [S&P Global, p. 49](https://www.spglobal.com/content/dam/spglobal/global-assets/en/special-reports/copper-in-the-age-of-ai/Copper%20in%20the%20Age%20of%20AI_January%202026.pdf#page=49) gives 4–8 kg of copper. [CRU](https://www.crugroup.com/en/communities/thought-leadership/2026/humanoid-robots-can-widen-the-projected-rare-earth-supply-deficit/) estimates 2–3 kg of NdFeB magnets. For fixed schedules the mass results scale linearly. Multiply the copper columns by 2/3 or 4/3 and the magnet columns by 0.8 or 1.2 for the endpoints. The two estimates need not describe the same machine. A magnet-free design would need a different model.

Assume eight-year lives, 90% fabrication yield, 80% recovery of fabrication scrap and 50% end-of-life recovery. Recovered material enters the same material pool the following year. These are **assumptions**, including perfect quality of the recovered portion. No double credit for secondary material, no sale of surplus, no extra spares, grid, data centers, displacement of existing equipment or legacy scrap supply.

| Net fleet in 2040 | Growth | Cumulative builds, millions | Peak builds, millions/year | Peak finished copper, kt/year | Peak finished NdFeB, kt/year | Peak outside NdFeB equivalent, kt/year |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 10 million | Steady | 14.29 | 1.43 | 8.57 | 3.57 | 3.81 |
| 10 million | Later | 11.84 | 1.94 | 11.63 | 4.85 | 4.43 |
| 100 million | Steady | 142.86 | 14.29 | 85.71 | 35.71 | 38.10 |
| 100 million | Later | 118.37 | 19.39 | 116.33 | 48.47 | 44.26 |
| 1 billion | Steady | 1,428.57 | 142.86 | 857.14 | 357.14 | 380.95 |
| 1 billion | Later | 1,183.67 | 193.88 | 1,163.27 | 484.69 | 442.60 |

For the billion-robot steady path, 6 million tonnes of copper and 2.5 million tonnes of finished magnets remain in service at the end. Total outside magnet-equivalent input is 3.236 million tonnes. That equals the 2.5 million installed plus 0.121 million in the recovery bank and 0.615 million lost. Outside supply can include scrap from elsewhere. A tonne of magnet is distinct from a tonne of rare-earth metal, oxide or ore. [IEA, p. 23](https://iea.blob.core.windows.net/assets/88d2b060-4c5b-46cc-8727-c60576cb937d/RareearthelementsPathwaystosecureanddiversifiedsupplychains.pdf#page=23) distinguishes primary magnetic constituents from additives. No fixed metal conversion has been applied.

The peak is sensitive to the retirement distribution. With the same eight-year mean but the mixed lives above, the steady-growth billion-robot peak outside requirement drops from 381 to 331 kt/year, and cumulative builds rise to 1.464 billion. Under later growth, the mixed-life peak rises from 443 to 450 kt/year. See the [full sensitivity grid](simulation-results.json) for five- and twelve-year lives, zero returns and high recovery.

## How much can earlier purchasing help?

The [ledger](robot_demand.py) works in kilograms. Let `F(t)` be gross fabrication feed and `R(t)` the material recovered at year end. With no opening bank and unlimited lossless storage, the minimum constant outside allowance is

```text
max over years t of [sum of F through t − sum of R strictly before t] / t
```

This is 231 kt/year under steady billion-robot growth and 208 kt/year under later growth. A higher peak can coexist with a lower constant requirement because early inventory is easier to accumulate when initial demand is low. Fabrication lines must still handle the peak throughput. Neither figure measures real industrial capacity.

For an invented starting allocation of 150 kt/year, a steady path already needs more in year one. A four-year expansion delay misses the plan regardless of the eventual increment. The later path can meet the target with an extra 80.9 kt/year after four years, or 134.8 kt/year after eight. No prices, financing, quality qualifications, substitution or other claimants are modeled.

## What would we measure first?

In a [decision exercise](magnet_choice.py) the buyer reserves outside supply in 25 kt/year steps from zero to 500. Each tonne of excess costs one loss unit and each tonne short costs three. Compare all eight or sixteen equally weighted cases, crossing lifetime (5 or 12), path, intensity (2 or 3 kg) and, when unknown, final stock (100 million or one billion). The [finite decision planner](../observability/graph.md) can reveal one variable exactly and for free. These are upper bounds on the value of a real measurement.

| Knowledge at the decision | Initial reservation, kt/year | Best first observation | Expected loss avoided | Runner-up |
| --- | ---: | --- | ---: | --- |
| Fleet uncertain | 225 | Fleet size | 102,760 | Magnet intensity, 12,823 |
| Billion fixed | 250 | Magnet intensity | 32,137 | Service life, 23,105 |

The same first choices hold at equal shortage and excess cost and at a budget of two observations. At one observation, knowing the growth path alone adds zero value under these assumptions. It can still change peak throughput. The reservation decision depends on the maximum **cumulative** funding gap. The best first observation can change with priors, imperfect signals, prices, budgets or an objective focused on peak production.

## Semiconductors

For a separate design with counts cross-checked against three schematics, see the [Berkeley parts analysis](components.md). It also compares [2035 finished magnet demand and production](components.md#a-separate-scenario-for-full-size-robots) in matching units.

To bound one controller layer only, assume either four or 23 dies per robot at one node, 10 mm² per die, 200 mm wafers, 80% usable area and 90% good-die yield. Floor gross dies before applying yield. At the steady billion-robot peak this gives approximately 253,000 or 1,453,000 wafer starts/year. Across 4–20 mm², both paths and both controller counts the range is 101,054 to 3,944,784. This exercise borrows a position count from Poppy. Die size, layout, node and yield are hypothetical. Compute accelerators, memory, sensors, packaging and power stages need their own bills of materials. Do not add this result to another whole-device forecast.

## Where supply might come from

The pinned [USGS series](../../data/collections/minerals-v1.json) puts 2025 copper output at 23 Mt mined and 29 Mt refined worldwide. China reports 1.8 and 14 Mt respectively, Chile 5.3 and 1.7. The steady billion-robot peak outside copper requirement of 0.914 Mt/year is about 3.2% of that year's world refinery output. A historical output comparison does not measure unused capacity.

The [IEA](https://www.iea.org/reports/rare-earth-elements/executive-summary) places China's 2024 shares at 60% of mined magnet rare earths, 91% of refined output and 94% of sintered permanent magnets. These stages have different denominators. CRU's rounded comparison of 363 kt to roughly 160% of 2026 NdFeB demand implies about 227 kt/year of demand. For scale, the 357 kt steady path peak alone would be about 1.6 times that demand. Future supply can expand.

[Atlas trade](../../data/collections/atlas-bilateral-v1.json) shows the US partner mix for broader HS92 categories. The [SQL](partners.sql) reproduces national import values exactly for all 30 product-years over 2020–24. For a static stress test, remove mainland Chinese partner value and cap growth in the other partners' combined value at 25%. The uncovered fraction is `max(0, 1 − 1.25 × (1 − mainland share))`.

| US imports in 2024 | HS92 | Mainland share by value | Largest other partner | Uncovered fraction |
| --- | --- | ---: | --- | ---: |
| Metal permanent magnets and articles intended as magnets | 850511 | 72.56% | Japan | 65.70% |
| Printed circuits | 853400 | 22.55% | Taiwan | 3.19% |
| Small electric motors | 850110 | 14.43% | Mexico | 0% |
| Integrated circuits and parts | 8542 | 6.37% | Malaysia | 0% |
| Copper cathodes | 740311 | 2.08% | Chile | 0% |
| Heavy refined copper wire | 740811 | 0.10% | Canada | 0% |

A zero means replacement fits this dollar arithmetic. It gives no assurance of equivalent parts, time or availability. The magnet line includes other chemistries and omits magnets already inside imported assemblies. Hong Kong stays separate. The calculation excludes domestic production and inventory. The [market results](markets-results.json) cannot identify an end user, fab or supplier. These trade shares are never multiplied into the fleet scenarios.
