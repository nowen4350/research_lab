# Trace a robot from its parts list to its chips

**Two actuator designs share the same controller board.** The Berkeley Humanoid Lite parts list calls for 22 of those boards. The selected circuits on the boards account for 22 control microcontrollers, 22 CAN transceivers, 66 gate drivers and 132 power transistors. This count covers a documented, mid-size research design. The [full-size fleet stress test](#a-separate-scenario-for-full-size-robots) uses different assumptions.

## Count the paths

Start with the [authors' paper, Tables I–III](https://arxiv.org/abs/2504.17249), the [build guide](https://berkeley-humanoid-lite.gitbook.io/docs/getting-started-with-hardware/materials-and-parts-bom.md) and its [parts workbook](https://docs.google.com/spreadsheets/d/1AQEHcH_nPkXYfor2-h7bwNIUMmsePtAm53epnsWgZXc/edit?usp=sharing). The paper calls the larger assembly 6512 and specifies the M6C12 motor. The workbook uses the motor name for the assembly. Both sources agree on the following totals.

| Part of the robot | M6C12 actuators | 5010 actuators | Controller boards |
| --- | ---: | ---: | ---: |
| Two legs | 8 | 4 | 12 |
| Two arms | 2 | 8 | 10 |
| Total | 10 | 12 | 22 |

Each of those actuators lists one [AS5600 position sensor](https://look.ams-osram.com/m/3ac60b27c91075b5/original/AS5600-FS000133-2-00.pdf) and one [ST B-G431B-ESC1 board](https://www.st.com/en/evaluation-tools/b-g431b-esc1.html). The [ST brief, Table 1](https://www.st.com/resource/en/data_brief/b-g431b-esc1.pdf#page=3) connects this part to the MB1419 family. We checked sheets 2, 4 and 5 in [B01](https://www.st.com/resource/en/schematic_pack/mb1419-g431cbu6-b01_schematic.pdf), [B04](https://www.st.com/resource/en/schematic_pack/mb1419-g431cbu6-b04_schematic.pdf) and [C01](https://www.st.com/resource/en/schematic_pack/mb1419-g431cbu6-c01_schematic.pdf). All three show the same selected designators.

| Component | Schematic references | Per board | Per kit |
| --- | --- | ---: | ---: |
| [TI TCAN330DCNT](https://www.ti.com/product/TCAN330/part-details/TCAN330DCNT) | U2 | 1 | 22 |
| ST STM32G431 | U8 | 1 | 22 |
| ST L6387ED | U10, U11, U13 | 3 | 66 |
| ST STL180N6F7 | Q2–Q7 | 6 | 132 |

The debugger on sheet 3 is separate. The grippers, mini PC, hubs, sensors and adapters can contain additional electronics. The alternate IMU in the workbook carries no selected line total. A design reference cannot verify what was populated on a delivered board, its production site or an actual purchase. The separate ST BOM archive timed out. These counts come from the schematics.

A unique-edge search sees a shared child once. To find quantities, [the model](parts_model.py) instead multiplies required counts along each path and adds the results across parents. For instance, the two actuator types together call for 286 MR106-2RS bearings, or 13 per actuator. Only positive, fixed integer requirements enter. Alternatives and industry connections have no count. The graph rejects cycles and duplicate counted links reachable in these recipes. The [56 additional relationships](robot-parts.json) include catalog and industry roles.

## Cost and throughput

The workbook prices 13 lines per actuator design and 25 selected lines at robot level. We multiplied quantity by unit price, checked every included line and both assembly totals, then used the nested prices once at robot level. The two currency examples are separate shopping lists. The paper's rounded US total of $4,312 differs from the pinned workbook by $38.59. We use the workbook because it exposes quantities and extended prices.

| Selected expense | US dollars | Share | Chinese yuan | Share |
| --- | ---: | ---: | ---: | ---: |
| Complete listed kit | 4,350.59 | 100% | 23,244.19 | 100% |
| 22 actuators | 3,523.20 | 80.98% | 19,338.40 | 83.20% |
| Motors within actuators | 2,298.00 | 52.82% | 14,256.00 | 61.33% |
| Controller boards within actuators | 417.34 | 9.59% | 3,630.00 | 15.62% |
| PLA and filament across all assemblies | 262.38 | 6.03% | 789.60 | 3.40% |

Rows overlap. Making just the listed print material free would remove about 6% from the US parts bill. This leaves design, labor, equipment, qualification, logistics and maintenance unpriced. These are reference prices from one workbook. They cannot establish industrial cost or the effect of AI.

At **one million copies**, holding the board design fixed implies 22 million motor-control microcontrollers. At an invented 10 mm² per die, 200 mm diameter, 80% usable area and 90% yield, that is 9,728 wafer starts, ranging from 3,891 to 19,463 at 4–20 mm². The [area calculation](robot_demand.py) applies only to those controllers. The transistors and drivers have their own technologies and die sizes.

Suppose the assembler can obtain 2,200 controllers, 6,600 drivers and 13,000 power transistors. The lowest whole-number quotient gives **98 kits**. Another 68 transistors would cover kit 99, another 200 from the starting point would allow 100. If the fixed design loses all driver supply, none of these kits can be completed until there is inventory or a substitute. The budgets are invented and all unlisted requirements are assumed available.

[Components.lean](../../proofs/ResearchLab/Economics/Components.lean) proves `component_limits` and `tight_component` for positive integer part counts and independent, nonnegative component budgets. [RobotParts.lean](../../proofs/Studies/RobotParts.lean) applies that result in `Studies.RobotParts.assembly_limit`. Each inequality is in parts per kit times kits against available parts for the same period. [Tests](test_parts.py) check the graph's inputs against those constants and compare the algorithm with enumeration for 4,225 small cases. The limiting part can change with substitutes, a different board or a longer delivery window.

## A separate scenario for full-size robots

We still lack measured magnet masses for the Berkeley design. A [check of five other robots](magnet-hours.md) found none either. Use the [two published intensity estimates and cohort model](robotics.md#fleet-and-materials) for a different, hypothetical full-size fleet. Assume 2.5 kg of finished NdFeB per new or replacement unit and an eight-year life. In 2035 the first 2027 cohort needs replacing.

The [IEA, pp. 45–46](https://iea.blob.core.windows.net/assets/88d2b060-4c5b-46cc-8727-c60576cb937d/RareearthelementsPathwaystosecureanddiversifiedsupplychains.pdf#page=45) puts projected 2035 production from operating and announced projects in diversified regions at approximately **57,000 tonnes of NdFeB**. It expresses that as about 18,000 tonnes of contained magnet rare earths. Compare *finished magnets* in the same calendar year. These regions exclude the dominant supplier. The IEA also discusses existing producers and announced entrants. The [graph](robot-parts.json) connects examples to stages, with no assumed commercial link to the robot.

| Additional operating robots by 2040 | 2035 finished tonnes, steady | 2035 finished tonnes, later growth | Fraction of 57,000 tonnes, steady / later |
| --- | ---: | ---: | ---: |
| 10 million | 3,571 | 2,296 | 6.3% / 4.0% |
| 100 million | 35,714 | 22,959 | 62.7% / 40.3% |
| 1 billion | 357,143 | 229,592 | 626.6% / 402.8% |

An allocation of 10% of that output could cover 2.28 million builds at the central intensity, or 1.9–2.85 million at 3–2 kg. This is an allocation example. Existing demand, inventories, qualification, alternative motor designs and imports would change the result. The IEA outlook already includes robotics demand. Do not add this stress test to its forecasts. A ratio above one establishes neither a worldwide shortage nor a probability of one.

The [DOE composition examples, Table 2](https://www.energy.gov/sites/default/files/2022-02/Neodymium%20Magnets%20Supply%20Chain%20Report%20-%20Final.pdf#page=29) assume a 30% rare-earth mass fraction. At the same 35,714 tonnes of finished material, the example grades below imply very different dysprosium content.

| Illustrative grade | Combined neodymium and praseodymium, t | Dysprosium, t |
| --- | ---: | ---: |
| M | 10,214 | 500 |
| H | 9,714 | 1,000 |
| SH | 9,214 | 1,500 |

These are contained masses. Manufacturing methods may lower heavy rare-earth use. Keep feed losses, recovery, metal, oxide and ore distinct. To discriminate among these scenarios we would need a measured magnet grade, mass and service life for a particular design, along with production actually available to that customer class.

## Replay

Start with the [public calculations](components-results.json). The first graph walk traces a product to the companies behind components. The second shows the separate material stages.

```sh
just verify-component-model
PYTHONPATH=. uv run --locked --offline python research/production-graph/product_graph.py 'design:Berkeley Humanoid Lite' --kit --hops 5 --limit 50
PYTHONPATH=. uv run --locked --offline python research/production-graph/product_graph.py 'material:NdFeB magnet' --kit --hops 4
PYTHONPATH=. uv run --locked --offline python research/production-graph/parts_model.py --stock chip:STM32G431=2200 --stock chip:L6387ED=6600 --stock chip:STL180N6F7=13000
just verify-proofs
```

Run `just verify-robot-parts .local` for the [source comparison](parts-results.json). [Seven files](robot-parts-lock.json) live under `industry/cart/` and the eighth is the original `industry/markdown/papers/cs/2025/part-0006.parquet` from the same [arXiv mirror](procurement.md#what-full-text-adds). All inputs are read-only and checked by SHA-256. The public sheet may change or be exported with different ZIP metadata. The [parser](parts_sources.py) reads cached values and never executes spreadsheet code.

We selected the Berkeley paper after a local search of engineering and computer science papers for robot designs, parts lists and magnet terms. The workbook and paper come from the same team. The hardware documentation cross-checks the board design. There is no independent teardown, statistical sample or field validation in this example.

[Study overview](README.md) · [Full fleet results](robotics.md)
