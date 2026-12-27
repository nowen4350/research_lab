# How far can we trace a product?

Start with a reported transaction, a documented component or a quantity of material. Keep those claims separate. A distributor may be under foreign ownership while buying domestic goods. A design may accept several chips. An import share tells us little about the parts inside a particular robot.

| Question | Result | What to check next |
| --- | --- | --- |
| [What supplies a software purchase?](inputmap.md) | Follow 101 inputs to possible industries and check what a national share says about one customer. | [Replay](inputmap.md#replay) and inspect the assumptions. |
| [What did a saved hour do to wheat demand?](workerfood.md) | Compare meals with an allocation of wheat and harvested land to a developer hour. | [Replay](workerfood.md#replay) and inspect the assumptions. |
| [What changed per passing software edit?](taskinputs.md) | Compare the assignment clock with active work and revisions. | [Replay](taskinputs.md#replay) and inspect the assumptions. |
| [What supplies an AI coding service?](cloudchain.md) | Follow 26 provider and equipment links and distinguish six GPU measurements. | [Replay](cloudchain.md#replay) and inspect the assumptions. |
| [Where do the inputs to software move?](workpaths.md) | Trace one change to a household, a cloud service and possible producing industries. | [Replay](workpaths.md#replay) and inspect the assumptions. |
| [Which companies recur across buyers?](distribution.md) | Ingram Micro appears under 14 prime recipients between its 2016 and 2021 changes of ownership. Nine were present before the first deal. | Review an acquisition sample chosen independently of award counts. Check the product on an invoice before inferring its source. |
| [What do the procurement and paper records show?](procurement.md) | Of 27 mainland-coded subrecipient IDs in the FY2011–26 files, none spans both multiple prime IDs and multiple fiscal years. The US subsidiary checks find connections that country codes miss. | Verify the roles of buyer, reseller, fabricator and owner separately. No estimate of current military dependence follows. |
| [What can contract descriptions add?](brands.md) | Three awards mention Lexmark alongside device wording under other recipient names. One follows the sale to Xerox. No selected chip maker or mark appears in either window of component descriptions. | Independently check invoices and model numbers before inferring a manufacturer. |
| [Can we infer hidden inputs?](inputs.md) | At five slots per product, pooling recovered 102 recorded inputs against 101 for the industry baseline and 66 for global frequencies. The [planned criterion](input-protocol.md) failed. | Introduce new candidates from independent catalogs. The training vocabulary missed 98 of 539 links altogether. |
| [Which parts go into a documented robot?](components.md) | Berkeley's two actuator designs share a board. The graph counts 22 control microcontrollers and 132 power transistors per kit. | Verify actual populated boards, alternate suppliers and measured motor composition. |
| [Which robots have a measured magnet mass per service hour?](magnet-hours.md) | None of five robots checked. An ABB arm documents neodymium and an EU study assumes robot vacuum hours. Neither gives a magnet mass. | Weigh every magnet in retired robot vacuums that log their run time. |
| [Can we pair material inventories with service life?](roomba-lifetimes.md) | Six of seven Roomba packages balance to within 4 g. Repair ages and the two short household studies cannot establish a fleet lifetime. | Follow one model from purchase through retirement, including units still working. |
| [Where would a billion more robots get their materials?](robotics.md) | In the central scenarios the annual peak is 357–485 thousand tonnes of finished NdFeB magnets. Growth timing and retirement matter even with the same final fleet. | Check adoption first, then magnet mass per robot. Verify the design and measure production by stage before projecting a shortage. |

The ownership review and design examples are exploratory. The robot fleets are hypothetical. The masked-input comparison and the brand search each had a protocol and prediction digest committed before scoring.

**[Who could add more crude steel?](steelgraph.md)** Electric routes narrow the gap. Test modeled emissions against ten site links and producer reports. [Replay the study](steelgraph.md#replay).

## Follow a link

From the repository root with the locked environment installed, start with the public [design records](graph.json) and [dated relationships](periods.json). The graph walks up to eight steps, returns the number of matches before the display limit and identifies a source for each link.

```sh
PYTHONPATH=. uv run --locked --offline python research/production-graph/product_graph.py 'design:RoArm-M2-S' --hops 4
PYTHONPATH=. uv run --locked --offline python research/production-graph/product_graph.py 'company:Ingram Micro Inc.' --on 2019-01-01
```

The original 54 reviewed relationships include alternatives, reference designs and historical records. Only explicit part counts carry quantities, and alternatives cannot be added. By default the graph shows all periods. `--on` restricts it to corporate links with two dated transactions, excluding both closing days. An empty search fails. Missing evidence cannot rule out a relationship.

Add `--kit` for [56 additional relationships](components.md#count-the-paths), including the Berkeley design, catalog companies and separate mineral processing stages. [Run the parts calculation](components.md#replay) to multiply quantities along shared paths.

Add `--centers` for [32 more links](../data-centers/components.json) covering a reference rack, power supplies, building materials and two deployments. Run `PYTHONPATH=. uv run --locked --offline python research/production-graph/product_graph.py 'design:DGX GB200 NVL72' --centers --hops 2`. The [data center study](../data-centers/) distinguishes engineering specifications, installed materials and customer acceptance. The original totals below exclude this option.

For the private inventory, `--root` adds 5,194 recorded process inputs, 1,341 possible production processes and four reviewed category mappings. The second command below finds eleven processes consuming the specific primary refinery copper flow. There is no assumed link between a process in that inventory and an individual supplier.

Together, the [design records](graph.json), [robot parts](robot-parts.json), [dated ownership links](periods.json) and [inventory](inventory.sql) contain **2,847 distinct nodes and 6,649 directed links**. The total is 110 reviewed links plus 5,194 recorded inputs, 1,341 candidate process links and four category mappings. This count includes historical periods, alternative designs and separate groups of nodes with no known link between them. The brand search contributes no supplier links.

The last example below follows the Berkeley kit through its boards and chips. Six steps give 38 distinct links and 28 downstream nodes. The private inventory option can be omitted for this design.

```sh
PYTHONPATH=. uv run --locked --offline python research/production-graph/product_graph.py board --find --root .local --limit 10
PYTHONPATH=. uv run --locked --offline python research/production-graph/product_graph.py material:copper --reverse --root .local --hops 2
PYTHONPATH=. uv run --locked --offline python research/production-graph/product_graph.py 'design:Berkeley Humanoid Lite' --kit --root .local --hops 6 --limit 40
```

## Replay

Run `just verify-brand-mentions .local` and `just verify-description-coverage .local` with the two [August extracts](brands.md#replay). Use `just verify-component-model` for the [separate parts study](components.md#replay) or `just verify-robot-parts .local` to verify its original sources. The first check below verifies the fleet and decision tables using only Git inputs. The second runs the study tests. The [robot model](robotics.md#try-a-different-design) also accepts custom assumptions.

```sh
just verify-robot-scenarios
uv run --locked --offline python -m pytest -q research/production-graph
```

For the full offline replay give the directory with both `source-cache/` and `industry/`. Each [section](study_replay.py) checks its output against the committed aggregate. Run one section at a time with `--section`. To check just the frozen forecasts, use `--freeze` and compare with the original digest.

```sh
just verify-production-graph .local
PYTHONPATH=. uv run --locked --offline python research/production-graph/study_replay.py .local --section papers
PYTHONPATH=. uv run --locked --offline python research/production-graph/hidden_inputs.py .local/source-cache --freeze | diff - research/production-graph/input-lock.json
```

| Section | Required private inputs relative to the given directory |
| --- | --- |
| `simulation` | None |
| `inputs` and `products` | Read-only [uslci-v1](../../data/collections/uslci-v1.json) in `source-cache/`. The design check also needs `industry/poppy.json`, `industry/roarm.html` and `industry/evidence/driver.pdf` from the Poppy configuration, Waveshare page and linked schematic in the [graph](graph.json). [Checksums](product_graph.py) fix the revisions. |
| `markets` | Built [atlas-v1](../../data/collections/atlas-v1.json), [atlas-bilateral-v1](../../data/collections/atlas-bilateral-v1.json) and [minerals-v1](../../data/collections/minerals-v1.json) in `source-cache/` |
| `papers` | [Mirror manifest and 57 physics shards](paper_trace.py) under `industry/markdown/` with the original `papers/physics/` paths |
| `purchasing` | [Annual export digests](years.json) for `industry/fyYYYY-YYYY.zip`, FY2011–26 except FY2025. The [subawards-v1](../../data/collections/subawards-v1.json) and [contracts-v1](../../data/collections/contracts-v1.json) archives supply FY2025 from `source-cache/`. Also use the built [gleif-v1](../../data/collections/gleif-v1.json) and its archives, both [August contract files](vintages.py) under `industry/august/` and the [pinned civilian award response](parent_check.py) at `industry/evidence/nist.json`. |

The purchasing run uses three DuckDB threads with an 8 GiB memory limit, plus temporary space for one uncompressed member at a time. On Linux it uses `/dev/shm` when present. Allow at least 2.2 GB there in addition to the database working memory. All persistent warehouse inputs open read-only. Expanded CSVs and temporary joins do not become another permanent database.

**Live refresh is separate.** For example, `PYTHONPATH=. uv run --locked --offline python research/production-graph/treasury_inputs.py .local/new-vintage 2024` submits a new Treasury export and saves its request and digest. The offline flag applies to package installation. A fresh download may have different bytes or revised records. Keep the original files for replay and assign new digests to any subsequent study.

## What the proofs establish

[Stocks.lean](../../proofs/ResearchLab/Economics/Stocks.lean) proves `stock_balance` by summing annual changes. Count installed material and the recovery bank together. Each year's outside input minus irreversible loss equals the change in that total. Given nonnegative losses and an annual input ceiling, `stock_ceiling` bounds the cumulative addition. For a separate buying policy with zero opening inventory, constant deliveries and unlimited storage, `delivery_iff_prefix` checks every year's gross requirement against deliveries through that year and recoveries from strictly earlier years.

[Robotics.lean](../../proofs/Studies/Robotics.lean) applies the bound in `Studies.Robotics.magnet_floor`. From zero opening stock, 14 years at no more than 140 million kg a year cannot suffice for a billion units with 2 kg each. This uses a hypothetical supply limit and the low end of the intensity range. [Numerical checks](test_robot_demand.py) compare annual mass balance, the delivery criterion and this example with the [simulator](robot_demand.py). Run `just verify-proofs` with the [pinned Lean environment](../../proofs/). The proofs are conditional on these premises. Real capacities, lifetimes, adoption and bills of materials require measurements.
