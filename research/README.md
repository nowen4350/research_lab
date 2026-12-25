# Research

**What should we measure next, and would the answer change a decision?**

[Open questions and results](../frontier/questions.md) · [Decision model](../concepts/frontier.md) · [Search local papers](../papers/)

[Software and power](#software-and-power) · [Government decisions](#government-decisions) · [Factories and suppliers](#factories-and-suppliers) · [Evidence and decisions](#evidence-and-decisions) · [Warehouses and funding](#warehouses-and-funding) · [Held-out tests](#evidence-from-held-out-comparisons) · [Offline examples](#experiments-that-need-no-downloads)

To see the work blocking the main question, run `python3 frontier init` followed by `python3 frontier next --goal lab.challenge`. Read the [working guide](../AGENTS.md) before starting a new test.

## Who gains when software costs fall?

- **[When did import losses go unreplaced?](reallocation/)** Compare [a decade of earlier changes](reallocation/history.md), [expansion beyond earlier peaks](reallocation/origins.md) and [dollar increases despite fewer units](reallocation/values.md). The [origin counts](reallocation/alternatives.md) leave shared ownership unresolved.
- **[What survives a sudden US–China trade stop?](trade-stop/)** Compare [alternative orders](trade-stop/economy.md), [cooling equipment by deadline](trade-stop/cooling.md) and [oil during the Iran disruption](trade-stop/iran.md). A customer can receive fewer units even as reported sales rise.
- **[When does a faster task change total output?](continuity/)** A [developer comparison](continuity/software.md) moves close to parity after reported revisions. A [server budget](continuity/serving.md) asks what it takes to turn cheaper memory into active service. Check [the next stage](continuity/science.md) before scaling either gain.
- **[Who can charge for a scarce input?](leverage/access.md)** The supplier can ship more and earn less if the buyer's other option improves faster. Check [what reaches Defense](leverage/companies.md), [which cooling inputs count](leverage/cooling.md) and [which model weights remain available](leverage/weights.md).
- **[Does more production mean more income at home?](constraint-tests/)** A software license brought equity in a Chinese venture. The [ownership calculation](constraint-tests/ownership.md) separates extra units from the direction of payments. A [Model 3 launch comparison](constraint-tests/launch.md) changes with the starting date.
- **[How quickly does a released update reach installed equipment?](remedy-time/)** In five of six comparisons the remote remedy led by over ten points on reported completions at day 180. [Ford’s second visits and Fisker’s disputed count](remedy-time/field.md) show why verified installations need their own records.
- **[When does cheaper software change what ships?](delivery-frontier/)** In the model, releasing a design a week earlier recovers three units when an acceptance window closes and none when a part arrives late. The [decision test](delivery-frontier/timing.md#choosing-before-the-interruption-is-known) separates the deadline from the buyer’s objective.
- **[Which producers gain more?](productive-capacity/expansion.md)** A plant that can match its competitor's output can still gain fewer units from a discount. Compare [quality checks](productive-capacity/validation.md), [backup supply](domestic-output/assembly.md) and the [industrial research plan](../frontier/industrial.md).
- **[What can governments tell us about AI?](policy-signals/)** Compare [proposals and delivery records](policy-signals/comparison.md) and [two models of communication](policy-signals/game.md). A clear order can still be a poor forecast.

## When does better evidence change a decision?

- **A better score can leave the same practical choice.** [Sharing trade information](export-entry/transfer.md) improved probability forecasts in four cohorts. At [ten slots per list](export-entry/leads.md), the advantage reversed in one cohort.
- **A review can fix one error and introduce another.** In a [second-read replay](second-read/allocation.md), disagreement avoided more misses, while a learned queue avoided more extra positive calls. Which is preferable depends on the losses and time budget.
- **Check the cost of doing nothing.** [Always deferring](agent-language/tables.md) beat both lexical readers at the primary price. A [row checker](agent-language/lookup.md) improved on deferral but answered only 3.46% of eligible claims.

## What needs an independent check?

- **Does acting on an earlier warning help?** The [first review](early-warning/policy.md) classified 51 papers. Two independent readers can now use the [same rubric](early-warning/policy-form.md) to look for a direct comparison. Keep earlier detection and better outcomes separate.
- **Which answers need a second reader?** In a [replay of 480 generated statements](agent-language/escalation.md), a simpler first reader made nine errors that survived a review of every abstention. Test a sample of confident decisions on fresh, independently worded statements.
- **Which paper should be read next?** [Two review models](question-search/review.md) show how missing grades could change the search comparison. The [reader guide](question-search/reader-guide.md) covers the nine items needed for the first independent test.

## Evidence from held-out comparisons

| Decision | What happened | Replay with saved inputs |
| --- | --- | --- |
| [Software remedies](remedy-time/) · Does every remote campaign lead its physical match by over ten points at 180 days? | Five of six clear the hurdle. One remains open. All six clear by day 365. None guarantees this lead on new work by day 180. | `just verify-remedy-time` from Git, then `just verify-remedy-time-data .local` with [65 files](remedy-time/#reproduction). |
| [Clinical search](question-search/) · Which detail helps find a paper? | Asking the question type found a known match in the first five for 32 vs 29 of 60 cases, then [11 vs 9 of 30](question-search/transfer.md). Missing judgments could reverse both comparisons. [Try choosing the next review](question-search/transfer-review.md). | `just verify-search` |
| [Replication](replication/) · Which seven sets of estimates should we buy? | The model predicted a saving of 0.48 points per 28 decisions and lost 0.15 against stopping. The test used 722 observations from 48 other source groups. | `just verify-replication` |
| [Transit](transit/) · Which flights deserve a departure update? | Closest calls won in 2013. The original savings model beat a December adjustment in eight of ten later years. | `just verify-transit` with 2013 inputs, then [2014](transit/switches.md#replay) and [2015–24](transit/years.md#replay) with December archives |

The costs in these studies are illustrative. A search hit measures retrieval. A forecast score measures accuracy at stated costs. Neither establishes a benefit to a patient.

## Reading and checking evidence

The tables give checks for the current checkout. The [release guide](../releases/) gives the exact commands for earlier versions. [Trace a claim](../frontier/knowledge.md) or browse the [paper and proof index](../frontier/knowledge-index.md).

### Software and power

[Replay commands](../releases/#software-and-power) · Input manifests for [production and income](../releases/constraint-tests-v1.json), [delivery](../releases/delivery-frontier-v1.json) and [capital](../releases/capital-v1.json)

| Study | What to inspect | Replay |
| --- | --- | --- |
| [Do other origins fill the gap?](reallocation/) | [Five historical predictions](reallocation/protocol.md), [earlier windows](reallocation/history.md) and [outside suppliers](reallocation/origins.md) | [Replay](reallocation/#replay) with `just verify-reallocation` from Git. Run `just verify-reallocation-data .local` for [42 Census archives and four pages](../releases/reallocation-v1.json). The [SQL cross-check](reallocation/offset_panel.sql) uses eight archives with `just verify-reallocation-sql .local`. Use `just verify-proofs` for Lean. |
| [What survives a trade stop?](trade-stop/) | [Factory output](trade-stop/factories.md), [input requirements](trade-stop/materials.md), [capacity](trade-stop/doubling.md) and [who pays](trade-stop/game.md) | [Replay](trade-stop/#replay) with `just verify-trade-stop` and `just verify-trade-stop-examples` from Git. For [274 archived inputs](../releases/trade-stop-v1.json) run `just verify-trade-stop-data .local` and `just verify-trade-stop-market .local`. Use `just verify-proofs` for Lean. |
| [Can an alternative deliver?](continuity/) | [Repeated orders](continuity/vehicles.md), [mineral stages](continuity/stages.md), [actual shipments](continuity/weights.md), [service agreements](continuity/conflict.md) and [productivity](continuity/science.md) | [Replay](continuity/#replay) with `just verify-continuity` from Git, `just verify-continuity-data .local` on [467 archived inputs](../releases/continuity-v1.json) and `just verify-proofs` for Lean. |
| [Supply relationships and leverage](leverage/) | [Company evidence](leverage/companies.md), [magnet flows](leverage/trade.md), [corporate sanctions](leverage/pressure.md), [Taiwan games](leverage/taiwan.md) and [publisher panel](leverage/roster.md) | `just verify-leverage` from Git, `just verify-leverage-data .local` on the private bundle, `just verify-leverage-origin .local` on the 2019 ZIP and `just verify-leverage-collections .local` on the [external inputs](leverage/#replay). Run `just verify-proofs` for Lean. |
| [Production and income](constraint-tests/) | [Renewals](constraint-tests/renewals.md), [supply chains](constraint-tests/pumps.md), [power and deadlines](constraint-tests/power.md), [policy records](constraint-tests/policy.md) and a [failed holdout](constraint-tests/composition.md). | [Reproduction](constraint-tests/#reproduction) with `just verify-constraint-tests` from Git, `just verify-constraint-tests-data .local` with 83 saved files, `just verify-constraint-originals .local` with eight originals, and `just verify-proofs` with Lean. |
| [Delivery and deadlines](delivery-frontier/) | [Earlier engineering](delivery-frontier/timing.md), [factory output](delivery-frontier/factory.md), [transformer bids](delivery-frontier/bids.md), [Chinese approvals](delivery-frontier/china.md), [TVA turbines](delivery-frontier/grid.md) and [hourly shortfalls](delivery-frontier/hours.md). | [Replay](delivery-frontier/#replay) with `just verify-delivery-frontier` from Git, `just verify-delivery-frontier-data .local` with 98 saved files, `just verify-delivery-grid INPUT_DIR` with 38 originals and `just verify-proofs` with Lean. |
| [Design costs](productive-capacity/capital.md) | [Income and pricing](productive-capacity/income.md), [expansion](productive-capacity/expansion.md) and [validation costs](productive-capacity/validation.md). | `just verify-capital` with locked development packages and `just verify-proofs` with Lean. |
| [Productive capacity](productive-capacity/) | [Copper delays and software review capacity](productive-capacity/production.md). Compare software costs across industries and [simulate linked queues](productive-capacity/worlds.md) with `just worlds` (Python and Lean, synthetic inputs). | `just collections sql --collection production-v1 < research/productive-capacity/cost.sql` with the BEA cache. |
| [Data centers](data-centers/) | [GPU offers and rental prices](data-centers/gpu-market.md), [GPU deployments](data-centers/gpu-power.md), [turbine orders and existing plants](data-centers/power-gate.md) and [monthly loading](data-centers/ramp-output.md). | `just verify-gpu-market` from Git or `just verify-gpu-market-data .local` with [83 archived inputs](data-centers/#gpu-market-replay). |
| [Equipment](data-centers/projects.md) | Trace [materials](data-centers/materials.md), [newly operating US capacity](data-centers/construction.md) and [fleet changes](data-centers/next-supply.md). | `just verify-equipment` from Git, `just verify-equipment-data .local` or `just verify-equipment-papers "$MARKDOWN_ROOT"` with the [equipment inputs](data-centers/#equipment-replay). `just verify-construction` from Git or `just verify-construction-data .local` with [27 sources](data-centers/#construction-replay). |
| [2027 target](data-centers/targets.md) | Compare [turbines](data-centers/turbines.md), [plant output](data-centers/output.md), [hourly supply](data-centers/hourly.md) and [utility forecasts](data-centers/utilities.md). | `just verify-capacity-2027` or `just verify-datacenter-model` from Git. `just verify-capacity-2027-data .local` with [59 sources](data-centers/#2027-replay) or `just verify-data-centers .local` with the [original 49](data-centers/#replay). Optional `just verify-capacity-2027-papers "$MARKDOWN_ROOT"` and `just verify-datacenter-papers "$MARKDOWN_ROOT"` with the [arXiv snapshot](data-centers/sources.md). |
| [Texas site peaks](data-centers/texas.md#what-the-measured-peaks-bound) | Compare a sum of site maxima with the conditional Lean bound. | `just verify-operators .local` with the nine [archived disclosures](data-centers/operator-files.json), then `just verify-proofs` with the pinned Lean environment. |

### Government decisions

[Replay commands](../releases/#government-decisions) · Input manifests for [the comparison](../releases/mandate-comparison-v1.json), [Project 2025](../releases/project-2025-v1.json) and [policy signals](../releases/policy-signals-v1.json)

| Study | What to inspect | Replay |
| --- | --- | --- |
| [Project 2025 and Chinese plans](mandate-comparison/) | [The previous 25 indicators](mandate-comparison/#the-previous-plan) and [all 20 for 2021–25](mandate-comparison/#the-five-year-record), the separate annual review, [supply and demand](mandate-comparison/#a-capacity-target-and-a-demand-forecast), [energy and carbon accounting](mandate-comparison/#how-the-energy-result-changes) | [Replay](mandate-comparison/#replay) with `just verify-mandate-comparison` from Git, `just verify-mandate-comparison-data .local` with 60 archived files, and `just verify-proofs` with Lean. |
| [Project 2025](project-2025/) | [39 checks across all 30 chapters](project-2025/audit.md), competing definitions of implementation and [sensitivity to recoding](project-2025/#how-many-classifications-would-change-the-result) | [Replay](project-2025/#replay) with `just verify-project-2025` from Git, `just verify-project-2025-data .local` with 53 archived inputs, and `just verify-proofs` with Lean. |
| [Policy signals](policy-signals/) | [What was said and what was delivered](policy-signals/comparison.md) and [the assumptions behind cheap talk](policy-signals/game.md). | `just verify-policy-signals` with Git. `just verify-policy-signals-data .local` with [the private source editions](policy-signals/#replay). `just verify-policy-translations .local` with [saved batches](policy-signals/translation.md#replay-and-local-use). `just verify-proofs` with the pinned Lean environment. |

### Factories and suppliers

[Replay commands](../releases/#factories-and-suppliers) · [Assembly input manifest](../releases/assembly-v1.json) · [Remedy inputs](../releases/remedy-time-v1.json) · [PDF-only inputs](../releases/remedy-pdfs-v1.json)

| Study | What to inspect | Replay |
| --- | --- | --- |
| [Time to remedy](remedy-time/) | [Rollout dates and second visits](remedy-time/field.md) show why a released update may leave some machines waiting. | `just verify-remedy-time` using Git, `just verify-remedy-time-data .local` with [65 inputs](remedy-time/#reproduction) and `just verify-proofs` with cached Lean packages. |
| [Domestic output](domestic-output/) | [Physical output and re-exports](domestic-output/physical.md) with `just verify-physical` or `just verify-physical-data .local` using [the six trade extracts and USGS cache](domestic-output/physical.md#replay). Compare trade reversals with [dated production evidence](domestic-output/producers.md). Test [declarations](domestic-output/epd-materials.md) with `just verify-epd-materials` from Git or `just verify-epd-materials-data` with ten PDFs. | `just verify-producers` uses Git, `just verify-producers-data` needs six documents. `uv run --locked python research/domestic-output/domestic_output.py .local/collections --check` with Atlas, minerals and the production archive. |
| [Assembly and backup supply](domestic-output/assembly.md) | Check component origins, shipment mix and two lines competing for the same stock. | `just verify-assembly` with Git, `just verify-assembly-data .local` with [four private extracts](domestic-output/assembly.md#replay) and `just verify-proofs` with Lean. |
| [Medical exports and imports](export-entry/) | Test [US and Chinese exports](export-entry/breadth.md) with `just verify-breadth .local/source-cache` and the verified Atlas v18 cache. Does related trade predict export entry? [Replay ten-slot lists](export-entry/leads.md#replay) with atlas-v1. Does [earlier trade](export-entry/consumer-results.md) identify better alternative partners? | `just replay atlas-v1 atlas-studies .local/collections` with the core and bilateral caches. Use `just verify-atlas-studies` for current code. [Other queries](export-entry/#replay) also use atlas-bilateral-v1 or medical-imports-v1. |
| [Production graph](production-graph/) | Trace [historical ownership](production-graph/distribution.md) and [electronics purchases](production-graph/procurement.md), test [hidden inputs](production-graph/inputs.md) and model [robot materials](production-graph/robotics.md). [Brand search](production-graph/brands.md#replay) uses `just verify-brand-rules` with Git inputs or `just verify-brand-mentions .local` and `just verify-description-coverage .local` with two August ZIPs. [Board and parts checks](production-graph/components.md#replay) use `just verify-robot-parts .local` with seven manufacturer and market files plus one paper shard. | [Service life](production-graph/roomba-lifetimes.md) with `just verify-robot-lifetimes` from Git or `just verify-robot-lifetimes-data` with ten PDFs and the Open Repair CSV. [Magnet use](production-graph/magnet-hours.md) with `just verify-robot-magnets` from Git and `just verify-robot-magnets-data` with six private PDFs. `just verify-robot-scenarios` with Git inputs or `just verify-production-graph .local` with the [private collection cache and industry files](production-graph/#replay). |
| [Material dependencies](material-paths/) | [Five-year patent screen](material-paths/history.md) with the 245 earlier shards and patents-v1. [Company capabilities](material-paths/capabilities.md) with `just verify-capabilities` and patents-v1. Trace possible paths from helium and rare earths to vehicles. | Check [USLCI coverage](material-paths/recipes.md#inventory-coverage) with uslci-v1, replay [a pipe recipe](material-paths/recipes.md) with two USLCI records, [check USGS codes](material-paths/enduses.md) with enduses-v1 and production-v1, [check production models](material-paths/production.md#replay) or [replay four queries](material-paths/#replay) using minerals, SEC, GLEIF and trademarks. |
| [Procurement locality](procurement-locality/) | [FY2026 transfer test](procurement-locality/holdout.md). Compare locations with a matched shuffle and test [transfer to new recipients](procurement-locality/transfer.md). Run `just verify-transfer` with Lean and the locked environment. | `python research/procurement-locality/locality.py` uses synthetic cases. The [full replay](procurement-locality/#replay) needs a Defense archive and Census points. |
| [Company evidence](company-evidence/) | [Air releases](company-evidence/air.md) with `just verify-air` and the private TRI 2024 file. [Registry links](company-evidence/registries.md) and [shared errors](company-evidence/votes.md) with `just verify-registries` using the private registry and collection caches. [Address roles](company-evidence/places.md) with the original procurement, GLEIF and trademark archives. [Remove reported suppliers](company-evidence/network.md) with `just verify-company-network` using three databases and the subaward ZIP. Check [shared correspondence](company-evidence/correspondence.md) and compare trademark applicants, legal entities and reported Defense country fields. | Follow the [offline checks](company-evidence/#replay) with four collections. |

### Evidence and decisions

[Pinned versions and inputs](../releases/#evidence-and-decisions)

| Study | What to inspect | Replay |
| --- | --- | --- |
| [Observability](observability/) | [Choose the next measurement](observability/graph.md) with `just verify-observation-graph` and [test meter error and price](observability/graph.md#how-accurate-must-the-meter-be) with `just verify-observation-costs`. Both use Git inputs. [The joint cutoff](observability/graph.md#when-price-and-error-change-together) also has a Lean proof via `just verify-proofs`. | `just verify-observability` with TRI, patents, Medicare, minerals and the regional night-light CSV. |
| [Reference expansion](search-expansion/) | Can twenty citation slots recover papers missed by keywords? | [Replay](search-expansion/#replay) with private rankings and NIST judgments using `python research/search-expansion/score_expansion.py .local/expansion-study`. |
| [Growth feasibility](growth-feasibility/) | [Held-out aneurysm forecasts](growth-feasibility/aneurysm.md). Compare two noisy measurements under different population assumptions. | `python research/growth-feasibility/two_scan.py` uses synthetic data only. |
| [Second reads](second-read/) | [Sequential review](second-read/stream.md), [when to stop](second-read/allocation.md#replay), [a two-stage queue](second-read/decisions.md), [readers vs sessions](second-read/units.md), [unaided repeat controls](second-read/registry.md) and [equal-time peer votes](second-read/peer-vote.md). | `just verify-reads` and `just verify-peer-vote-data` with [Collab-CXR](second-read/#replay). `just verify-peer-vote` needs Git only. `python3 research/second-read/capacity.py` and `just verify-repeat-control` with Git alone. `just verify-repeat-control-data` needs the registry snapshot. |
| [Early warning](early-warning/) | [Compare the paper and registry searches](early-warning/policy.md) and inspect the [cohort counts](early-warning/cohorts.md). | `just verify-trials` for the registry. `just verify-policy` uses both registry snapshots and private paper extracts. `just logic` for proofs. |
| [A language for research agents](agent-language/) | [Replay 12,386 table claims](agent-language/tables.md#replay) with TabFact and `python research/agent-language/table_scores.py`. [Check 6,123 more](agent-language/lookup.md#replay) with the same archive. Test [480 controlled statements](agent-language/cohort-results.md) and audit links between papers. | `just verify-cohorts` for saved baseline tables and decisions. `just verify-agents` with the recorded searches and two Crossref snapshots. |
| [Evidence frontier](evidence-frontier/) | Compare search policies, trial relationships, Bayesian borrowing and forecasts using four sources. | `just verify-evidence` with the [saved extracts](evidence-frontier/#build-the-full-study). |
| [Statistical checks](statistical-checks/) | Inspect estimates, intervals and p-values. [Trace nine large percentage gaps](statistical-checks/percentages.md) back to the articles. | `just verify-numbers` with Git alone. `just verify-warehouse "$PUBMED_ROOT"` with the native databases. |
| [Cholangiocarcinoma](cholangiocarcinoma/) | [Check follow-up](cholangiocarcinoma/lag.md#replay) using `python research/cholangiocarcinoma/lag.py` with Git alone. Compare search definitions and [trace one shared estimate](cholangiocarcinoma/shared-data.md) through five reports. | `python3 research/cholangiocarcinoma/cell_check.py` with Git alone. The warehouse command above also checks this study's SQL. |

### Warehouses and funding

[Pinned versions and inputs](../releases/#warehouses-and-funding)

| Study | What to inspect | Replay |
| --- | --- | --- |
| [Grant follow-up](grant-traces/) | [Trace one paper](grant-traces/#follow-one-paper), [test 100 reviews](grant-traces/transfer.md) and [compare ledgers](grant-traces/differences.md). | `just verify-funding "$FUNDING"` with [local funding tables](../data/funding/) and two PMID-year extracts. |

## Experiments that need no downloads

| Study | What to try | Run from the root |
| --- | --- | --- |
| [Micromachines](micromachines/) | Trace six linked reports, [check federal award links](micromachines/bench.md), [recover hidden motion](micromachines/measurement.md) and [test which reading to skip](micromachines/fork.md). [Calibrate the shortcut](micromachines/rare.md#replay) with `python research/micromachines/rare_score.py`. | `just verify-motion` with Git alone. Live grant checks are optional. |
| [Value of information](value-of-information/) | [Reserving the last slot](value-of-information/slots.md). Compare exact, greedy and learned decisions on synthetic problems, including a [late shipment](../data/supply-chain/). | `just decisions` |
| [Shared vehicle](early-warning/spillover.md) in Early warning | Check when saving one long delivery can delay three others. | `python3 research/early-warning/spillover.py` |

## Reuse and extend

Run `just replay knowledge-v1 knowledge` from Git with the locked development packages cached to reproduce the [evidence review](../frontier/knowledge.md#correct-a-source-or-retire-an-assumption). Run `just knowledge changes @knowledge-v1 --kind paper --explain` for changes since that review.

Run `just replay lab-v1` for the first [frozen release](../releases/). Use `just replay lab-v1 reads` to check a single saved study or `just replay lab-v1 saved` for all nine. The commands below use the current checkout.

With [versioned DuckDB inputs](../data/marts/) under `.local/marts/`, `just verify-marts` checks the PubMed summary tables and two grant studies. `just verify-queries` checks all 17 PubMed queries. To run one with the study's chosen version, use `just study-sql research/cholangiocarcinoma/timeline.sql`.

- `just verify-public` checks the public notebook, coverage of the graphs, tracker decisions, count arithmetic, schedules and review planning with only Python's standard library.
- `just qa` checks the public code and small examples without research data. `just docs` checks local links and the study index. `just --list` gives the available commands.
- `just verify-saved` runs nine checks for clinical search, replication, transit, trials, surveillance papers, agent searches, cohort claims, evidence and second reads at their default private paths. Each study's guide explains its inputs. These replays issue no provider requests. The larger [warehouse](../data/pubmed/) and [proof tools](early-warning/#reproduce-the-checks) have their own commands.
- [Connect papers and data releases](../frontier/#connect-papers) in SQLite. With the local library installed, `just verify-citations` checks the published IDs and citation directions. Export only reviewed links and aggregate checks. [Independent review](question-search/review.md) needs two readers. Leave unavailable judgments open.
- Put each new study in one folder here, private inputs in `.local/`, shared input recipes under [data](../data/) and general reasoning under [concepts](../concepts/).
