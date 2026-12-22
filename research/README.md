# Research

**What should we measure next, and would the answer change a decision?** [Open questions and results](../frontier/questions.md) · [Decision model](../concepts/frontier.md) · [Search local papers](../papers/)

To see the work blocking the main question, run `python3 frontier init` followed by `python3 frontier next --goal lab.challenge`. Read the [working guide](../AGENTS.md) before starting a new test.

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
| [Clinical search](question-search/) · Which detail helps find a paper? | Asking the question type found a known match in the first five for 32 vs 29 of 60 cases, then [11 vs 9 of 30](question-search/transfer.md). Missing judgments could reverse both comparisons. [Try choosing the next review](question-search/transfer-review.md). | `just verify-search` |
| [Replication](replication/) · Which seven sets of estimates should we buy? | The model predicted a saving of 0.48 points per 28 decisions and lost 0.15 against stopping. The test used 722 observations from 48 other source groups. | `just verify-replication` |
| [Transit](transit/) · Which flights deserve a departure update? | Closest calls won in 2013. The original savings model beat a December adjustment in eight of ten later years. | `just verify-transit` with 2013 inputs, then [2014](transit/switches.md#replay) and [2015–24](transit/years.md#replay) with December archives |

The costs in these studies are illustrative. A search hit measures retrieval. A forecast score measures accuracy at stated costs. Neither establishes a benefit to a patient.

## Reading and checking evidence

| Study | What to inspect | Replay |
| --- | --- | --- |
| [Observability](observability/) | [Choose the next measurement](observability/graph.md) with `just verify-observation-graph` using Git inputs. | `just verify-observability` with TRI, patents, Medicare, minerals and the regional night-light CSV. |
| [Reference expansion](search-expansion/) | Can twenty citation slots recover papers missed by keywords? | [Replay](search-expansion/#replay) with private rankings and NIST judgments using `python research/search-expansion/score_expansion.py .local/expansion-study`. |
| [Medical exports and imports](export-entry/) | Does related trade predict export entry? [Replay ten-slot lists](export-entry/leads.md#replay) with atlas-v1. Does [earlier trade](export-entry/consumer-results.md) identify better alternative partners? | `just replay atlas-v1 atlas-studies .local/collections` with the core and bilateral caches. Use `just verify-atlas-studies` for current code. [Other queries](export-entry/#replay) also use atlas-bilateral-v1 or medical-imports-v1. |
| [Data centers](data-centers/) | Trace [GPU deliveries](data-centers/projects.md), [materials](data-centers/materials.md), [generator schedules](data-centers/schedule.md) and [hourly supply](data-centers/hourly.md). | `just verify-datacenter-model` with Git inputs or `just verify-data-centers .local` with [49 archived sources](data-centers/#replay). Optional `just verify-datacenter-papers "$MARKDOWN_ROOT"` with the [arXiv snapshot](data-centers/sources.md). |
| [Production graph](production-graph/) | Trace [historical ownership](production-graph/distribution.md) and [electronics purchases](production-graph/procurement.md), test [hidden inputs](production-graph/inputs.md) and model [robot materials](production-graph/robotics.md). [Brand search](production-graph/brands.md#replay) uses `just verify-brand-rules` with Git inputs or `just verify-brand-mentions .local` and `just verify-description-coverage .local` with two August ZIPs. [Board and parts checks](production-graph/components.md#replay) use `just verify-robot-parts .local` with seven manufacturer and market files plus one paper shard. | `just verify-robot-scenarios` with Git inputs or `just verify-production-graph .local` with the [private collection cache and industry files](production-graph/#replay). |
| [Material dependencies](material-paths/) | [Five-year patent screen](material-paths/history.md) with the 245 earlier shards and patents-v1. [Company capabilities](material-paths/capabilities.md) with `just verify-capabilities` and patents-v1. Trace possible paths from helium and rare earths to vehicles. | Check [USLCI coverage](material-paths/recipes.md#inventory-coverage) with uslci-v1, replay [a pipe recipe](material-paths/recipes.md) with two USLCI records, [check USGS codes](material-paths/enduses.md) with enduses-v1 and production-v1, [check production models](material-paths/production.md#replay) or [replay four queries](material-paths/#replay) using minerals, SEC, GLEIF and trademarks. |
| [Procurement locality](procurement-locality/) | [FY2026 transfer test](procurement-locality/holdout.md). Compare locations with a matched shuffle and test [transfer to new recipients](procurement-locality/transfer.md). Run `just verify-transfer` with Lean and the locked environment. | `python research/procurement-locality/locality.py` uses synthetic cases. The [full replay](procurement-locality/#replay) needs a Defense archive and Census points. |
| [Growth feasibility](growth-feasibility/) | [Held-out aneurysm forecasts](growth-feasibility/aneurysm.md). Compare two noisy measurements under different population assumptions. | `python research/growth-feasibility/two_scan.py` uses synthetic data only. |
| [Productive capacity](productive-capacity/) | [Copper delays and software review capacity](productive-capacity/production.md). Compare software costs across industries and [simulate linked queues](productive-capacity/worlds.md) with `just worlds` (Python and Lean, synthetic inputs). | `just collections sql --collection production-v1 < research/productive-capacity/cost.sql` with the BEA cache. |
| [Domestic output](domestic-output/) | Compare trade reversals with production evidence. | `uv run --locked python research/domestic-output/domestic_output.py .local/collections --check` with Atlas, minerals and the production archive. |
| [Company evidence](company-evidence/) | [Air releases](company-evidence/air.md) with `just verify-air` and the private TRI 2024 file. [Registry links](company-evidence/registries.md) and [shared errors](company-evidence/votes.md) with `just verify-registries` using the private registry and collection caches. [Address roles](company-evidence/places.md) with the original procurement, GLEIF and trademark archives. [Remove reported suppliers](company-evidence/network.md) with `just verify-company-network` using three databases and the subaward ZIP. Check [shared correspondence](company-evidence/correspondence.md) and compare trademark applicants, legal entities and reported Defense country fields. | Follow the [offline checks](company-evidence/#replay) with four collections. |
| [Grant follow-up](grant-traces/) | [Trace one paper](grant-traces/#follow-one-paper), [test 100 reviews](grant-traces/transfer.md) and [compare ledgers](grant-traces/differences.md). | `just verify-funding "$FUNDING"` with [local funding tables](../data/funding/) and two PMID-year extracts. |
| [Second reads](second-read/) | [Sequential review on Collab-CXR](second-read/stream.md). [Learn when to stop](second-read/allocation.md#replay) with the same locked input, compare ten rereads per radiologist, a [two-stage queue](second-read/decisions.md) and the [count of readers vs sessions](second-read/units.md). | `just verify-reads` with [Collab-CXR](second-read/#replay). `python3 research/second-read/capacity.py` with Git alone. |
| [Early warning](early-warning/) | [Compare the paper and registry searches](early-warning/policy.md) and inspect the [cohort counts](early-warning/cohorts.md). | `just verify-trials` for the registry. `just verify-policy` uses both registry snapshots and private paper extracts. `just logic` for proofs. |
| [A language for research agents](agent-language/) | [Replay 12,386 table claims](agent-language/tables.md#replay) with TabFact and `python research/agent-language/table_scores.py`. [Check 6,123 more](agent-language/lookup.md#replay) with the same archive. Test [480 controlled statements](agent-language/cohort-results.md) and audit links between papers. | `just verify-cohorts` for saved baseline tables and decisions. `just verify-agents` with the recorded searches and two Crossref snapshots. |
| [Evidence frontier](evidence-frontier/) | Compare search policies, trial relationships, Bayesian borrowing and forecasts using four sources. | `just verify-evidence` with the [saved extracts](evidence-frontier/#build-the-full-study). |
| [Statistical checks](statistical-checks/) | Inspect estimates, intervals and p-values. [Trace nine large percentage gaps](statistical-checks/percentages.md) back to the articles. | `just verify-numbers` with Git alone. `just verify-warehouse "$PUBMED_ROOT"` with the native databases. |
| [Cholangiocarcinoma](cholangiocarcinoma/) | [Check follow-up](cholangiocarcinoma/lag.md#replay) using `python research/cholangiocarcinoma/lag.py` with Git alone. Compare search definitions and [trace one shared estimate](cholangiocarcinoma/shared-data.md) through five reports. | `python3 research/cholangiocarcinoma/cell_check.py` with Git alone. The warehouse command above also checks this study's SQL. |

## Experiments that need no downloads

| Study | What to try | Run from the root |
| --- | --- | --- |
| [Micromachines](micromachines/) | Trace six linked reports, [check federal award links](micromachines/bench.md), [recover hidden motion](micromachines/measurement.md) and [test which reading to skip](micromachines/fork.md). [Calibrate the shortcut](micromachines/rare.md#replay) with `python research/micromachines/rare_score.py`. | `just verify-motion` with Git alone. Live grant checks are optional. |
| [Value of information](value-of-information/) | [Reserving the last slot](value-of-information/slots.md). Compare exact, greedy and learned decisions on synthetic problems, including a [late shipment](../data/supply-chain/). | `just decisions` |
| [Shared vehicle](early-warning/spillover.md) in Early warning | Check when saving one long delivery can delay three others. | `python3 research/early-warning/spillover.py` |

## Reuse and extend

Run `just replay lab-v1` for the first [frozen release](../releases/). Use `just replay lab-v1 reads` to check a single saved study or `just replay lab-v1 saved` for all nine. The commands below use the current checkout.

With [versioned DuckDB inputs](../data/marts/) under `.local/marts/`, `just verify-marts` checks the PubMed summary tables and two grant studies. `just verify-queries` checks all 17 PubMed queries. To run one with the study's chosen version, use `just study-sql research/cholangiocarcinoma/timeline.sql`.

- `just verify-public` checks the public notebook, coverage of the graphs, tracker decisions, count arithmetic, schedules and review planning with only Python's standard library.
- `just qa` checks the public code and small examples without research data. `just docs` checks local links and the study index. `just --list` gives the available commands.
- `just verify-saved` runs nine checks for clinical search, replication, transit, trials, surveillance papers, agent searches, cohort claims, evidence and second reads at their default private paths. Each study's guide explains its inputs. These replays issue no provider requests. The larger [warehouse](../data/pubmed/) and [proof tools](early-warning/#reproduce-the-checks) have their own commands.
- [Connect papers and data releases](../frontier/#connect-papers) in SQLite. With the local library installed, `just verify-citations` checks the published IDs and citation directions. Export only reviewed links and aggregate checks. [Independent review](question-search/review.md) needs two readers. Leave unavailable judgments open.
- Put each new study in one folder here, private inputs in `.local/`, shared input recipes under [data](../data/) and general reasoning under [concepts](../concepts/).
