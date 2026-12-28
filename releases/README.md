# Replay a published result

Start with the [study index](../research/#reading-and-checking-evidence) for the current code. To check an earlier result, choose a command by topic or run `just releases` in a full, trusted clone. It checks the archived commands with `just --dry-run` and lists their inputs. It never opens the saved files.

[Software and power](#software-and-power) · [Government decisions](#government-decisions) · [Factories and suppliers](#factories-and-suppliers) · [Evidence and decisions](#evidence-and-decisions) · [Warehouses and funding](#warehouses-and-funding) · [Publish a version](#publish-a-new-version)

## Check a restored archive

Git keeps the study, the reviewed [dependency graph](../frontier/knowledge.md) and the expected input hashes. To test recovery, start from a clean checkout of the revision that contains the release manifests. Run `uv sync --locked` to prepare the development packages if needed.

| What you have | Check | What success means |
| --- | --- | --- |
| Git and the locked environment | `just verify-knowledge` | The public graph rebuilds and its tests pass without a private notebook. |
| One restored directory of files named by SHA-256 | `just verify-archive` | Each distinct input listed in the manifests matches its digest in `.local/releases/sha256/`. |
| The restored files in that location and the cached packages | `just replay lab-v1 reads` | One study ran against its original saved input and code. |
| A separate collection or Lean package cache | Choose a command below with a directory argument | That check used the directory you supplied. |

Pass the directory itself to `just verify-archive /path/to/sha256` to check a different copy. This reads one store, rejects symlinked entries and reports every release that needs a missing or damaged file. It ignores unrelated files and never fills gaps from a working copy. The argument applies only to this check. Replay uses the paths [below](#what-is-fixed).

Check each backup separately. Two paths can share a disk or point to the same underlying files. This test cannot establish that a backup would survive losing a host. Back up [notebook history](../frontier/#keep-personal-work-separate) and external collections separately.

## What is fixed

The Git commit selects the complete study, shared helpers, SQL, reference results, `justfile` and `uv.lock`. The [runner](../research/release.py) extracts that tree into a fresh directory under `.local/tmp/`. Uncommitted edits stay in the working tree. No checkout or reset is needed.

For saved files the runner first looks in `.local/releases/sha256/`. If the object is absent it tries the named path under `.local/`. Each check sees only its declared copies. A digest mismatch stops the replay before the study runs. Keep the private copies backed up separately. A hash cannot restore a missing input.

External checks use the data directory you supply. They must validate their own source release and open the collection read-only. This avoids copying a warehouse into each release.

Saved and external checks use `uv` offline with the original locked runtime packages. If the cache is empty, run `uv sync --locked --no-dev` in a checkout of that commit first. Python, `uv`, `just` and the OS are supplied by the host. These checks compare the results specified by each study. They do not preserve a complete operating system, recreate a remote service or guarantee compatibility with future interpreters.

The PDF checks in `leverage-v1`, `remedy-time-v1`, `remedy-pdfs-v1`, `constraint-tests-v1`, `delivery-frontier-v1`, `epd-materials-v1` and `robot-lifetimes-v1` add an optional PDF reader dependency for those runs. To prepare a fresh cache before going offline, run `uv run --locked --with cryptography==51.0.1 python -c "import cryptography, pypdf"` in the pinned checkout. These checks use the same interpreter and package cache as the replay.

## Replay by topic

### Software and power

| Check | Inputs |
| --- | --- |
| `just replay autonomy-v1 autonomy` | Compare [three productive economies](../research/productive-capacity/autonomy.md), Adobe, robot lines, simulated choices and clinical time. Run 23 tests. |
| `just replay autonomy-v1 autonomy-data` | Use [33 archived records](autonomy-v1.json) to recheck 176 passages, 140 menus and eight hardware task families. The π₁ record is an excerpt. |
| `just replay autonomy-v1 cached-autonomy proofs/.lake/packages` | Check ten comparisons with [the Lean reader](../proofs/CheckAutonomy.lean). |
| `just replay autonomy-v1 knowledge` | Review the graph at the tested commit. |
| `just replay bottlenecks-v1 bottlenecks` | Compare the [shift threshold](../research/productive-capacity/bottlenecks.md), factory rosters, food costs and paid execution. Run 31 tests. |
| `just replay bottlenecks-v1 bottlenecks-data` | Use [90 frozen files](bottlenecks-v1.json) to rebuild the CPS, training, USDA and industry comparisons and check 87 source passages. |
| `just replay bottlenecks-v1 cached-bottlenecks proofs/.lake/packages` | Compare eight numerical rows with the [Lean applications](../proofs/Studies/ScarceInputs.lean). |
| `just replay bottlenecks-v1 knowledge` | Recheck the evidence and theorem paths at the tested revision. |
| `just replay constraint-tests-v1 constraint-tests` | Check [production, income and workload](../research/constraint-tests/) from Git with 28 tests and cached packages. |
| `just replay constraint-tests-v1 constraint-tests-data` | Recompute the seven studies from [83 saved inputs](constraint-tests-v1.json) including two extracts used in the chronological holdout. |
| `just replay constraint-tests-v1 constraint-originals .local` | Reproduce both daily extracts from a workload archive and four power files. Check the hourly comparison against a further three files. [Input layout](../research/constraint-tests/#reproduction). |
| `just replay constraint-tests-v1 knowledge` | Check how corrections to price, filings or the job trace affect the conclusions. |
| `just replay constraint-tests-v1 cached-proofs proofs/.lake/packages` | Rebuild the seven [Lean applications](../proofs/Studies/) and their dependencies. |
| `just replay delivery-frontier-v1 delivery-frontier` | Check [engineering deadlines, equipment and energy](../research/delivery-frontier/) from Git, with 88 tests and cached packages. |
| `just replay delivery-frontier-v1 delivery-frontier-data` | Recompute the studies from [98 archived inputs](delivery-frontier-v1.json), including the six turbines’ hourly and daily records. |
| `just replay delivery-frontier-v1 delivery-grid INPUT_DIR` | Rebuild all seven extracts from the 38 [original grid files](../research/delivery-frontier/grid-files.json) and repeat the 1 GW calculation in SQL. |
| `just replay delivery-frontier-v1 knowledge` | Rebuild the dependency graph and check which estimates rely on disputed test energy. |
| `just replay delivery-frontier-v1 cached-proofs proofs/.lake/packages` | Rebuild the [timing](../research/delivery-frontier/timing.md) and [cyclic storage](../research/delivery-frontier/storage.md) proofs with the pinned Lean environment. |
| `just replay capital-v1 knowledge` | [Rebuild the dependency graph](capital-v1.json) and check changes to evidence, claims and proofs. Git and cached development packages. |
| `just replay capital-v1 capital` | [Cheaper software](../research/productive-capacity/), validation, price and expansion examples, and the trade fixtures. Git and cached development packages. |
| `just replay capital-v1 breadth .local/source-cache` | [Twelve export comparisons](../research/export-entry/breadth.md) from the read-only [Atlas v1 collection](../data/collections/atlas-v1.json), HS92 release 18 and classification 12. |
| `just replay capital-v1 operators .local` | [Nine archived files](../research/data-centers/operator-files.json) for the operator table, including the [Texas peak sum](../research/data-centers/texas.md#what-the-measured-peaks-bound). |
| `just replay capital-v1 cached-proofs proofs/.lake/packages` | [Lean 4.33.1 and a matching package cache](../proofs/). Rebuilds the lab modules, checks the numerical peak bound and compares the compiled proof dependencies. |
| `just replay worlds-v1 worlds` | [Linked models](../research/productive-capacity/worlds.md), five Lean theorems and 23 offline tests. Needs Lean 4.33.1, unzip and the locked development packages in the uv cache. |
| `just replay worlds-v1 worlds-data .local/collections` | Census radius audit and freight and copper tables from us-v1, freight-v1 and production-v1. The [real award replay](../research/procurement-locality/#replay) uses a separately supplied ZIP. |
| `just replay gpu-market-v1 gpu-market` | [GPU offers and price comparisons](gpu-market-v1.json) from Git. Ten tests of counts, dates, price changes and feasible sales. |
| `just replay gpu-market-v1 gpu-market-data` | Rebuild [three result tables](../research/data-centers/#gpu-market-replay) from 83 saved inputs. |
| `just replay gpu-market-v1 knowledge` | Rebuild the evidence graph and test how revisions affect its conclusions. Git and cached Python packages. |
| `just replay gpu-market-v1 cached-proofs proofs/.lake/packages` | Check the B300 receipts ceiling and the full [Lean library](../proofs/) with the pinned toolchain and package cache. |
| `just replay equipment-v1 equipment` | [GPU, turbine and plant comparisons](equipment-v1.json) from Git, including the reviewed company figures and 21 tests. |
| `just replay equipment-v1 equipment-data .local` | [Equipment and dispatch](../research/data-centers/#equipment-replay) from 23 archived files under `datacenters/raw`. Rebuild the monthly plant panels, schedules and GPU mix. |
| `just replay equipment-v1 equipment-papers "$MARKDOWN_ROOT"` | [Cluster power search](../research/data-centers/gpu-power.md#power-cross-checks) in 869 arXiv shards, including a check of the selected paper. |
| `just replay construction-v1 construction` | [2027 openings, utility and generation forecasts](construction-v1.json). Recalculate the utility and fleet comparisons from aggregates and run 43 tests, including the new forecast lock. |
| `just replay construction-v1 construction-data .local` | [National model and inputs](../research/data-centers/#construction-replay). Rebuild from 27 archived files under `datacenters/raw`. Also needs Pillow 13.0.0 cached in uv. |
| `just replay capacity-2027-v1 capacity-2027` | [2027 buildout and commissioning](capacity-2027-v1.json). Recompute four comparisons from Git, check the forecast lock and run 25 focused tests. |
| `just replay capacity-2027-v1 capacity-2027-data .local` | [Power schedules, generation, demand and utility forecasts](../research/data-centers/#2027-replay) from 59 exact files under `datacenters/raw`. Checks seven aggregate files. |
| `just replay capacity-2027-v1 capacity-2027-papers "$MARKDOWN_ROOT"` | [Turbine search](../research/data-centers/sources.md#gas-turbines-and-project-timing) in 869 arXiv Parquet files. Checks 17 matches and three full-text digests. |
| `just replay data-centers-v1 datacenter-model` | [Buildout model](data-centers-v1.json), 36 study tests and two scenario files from Git. Needs the locked Python development packages in the uv cache. |
| `just replay data-centers-v1 data-centers .local` | [Generation, power use, GPU milestones and material quantities](../research/data-centers/#replay) from 49 verified files under `datacenters/raw` within the given root. Compares nine aggregate files. |
| `just replay data-centers-v1 datacenter-papers "$MARKDOWN_ROOT"` | [Literature check](../research/data-centers/sources.md) against 869 arXiv Parquet files. Checks query coverage and four text digests. |

### Government decisions

| Check | Inputs |
| --- | --- |
| `just replay throughput-v1 throughput` | [When a faster project finishes later](../research/leverage/throughput.md). Use `throughput-data` with [13 archived sources](throughput-v1.json), `knowledge` for the graph or `cached-throughput proofs/.lake/packages` for six theorems. |
| `just replay factoryloop-v1 factoryloop` | [Vehicle stocks and replication dates](../research/leverage/factoryloop.md). Use `factoryloop-data` to verify [23 inputs](factoryloop-v1.json) or `cached-factoryloop proofs/.lake/packages` for the nine Lean results. |
| `just replay race-v1 race` | [US–China comparison and matched forecasts](../research/leverage/race.md). Use `race-data` in place of `race` for the 15 source files. The [manifest](race-v1.json) also lists separate Git and archive checks for the nine companion papers. |
| `just replay race-v1 cached-race proofs/.lake/packages` | Build the six [index results](../proofs/CheckAsiaIndex.lean) with cached packages. |
| `just replay outside-v1 outside` | [Worker, institution and sponsor choices](../research/leverage/outside.md) across 23 disputes. Use `just replay outside-v1 cached-outside proofs/.lake/packages` for both Lean applications. |
| `just replay mandate-comparison-v1 mandate-comparison` | Check [two Chinese five-year plans, the annual review and two US lists](../research/mandate-comparison/) with Git and cached development packages. |
| `just replay mandate-comparison-v1 mandate-comparison-data` | Recheck the original plans, 20 midterm classifications, annual releases and US evidence with [60 saved inputs](mandate-comparison-v1.json). |
| `just replay mandate-comparison-v1 knowledge` | Test the dependency graph with Git and cached development packages. |
| `just replay mandate-comparison-v1 cached-proofs proofs/.lake/packages` | Rebuild the [bounds on recoding, intensity and energy supply](../research/mandate-comparison/#what-the-proofs-cover) with the matching Lean package cache. |
| `just replay project-2025-v1 project-2025` | [Public checks](project-2025-v1.json) for 39 chapter cases, 627 tracker entries in aggregate and 1,968 comparisons. Git with cached development packages. |
| `just replay project-2025-v1 project-2025-data` | Recount two inventories, compare 922 pairs of pages and locate 90 markers in [53 private inputs](../research/project-2025/#replay), including two excerpts. |
| `just replay project-2025-v1 knowledge` | Check source relationships and the route comparison with Git and cached development packages. |
| `just replay project-2025-v1 cached-proofs proofs/.lake/packages` | Rebuild the [recoding thresholds](../research/project-2025/#how-many-classifications-would-change-the-result) and the full library with cached Lean packages. |
| `just replay policy-signals-v1 policy-signals` | [Public register and model checks](policy-signals-v1.json), including withdrawal dates, 3,456 strategy profiles, 5,500 rack scenarios and translation warnings. Git with cached development packages. |
| `just replay policy-signals-v1 policy-signals-data` | Check all [58 saved source files](../research/policy-signals/#replay) for 51 records, including the page fingerprint of one scan. |
| `just replay policy-signals-v1 policy-translations` | [Twelve Chinese and French passages](../research/policy-signals/translation.md#replay-and-local-use) and six saved batches. No GPU or model weights needed for replay. |
| `just replay policy-signals-v1 knowledge` | Check the source, model, proof and question links with Git and cached development packages. |
| `just replay policy-signals-v1 cached-proofs proofs/.lake/packages` | Check the [communication models](../research/policy-signals/game.md) and [city occupancy bound](../research/policy-signals/fujian.md#the-sharp-limit) in the full Lean library with the matching package cache. |

### Factories and suppliers

| Check | Inputs |
| --- | --- |
| `just replay supply-review-v1 supply-review` | [Defense supply review](../research/supply-review/) from Git. Check annual coverage, both frozen comparisons and 26 tests. |
| `just replay supply-review-v1 supply-review-data` | Rebuild the procurement graphs, physical trade, original agreements, 24 comparison cases and bidding tests from [40 private inputs](supply-review-v1.json). |
| `just replay supply-review-v1 knowledge` | Rebuild the links among purchases, company records, material evidence, assumptions and questions. |
| `just replay supply-review-v1 cached-proofs proofs/.lake/packages` | Check the [joint reserve and material bounds](../research/supply-review/reserve.md) and the full Lean library with the cached packages. |
| `just replay summer-v1 summer` | [Finland's refusal and the summer orders](../research/advantage/finland.md), three frozen decisions, 7,290 small inventory problems and 19 tests. |
| `just replay summer-v1 summer-data` | Rebuild the load and operating comparisons from [21 saved inputs](summer-v1.json). Check seven summers, both operator calendars and all 31 July entry readings. |
| `just replay summer-v1 knowledge` | Trace the separate evidence for the refusal, operation of the replacement and unresolved upstream origin. |
| `just replay summer-v1 cached-proofs proofs/.lake/packages` | Build the [daily delivery and bargaining results](../research/advantage/finland.md#proofs-and-replay) with the full library and match 22 public quantities. |
| `just replay advantage-v1 advantage` | [Competing projects, qualification and bargaining](../research/advantage/#three-decisions), the locked solar pilot contrasts, physical quantities and 25 tests. |
| `just replay advantage-v1 advantage-data` | Rebuild the pilot, factory and trade comparisons from [34 saved inputs](advantage-v1.json). Cross-check 144 portfolios and five import archives with [separate readers](../research/advantage/audit_inputs.py). |
| `just replay advantage-v1 knowledge` | Trace the [industrial question](../frontier/questions.md#worlds-power) through its assumptions, primary sources and conditional conclusions. |
| `just replay advantage-v1 cached-proofs proofs/.lake/packages` | Build the [share and refusal proofs](../research/advantage/power.md#proofs) and the full Lean library. Check selected game and source values against the published records. |
| `just replay diversion-v1 diversion` | [Vietnam and the US import gap](../research/reallocation/diversion.md), eight scenarios and three tests, including exhaustive small allocations. |
| `just replay diversion-v1 diversion-data` | Rebuild the seasonal and annual counts, country comparisons and pass-through limits from [21 inputs](diversion-v1.json). |
| `just replay diversion-v1 knowledge` | Follow the links from shipment ceilings and scenario gaps to evidence and assumptions. |
| `just replay monitor-v1 monitor` | [Monitor components and inspection incentives](../research/reallocation/monitor.md), design trace and three tests. |
| `just replay monitor-v1 monitor-data` | Check two export responses and the ruling text against [three digests](monitor-v1.json). |
| `just replay monitor-v1 knowledge` | Follow the assumptions behind the allocation and audit examples. |
| `just replay monitor-path-v1 cached-monitor proofs/.lake/packages` | Compile the [selected path](../research/reallocation/monitor-proof.md) and independently match it to the source graph with cached Lean packages. |
| `just replay monitor-path-v1 monitor-projection` | Compare the literal definitions and run 12 Python tests, including 512 cutoff scenarios. |
| `just replay monitor-path-v1 monitor-data` | Recheck the [three archived inputs](monitor-path-v1.json) reused from monitor-v1. |
| `just replay monitor-path-v1 knowledge` | Trace the two claims to separate premises and compiled proof terms. |
| `just replay reallocation-v1 reallocation` | [Five historical predictions](../research/reallocation/#five-predictions), eleven rolling windows, public consistency checks and 29 tests. |
| `just replay reallocation-v1 reallocation-data` | Check [46 input hashes](reallocation-v1.json) and eleven passages. Rebuild 100,009 product-year observations, the [two reference digests](../research/reallocation/forecasts.json) and all [matched comparisons](../research/reallocation/history.md). |
| `just replay reallocation-v1 reallocation-sql` | [Independent calculation](../research/reallocation/offset_panel.sql) of the five original tests from eight of the same archives, with no calls to the scorer. |
| `just replay reallocation-v1 knowledge` | Inspect links between the Census definitions, re-export and assembly papers, model assumptions and study claims. |
| `just replay reallocation-v1 cached-proofs proofs/.lake/packages` | Compile the [origin, value and incidence proofs](../proofs/#import-replacement-by-product) and verify selected inputs from both trade studies. |
| `just replay trade-stop-v1 trade-stop` | Check [17 historical decisions and the separate recall lock](../research/trade-stop/#what-was-tested-before-scoring), the public summaries and small tests. One test needs the private oil files. |
| `just replay trade-stop-v1 trade-stop-examples` | [Small optimization examples](../research/trade-stop/examples_market.py), 60 generated economies and 60 directed order grids. The numerical runs use the separate [script lock](../research/trade-stop/market.py.lock). |
| `just replay trade-stop-v1 trade-stop-data` | [274 inputs](trade-stop-v1.json) and 107 passages. Rebuild the empirical results including the [Iran balance](../research/trade-stop/iran.md) and [origin test](../research/trade-stop/recall.md). |
| `just replay trade-stop-v1 trade-stop-market` | The archived FIGARO file for the [2022–24 allocations](../research/trade-stop/economy.md), orders, joint optimization and timing. Budget about half an hour on the lab CPU. |
| `just replay trade-stop-v1 knowledge` | Rebuild the graph and check the [study links](../frontier/lineage/trade-stop-readme.json), including shared files and empty trade responses. |
| `just replay trade-stop-v1 cached-proofs proofs/.lake/packages` | Rebuild [the proof library and trade applications](../proofs/#trade-interruptions-and-replacement) with the pinned Lean packages. |
| `just replay allocation-v1 redirect` | Resolve the [shared production and bidding cases](../research/trade-stop/redirect.md) with the script lock and five tests. |
| `just replay allocation-v1 cached-redirect proofs/.lake/packages` | Rebuild the [integer certificate proofs](../proofs/Studies/Redirect.lean) and match the 50 calendar records. |
| `just replay allocation-v1 pooled-reserve` | Three tests of prior construction, low-information estimates and optimal coverage. |
| `just replay allocation-v1 pooled-reserve-data` | Replay the [historical insurance comparison](../research/continuity/pooled-reserve.md) with [80 inputs](allocation-v1.json). |
| `just replay allocation-v1 knowledge` | Trace the assumptions behind the LP, game and estimates. |
| `just replay award-selection-v1 award-selection` | Check the [selection and observation scenarios](../research/trade-stop/selection.md) against the stored auction in three tests. |
| `just replay award-selection-v1 cached-award-selection proofs/.lake/packages` | Compile the [four selection results](../proofs/Studies/AwardSelection.lean) against cached dependencies. |
| `just replay award-selection-v1 knowledge` | Trace the supplier selection and timing assumptions separately. |
| `just replay posterior-v1 cached-posterior proofs/.lake/packages` | Count [six decisions per draw](../research/trade-stop/posterior.md) in Lean, compare exact fractions and run three tests. |
| `just replay posterior-v1 knowledge` | Trace each audit assumption separately from the material bills. |
| `just replay fast-posterior-v1 cached-fast-posterior proofs/.lake/packages` | Rebuild the [native counters and both LP checks](../research/trade-stop/fast-posterior.md) against the cached Lean packages and solver lock. |
| `just replay fast-posterior-v1 knowledge` | Check the links from the lot rule and dependence assumptions to the probability bounds. |
| `just replay succession-v1 succession` | Check the [Party, state and military comparison](../research/leverage/succession.md) and counterexamples. |
| `just replay succession-v1 succession-data` | Verify the 75 saved files, 203 passages and search records. |
| `just replay succession-v1 knowledge` | Review the separate claims about authority, handover and risk. |
| `just replay stop180-v1 stop180` | Check the [production shortfall screen](../research/trade-stop/stop180.md), LPs, frozen ranks and physical order sensitivities. |
| `just replay stop180-v1 stop180-data` | Reconcile 57 saved files, rerun 3,888 scenarios and compare the [prespecified tests](../research/trade-stop/stop180-protocol.md). |
| `just replay stop180-v1 cached-stop180 proofs/.lake/packages` | Check thirteen scaled orders and [the timing proofs](../proofs/Studies/ExportPause.lean). |
| `just replay stop180-v1 knowledge` | Trace timing, variants, stock placement, supplier response and empirical checks. |
| `just replay commitment-v1 commitment` | Check [the order decisions](../research/trade-stop/commitment.md), all 255 menus and the sender's options against the material bills. |
| `just replay commitment-v1 cached-commitment proofs/.lake/packages` | Compile the [order proofs](../proofs/Studies/CoolingMix.lean) and match posterior weights and scores. |
| `just replay commitment-v1 knowledge` | Trace changes to the decision time, loss, information quality and independence separately. |
| `just replay continuity-v1 continuity` | Recheck [sixteen comparisons](../research/continuity/#sixteen-registered-comparisons), the public ledgers and 24 tests from Git. |
| `just replay continuity-v1 continuity-data` | Verify [467 saved inputs](continuity-v1.json) and 168 passages. Rebuild the 23 [aggregate results](../research/continuity/#replay), including the two Treasury comparisons and the [SafeBots calculations](../research/continuity/serving.md). |
| `just replay continuity-v1 knowledge` | Check the pinned evidence, model, proof and question links. |
| `just replay continuity-v1 cached-proofs proofs/.lake/packages` | Compile the [service and capacity proofs](../proofs/#service-alternatives-and-effective-capital) and check selected inputs from 13 files against nine applications. |
| `just replay leverage-v1 leverage` | [Nine historical predictions](../research/leverage/#nine-locked-comparisons), 96 company and evidence nodes, synthetic games, quantity bounds and 29 tests from Git. |
| `just replay leverage-v1 leverage-data` | [380 saved responses](leverage-v1.json). Check 185 passages and 42 product strings, then rebuild the eight filing, physical flow, forecast and model comparisons. |
| `just replay leverage-v1 leverage-origin` | One FY2019 Treasury archive. Rebuild the [two case comparisons](../research/leverage/companies.md#a-delivery-that-a-country-filter-would-miss) across 4,340,655 actions. |
| `just replay leverage-v1 leverage-collections "$WAREHOUSE_ROOT"` | [External sources](../research/leverage/#replay) with the frozen Treasury, patent, trademark and registry inputs. Includes the [failed parent lookup](../research/leverage/pressure.md#a-failed-test-of-the-parent-fields). |
| `just replay leverage-v1 knowledge` | Check the pinned graph, including the separation of observed sanctions, illustrative games and forecast evidence. |
| `just replay leverage-v1 cached-proofs proofs/.lake/packages` | Rebuild the [Lean results](../proofs/#supply-relationships-and-leverage) and check eight public aggregates against six application modules. |
| `just replay remedy-time-v1 remedy-time` | [Six primary pairs and six secondary pairs](../research/remedy-time/) from Git and 16 tests. The full record changes the primary result to five clearances, one open. |
| `just replay remedy-time-v1 remedy-time-data` | [65 inputs](remedy-time-v1.json) including the quarterly archive, field definitions, a service bulletin and two reviewed court extracts. Recompute 143 rows for 19 campaigns. |
| `just replay remedy-time-v1 knowledge` | Check the graph and the effects of changing one filed count or one disputed narrative. |
| `just replay remedy-time-v1 cached-proofs proofs/.lake/packages` | Rebuild the [time and rework bounds](../research/remedy-time/#what-lean-proves). Recheck the six decisions and six interval applications from integer inputs. |
| `just replay remedy-pdfs-v1 remedy-time` | [Earlier coverage](../research/remedy-time/#what-the-records-support) with 27 PDFs, 16 observed campaigns and 12 tests. This version preserves the initial search. |
| `just replay remedy-pdfs-v1 remedy-time-data` | Rebuild the initial [60 files of recorded inputs](remedy-pdfs-v1.json). Three scored campaign series were still missing at this stage. |
| `just replay remedy-pdfs-v1 knowledge` | Check the dependency links for the earlier three-clearance result. |
| `just replay remedy-pdfs-v1 cached-proofs proofs/.lake/packages` | Check the cumulative and incremental bounds on the earlier evidence. |
| `just replay assembly-v1 assembly` | [Assembly and inventory checks](assembly-v1.json) with Git inputs and cached development packages. Six tests include 7,776 allocation cases. |
| `just replay assembly-v1 assembly-data` | Rebuild the [vehicle and shipment counts](../research/domestic-output/assembly.md#replay) from four saved text extracts, including the 12 recall groups. |
| `just replay assembly-v1 knowledge` | Check the evidence graph, including separation of the inventory proof from the recall. Git inputs and cached development packages. |
| `just replay assembly-v1 cached-proofs proofs/.lake/packages` | Check [shared inventory](../proofs/ResearchLab/Economics/Reserves.lean) and both [assembly examples](../proofs/Studies/Assembly.lean) in the full Lean library with a matching package cache. |
| `just replay physical-v1 physical` | [Physical trade checks](physical-v1.json) from Git, including quantity flags and the domestic export split. |
| `just replay physical-v1 physical-data .local` | [Six UN Comtrade responses and the minerals-v1 cache](../research/domestic-output/physical.md#replay). Rebuild the 50 product-years and ten production figures. |
| `just replay epd-materials-v1 epd-materials` | [Reviewed product declarations](epd-materials-v1.json) from Git. Check revisions, units, conflicts and [five plant-specific quantities](../research/domestic-output/epd-materials.md). |
| `just replay epd-materials-v1 epd-materials-data` | Check ten PDFs, including two revisions of one declaration, against 104 page references. |
| `just replay robot-lifetimes-v1 robot-lifetimes` | [Package ledgers and service life](robot-lifetimes-v1.json) from Git. Test mass balance and [what incomplete follow-up can establish](../research/production-graph/roomba-lifetimes.md). |
| `just replay robot-lifetimes-v1 robot-lifetimes-data` | Ten PDFs and the July 2026 Open Repair CSV. Match 172 part masses and reproduce the repair aggregates. |
| `just replay producers-v1 producers` | [Three product reviews](producers-v1.json) and [the unresolved count](../research/domestic-output/producers.md) from Git. |
| `just replay producers-v1 producers-data` | Six archived files covering company disclosures, an industry interview and a federal rule. Verifies identity of the cited copies. |
| `just replay robot-magnets-v1 robot-magnets` | [Civilian robot comparison](robot-magnets-v1.json) and arithmetic from Git, including [what a service hour requires](../research/production-graph/magnet-hours.md). |
| `just replay robot-magnets-v1 robot-magnets-data` | Six pinned documents on robot components and lifetime assumptions. Checks 32 passages and eight term counts. |
| `just replay brand-mentions-v1 brand-rules` | [Search rules and aggregate checks](brand-mentions-v1.json) using Git inputs. |
| `just replay brand-mentions-v1 brand-mentions .local` | [Two equal windows of award actions](../research/production-graph/brands.md#replay) using two Treasury ZIPs from August 2026. |
| `just replay brand-mentions-v1 description-coverage .local` | [Repeated wording and text coverage](../research/production-graph/brands.md#how-much-do-the-component-descriptions-tell-us) using the same ZIPs. |
| `just replay robot-parts-v1 component-model` | [Parts, cost and material calculations](robot-parts-v1.json) using Git inputs. |
| `just replay robot-parts-v1 robot-parts .local` | [Check the design and parts list](../research/production-graph/components.md#replay) against seven private source files and one arXiv shard. |
| `just replay production-graph-v1 robot-scenarios` | [Robot fleet and material scenarios](production-graph-v1.json) using Git inputs. |
| `just replay production-graph-v1 production-graph .local` | [All six checks](../research/production-graph/#replay) with the original collection cache, annual exports, private paper mirror and manufacturer documents. |
| `just replay air-v1 air .local` | [Industry classification](air-v1.json) using the verified 2024 TRI file in [registries](../data/registries/). |
| `just replay registries-v1 registries .local` | [Environmental registries](registries-v1.json) using [five verified inputs](../data/registries/) and the [company network caches](../research/company-evidence/network.md#replay). Replays both the registry links and voting comparison. |
| `just replay footprint-v1 footprint .local` | [Historical patents and address roles](footprint-v1.json) using [earlier patent shards](../research/material-paths/history.md#replay) and [cached archives](../research/company-evidence/places.md#replay) under the same private root. |
| `just replay capabilities-v1 capabilities .local/source-cache` | [Company capabilities](capabilities-v1.json) using [patents-v1 and sourced operations](../research/material-paths/capabilities.md#replay). |
| `just replay company-network-v1 company-network .local/source-cache` | [Company network](company-network-v1.json) using the [three databases and subaward ZIP](../research/company-evidence/network.md#replay). Compares address ranking, identifier links and both removal scenarios. |
| `just replay transfer-v1 transfer` | Four Lean pooling theorems and seven offline tests. Requires Lean 4.33.1, unzip and cached development packages. The [separate empirical replay](../research/procurement-locality/transfer.md) requires the FY2025 archive. |

### Evidence and decisions

| Check | Inputs |
| --- | --- |
| `just replay knowledge-v1 knowledge` | [Corrected evidence links](knowledge-v1.json) with Git and cached development packages. [Review the change](../frontier/knowledge.md#correct-a-source-or-retire-an-assumption) from the first graph in capital-v1. |
| `just replay peer-vote-v1 peer-vote` | [Peer vote checks](peer-vote-v1.json) with invented reads and [published aggregates](../research/second-read/peer-vote.md). Git inputs only. |
| `just replay peer-vote-v1 peer-vote-data` | One pinned Collab-CXR file. Reproduce the equal-time comparison on 1,738 first reads with 1,000 resamples. |
| `just replay repeat-control-v1 repeat-control` | [Nine reviewed designs](repeat-control-v1.json) and tests for the [unaided repeat comparison](../research/second-read/registry.md) with Git inputs. |
| `just replay repeat-control-v1 repeat-control-data` | Rescreen the seven queries from the private ClinicalTrials.gov response, checking 812 distinct studies and 29 flagged identifiers. |
| `just replay observation-graph-v1 observation-graph` | [Twelve decisions](observation-graph-v1.json) from [three finite graphs](../research/observability/graph.md) using Git inputs. |
| `just replay observation-costs-v1 observation-costs` | [Five exact checks](observation-costs-v1.json) on [measurement error and price](../research/observability/graph.md#how-accurate-must-the-meter-be) using Git inputs. |
| `just replay observation-costs-v2 observation-costs` | [Eleven checks](observation-costs-v2.json) including the [joint price and error cutoff](../research/observability/graph.md#when-price-and-error-change-together) and the fallback in all 270 states. Git inputs only. Run `just verify-proofs` separately for Lean. |
| `just replay observability-v1 observability .local` | [Observability](observability-v1.json) with [regional lights, patent, TRI, mineral and CMS inputs](../research/observability/#replay). |
| `just replay frontiers-v1 frontiers` | [Five studies](frontiers-v1.json) with locked Python packages cached. Recomputes synthetic queue scores and runs 24 checks. The [study index](../research/) links the separate archive replays and Lean checks. |
| `just replay lab-v1` | Git alone. Use `motion` or `numbers` as the last argument for a smaller check. |
| `just replay lab-v1 reads` | One private Collab-CXR extract. Use `search`, `replication`, `transit`, `trials`, `policy`, `agents`, `cohorts` or `evidence` to replay another [study](../research/). |
| `just replay lab-v1 saved` | All nine saved checks. The 47 files total 198,521,727 bytes. |
| `just replay lab-v1 warehouse "$PUBMED_ROOT"` | The existing read-only native databases. The [checker](../data/pubmed/summary_tables.py) compares the snapshots, screen, interval parser and eight SQL tables. |

The [first release](lab-v1.json) points to [the code before the funding study](https://github.com/nowen4350/research_lab/tree/36897e6fce73793ec3ad878ba46cf1b5f8f0b726).

### Warehouses and funding

| Check | Inputs |
| --- | --- |
| `just replay grants-v1 grants "$FUNDING"` | The [FY2016 grant study](../research/grant-traces/) and its [three source releases](../data/funding/). The original query also checks the hash of a private 976 KB file of publication years. |
| `just replay grants-v2 grant-review "$FUNDING"` | The [two-cohort review test](../research/grant-traces/transfer.md), five manifests and both year extracts. Use `grant-plan` for the selections alone. The 2016 check remains available under both versions. |
| `just replay grants-v3 funding "$FUNDING"` | The [expanded reader](../data/funding/#how-to-check-a-change-to-the-reader), 45 current Parquet files, receipts and both year extracts. Use `grant-refresh` for study compatibility or `grant-amounts` for the [ledger comparison](../research/grant-traces/differences.md). |
| `just replay marts-v1 marts "$MARTS"` | [Four reduced inputs](../data/marts/#choose-the-population) for the PubMed summaries and both grant years. Use `.local/marts` for the default local directory. |
| `just replay marts-v1 queries "$MARTS"` | Five PubMed versions with interval details, cited text and notice records. Runs all 17 registered SQL queries and checks the complete results. |
| `just replay atlas-v1 atlas-studies .local/collections` | [Atlas study release](atlas-v1.json) using the [core and bilateral DuckDB caches](../research/export-entry/#replay) and their receipts. Checks 12 sets of point estimates and 11 aggregate files. |
| `just replay collections-v1 collections .local/collections` | Rebuild the [original US collection](../data/collections/) in memory from six verified archives, including the initial Census and health join. |

### Rebuild an old warehouse version

The [marts-v1 release](marts-v1.json) pins the build recipes and the public locks together. The native source checks are `just replay marts-v1 warehouse "$PUBMED_ROOT"` and `just replay marts-v1 funding "$FUNDING"`. A working private copy needs only its DuckDB files and receipts for the two reduced checks above.

If a file is missing and the current reader has changed, run the [build commands](../data/marts/#build-or-move-a-version) in the pinned tree. This example rebuilds the statistics input in an empty directory. Set `PUBMED_ROOT` to the absolute path of the original warehouse first.

```bash
commit=$(python3 -c "import json; print(json.load(open('releases/marts-v1.json'))['commit'])")
mkdir -p .local/tmp
work=$(mktemp -d "$PWD/.local/tmp/marts.XXXXXXXX")
git archive "$commit" | tar -xf - -C "$work"
just --justfile "$work/justfile" build-mart stats-v1 "$work/.local/marts" "$PUBMED_ROOT"
just --justfile "$work/justfile" study-sql research/statistical-checks/interval_counts.sql
```

### A change that needed a new version

USAspending introduced two codes that also occur in older extracts. The original reader missed 248,564 actions. [The newer version](grants-v3.json) adds those codes and checks the raw distribution. It keeps the original review choices fixed. [The previous release](grants-v2.json) still reproduces the study under the old definition. To check a future loader, compare both the rows that should change and a study that should stay fixed. An unchanged headline alone would have missed this error.

## Publish a new version

The replay runner disables development dependencies by default. If a check needs pytest, use `UV_NO_DEV=0 uv run --locked --offline python -m pytest` in its recipe, as in `verify-brand-rules`. Test the pinned command from a clean snapshot before publication.

1. Keep cohort selection, scoring rules and SQL with the study. Give a shared loader a stable input schema and a test. Change a definition or source in a new run directory. Keep the original result and document which change explains a difference.
2. Commit the tested code and aggregates first. Choose a specific commit for the new release. For the same checks and paths, reuse the prior manifest as a template. The command reads the current named files, hashes them again and saves any new bytes privately.

```bash
python3 research/release.py pin lab-v2 releases/lab-v1.json --commit HEAD
just replay lab-v2 saved
just replay lab-v1 saved
```

For a new study, a small input specification can live in `.local/`. Each check selects its `verify-<name>` recipe from the pinned commit. Use an empty list for Git alone, exact files or directory prefixes for private extracts, and `"external"` for a separately verified warehouse. Every listed file must be used. Declare only safe, generic filenames.

```json
{
  "checks": {"public": [], "example": ["example/run-v1"]},
  "files": ["example/run-v1/observations.jsonl"]
}
```

3. Inspect the new manifest and the check results. Commit the new file under `releases/`. `just audit` rejects edits and removals in the working tree, the index and local commits since the common ancestor with the tracked branch when available. It also protects versioned input and result files named `*-v1.json`, `*-v2.json` and so on under `data/` and `research/`, and every `lock.json`, `*-lock.json`, `protocol.md` and `*-protocol.md` under `research/`. A correction gets a new version with a note explaining what changed. This is a local guard. Always run it before pushing.
