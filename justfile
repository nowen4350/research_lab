# Run the offline checks after installing the locked environment.
qa: audit _scratch
    uv sync --locked
    uv run --locked python frontier/check_docs.py
    uv run --locked python frontier/knowledge.py check
    uv run --locked ruff format --check data frontier papers proofs/dependencies.py research
    uv run --locked ruff check --no-cache data frontier papers proofs/dependencies.py research
    TMPDIR="${TMPDIR:-$PWD/.local/tmp}" uv run --locked python -m pytest -q -o tmp_path_retention_policy=failed
    bash -n data/pubmed/sql
    shellcheck data/pubmed/sql

# Detect ignored files in the Git index, including files staged with force.
audit:
    @python3 frontier/check_tree.py

# Check the study index and local Markdown files, section links and cross-references.
docs:
    @uv run --locked python frontier/check_docs.py

# Trace evidence, model assumptions and Lean dependencies from the Git file list.
[positional-arguments]
knowledge *args="check":
    @uv run --locked python frontier/knowledge.py "$@"

# Reconstruct the public graph and exercise breakages, challenges and corrections.
verify-knowledge:
    UV_NO_DEV=0 uv run --locked --offline python frontier/knowledge.py check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q frontier/test_knowledge.py

# List private DuckDB inputs and row counts from their public locks.
marts:
    @uv run --locked python -m data.marts list

# Print the relative files to copy for just one version.
mart-files name:
    @uv run --locked python -m data.marts files {{quote(name)}}

# Build a locked version locally. Warm builds need no source directory.
build-mart name root source="":
    @uv run --locked python -m data.marts build {{quote(name)}} {{quote(root)}} {{if source == "" { "" } else { quote(source) } }}

# Query one version with a SELECT or WITH statement from a file, stdin or a string.
sql name root=".local/marts" query="":
    @uv run --locked python -m data.marts sql {{quote(name)}} {{quote(root)}} {{if query == "" { "" } else { "-c " + quote(query) } }}

# Use the database version registered by this study for this query.
study-sql file root=".local/marts" version="v1":
    @uv run --locked python -m research.queries {{quote(root)}} --run {{quote(file)}} --version {{quote(version)}}

# Compare every registered PubMed query with the corresponding native warehouse result.
verify-queries root=".local/marts" version="v1":
    @uv run --locked python -m research.queries {{quote(root)}} --check --version {{quote(version)}}

# Check eight PubMed summaries, two grant cohorts, differences and frozen decisions.
verify-marts root=".local/marts":
    uv run --locked python data/pubmed/summary_tables.py {{quote(root)}} --marts --check
    uv run --locked python research/grant-traces/verify_marts.py {{quote(root)}}

# Replay a published Git tree with its original SQL, helpers and pinned inputs.
replay version check="public" external="":
    @python3 research/release.py replay {{quote(version)}} {{quote(check)}} {{quote(external)}}

# Check every pinned recipe and show which inputs its replay needs.
releases:
    @python3 research/release.py list

# Verify the private copies named by all releases in a single SHA-256 directory.
verify-archive store=".local/releases/sha256":
    @python3 research/release.py verify-archive {{quote(store)}}

# With the local paper library installed, verify graph IDs and recorded citation directions.
verify-citations:
    uv run --locked python frontier/check_papers.py

# Reproduce the second-read comparison with a pinned local copy of Collab-CXR.
verify-reads run=".local/second-read":
    uv run --locked python research/second-read/cxr_replay.py {{quote(run)}} --check
    uv run --locked python research/second-read/workload.py {{quote(run)}} --check
    uv run --locked python research/second-read/reader_units.py {{quote(run)}} --check
    python3 research/second-read/capacity.py

verify-repeat-control:
    python3 research/second-read/repeat_control.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/second-read/test_repeat_control.py

verify-repeat-control-data root=".local/second-read-control/v1":
    python3 research/second-read/repeat_control.py --replay {{quote(root)}}

verify-peer-vote:
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/second-read/test_peer_vote.py

verify-peer-vote-data root=".local/second-read":
    uv run --locked --offline python research/second-read/peer_vote.py {{quote(root)}} --check

# Replay both clinical searches and verify their nine- and 27-pair review plans offline.
verify-search run=".local/question-search":
    python3 research/question-search/score.py {{quote(run)}}/inputs {{quote(run)}}/predictions.json {{quote(run)}}/grades --check --budget
    python3 research/question-search/score.py {{quote(run)}}/inputs {{quote(run)}}/transfer/predictions.json {{quote(run)}}/grades --transfer --check --budget
    python3 research/question-search/review.py --verify {{quote(run)}}/inputs {{quote(run)}}/predictions.json {{quote(run)}}/grades
    python3 research/question-search/transfer_review.py --verify {{quote(run)}} --check

# Check the frozen replication forecasts, held-out scores and all seven-item lists.
verify-replication run=".local/replication":
    python3 research/replication/grade.py {{quote(run)}} --check
    python3 research/replication/diagnose.py {{quote(run)}} --check

# Replay the saved literature and trial analysis without touching prior outputs.
verify-evidence run=".local/evidence-frontier":
    python3 research/evidence-frontier/analyze.py {{quote(run)}} --check

# Verify the response to every possible departure signal before scoring the fixed schedule.
verify-transit run=".local/transit":
    python3 research/transit/alert_scores.py {{quote(run)}} --check

# Recompute hidden motion, fork decisions and minimum waiting times under error limits.
verify-motion:
    python3 research/micromachines/awards.py
    python3 research/micromachines/motion.py --check
    python3 research/micromachines/fork_scores.py --check
    python3 research/micromachines/limits.py --check

# Check the printed counts and compatible rounding ranges without a warehouse.
verify-numbers:
    python3 research/cholangiocarcinoma/cell_check.py
    python3 research/statistical-checks/ratios.py

# Recheck the original PubMed searches and two recorded Crossref comparisons offline.
verify-agents run=".local/agent-language/study" cohort=".local/evidence-frontier/cohort.jsonl.gz":
    python3 research/agent-language study {{quote(cohort)}} --check
    python3 research/agent-language/direct.py {{quote(run)}} {{quote(cohort)}} --check --brief
    python3 research/agent-language/allocation.py {{quote(run)}} {{quote(cohort)}} --check --brief

# Verify the original controlled sentences and report the later wording change separately.
verify-cohorts run=".local/agent-language/cohorts":
    python3 research/agent-language/cohort_scores.py {{quote(run)}} --check
    python3 research/agent-language/escalation.py {{quote(run)}} --check

# Confirm the saved trial population and arm screen without requesting registry data.
verify-trials cache=".local/early-warning/registry.json":
    python3 research/early-warning/screen.py {{quote(cache)}} --check --brief

# Check local surveillance searches and compare registration links from two registry extracts.
verify-policy run=".local/early-warning" evidence=".local/evidence-frontier":
    python3 research/early-warning/policy_search.py {{quote(run)}}/policy/policy-input.json --check
    python3 research/early-warning/policy_links.py {{quote(run)}} {{quote(evidence)}} --check

# Replay the studies that use small private extracts in their default locations.
verify-saved: verify-search verify-replication verify-transit verify-trials verify-policy verify-agents verify-cohorts verify-evidence verify-reads

# Rebuild the public notebook and examples with Python alone, without any private data.
verify-public: verify-motion verify-numbers
    python3 frontier/render.py --check
    python3 research/second-read/capacity.py
    python3 research/early-warning/spillover.py
    python3 research/question-search/transfer_review.py --check

# Use an installed warehouse to compare eight tables and the parser against saved intervals.
verify-warehouse root:
    uv run --locked python data/pubmed/summary_tables.py {{quote(root)}} --check --reparse

# Verify the 2016 grant cohort with the private funding cache and saved publication years.
verify-grants root:
    uv run --locked python research/grant-traces/grant_study.py {{quote(root)}} --check

# Recreate both 100-project lists and compare the digest before examining later links.
verify-grant-plan root: (verify-grants root)
    uv run --locked python research/grant-traces/funding_review.py {{quote(root)}} --check

# Verify the frozen choices first, then grade and cross-check both outcomes.
verify-grant-review root: (verify-grant-plan root)
    uv run --locked python research/grant-traces/grant_study.py {{quote(root)}} --year 2019 --check
    uv run --locked python research/grant-traces/grade_review.py {{quote(root)}} --check

# Compare the expanded Treasury codes with every original grant result.
verify-grant-refresh root:
    uv run --locked python research/grant-traces/compare_readers.py {{quote(root)}}

# Check both annual ledgers, signed differences and adjacent fiscal years.
verify-grant-amounts root:
    uv run --locked python research/grant-traces/funding_amounts.py {{quote(root)}} --check

# Trace one paper locally. Supply a reviewed evidence file to include other sources.
grant-trail root pmid reviewed="":
    uv run --locked python research/grant-traces/grant_trail.py {{quote(root)}} {{quote(pmid)}} {{if reviewed == "" { "" } else { "--reviewed " + quote(reviewed) } }}

# Verify all corrected partitions, the two study years and a cross-agency paper.
verify-funding root: (verify-grant-refresh root) (verify-grant-amounts root)
    uv run --locked python -m data.funding.inventory {{quote(root)}} --check
    uv run --locked python research/grant-traces/grant_trail.py {{quote(root)}} 37122368 --check

# Replay synthetic queues, decisions and transport, then check five Lean theorems.
worlds:
    cd research/productive-capacity && python3 worlds.py && python3 leadtime.py && lean Worlds.lean

# Enumerate idle and busy schedules and replay the published trade comparison on fixtures.
verify-capital:
    python3 research/productive-capacity/capital.py
    python3 research/productive-capacity/validation.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/productive-capacity/test_capital.py research/productive-capacity/test_income.py research/productive-capacity/test_validation.py research/export-entry/test_breadth.py

# Rebuild both levels and both units of the US–China comparison from Atlas v18.
verify-breadth root=".local/collections":
    ATLAS_COLLECTIONS={{quote(root)}} uv run --locked --offline python research/export-entry/breadth.py --check

# Check the shared Mathlib library and its declared axiom dependencies.
verify-proofs:
    cd proofs/vendor && sha256sum --check SHA256SUMS
    cd proofs && lake build && lake env lean Audit.lean && lake env lean CheckPeak.lean
    cd proofs && lake env lean CheckRentals.lean
    cd proofs && lake env lean CheckRemedy.lean
    cd proofs && lake env lean CheckLeverage.lean
    cd proofs && lake env lean CheckContinuity.lean
    cd proofs && lake env lean CheckTradeStop.lean
    cd proofs && lake env lean CheckReallocation.lean
    cd proofs && lake env lean CheckAdvantage.lean
    cd proofs && lake env lean CheckSummer.lean
    cd proofs && lake env lean CheckSupplyReview.lean
    python3 research/reallocation/compile_monitor.py
    cd proofs && lake env lean CheckMonitor.lean
    cd proofs && lake env lean CheckRedirect.lean
    cd proofs && lake env lean CheckCommitment.lean
    cd proofs && lake env lean CheckStop180.lean
    cd proofs && lake env lean CheckScarceInputs.lean
    cd proofs && lake env lean CheckAutonomy.lean
    cd proofs && lake env lean CheckVintage.lean
    cd proofs && lake env lean CheckPayments.lean
    cd proofs && lake env lean CheckPressure.lean
    cd proofs && lake env lean CheckGrowth.lean
    cd proofs && lake env lean CheckControllers.lean
    cd proofs && lake env lean CheckGridService.lean
    cd proofs && lake env lean CheckBargain.lean
    cd proofs && lake env lean CheckRepricing.lean
    cd proofs && lake env lean CheckHostPanels.lean
    cd proofs && lake env lean CheckFirmEvidence.lean
    cd proofs && lake env lean CheckUpgrade.lean
    cd proofs && lake env lean CheckWindowUnits.lean
    cd proofs && lake env lean CheckWindowLoss.lean
    cd proofs && lake env lean CheckForum.lean
    cd proofs && lake env lean CheckShiftingPower.lean
    cd proofs && lake env lean CheckQueueEntry.lean
    cd proofs && lake env lean CheckActiveLines.lean
    cd proofs && lake env lean CheckSoftwareInputs.lean
    cd proofs && lake env lean CheckCollective.lean
    cd proofs && lake env lean CheckOutside.lean
    cd proofs && lake env lean CheckAgency.lean
    cd proofs && lake env lean CheckAsiaIndex.lean
    cd proofs && lake env lean CheckFactoryLoop.lean
    cd proofs && lake env lean CheckCopyOutput.lean
    cd proofs && lake env lean CheckThroughput.lean
    cd proofs && lake env lean CheckRobotFleet.lean
    cd proofs && lake env lean CheckBipeds.lean
    cd proofs && lake env lean CheckHumanoids.lean
    cd proofs && lake env lean CheckWorldSignals.lean
    cd proofs && lake env lean CheckOvernight.lean
    cd proofs && lake env lean CheckBuckBoost.lean
    cd proofs && lake env lean CheckPadLoop.lean
    cd proofs && lake env lean CheckTariffChoice.lean
    cd proofs && lake env lean CheckTariffSwaps.lean
    cd proofs && lake env lean CheckTariffDelay.lean
    cd proofs && lake env lean CheckTariffLearning.lean
    cd proofs && lake env lean CheckGrantDepth.lean
    cd proofs && lake env lean CheckResponseBound.lean
    cd proofs && lake env lean CheckSoyCalendar.lean
    cd proofs && lake env lean CheckMagnetOption.lean
    cd proofs && lake env lean CheckCivilReserve.lean
    python3 proofs/dependencies.py --check
    bash proofs/test-audit.sh

# In a fresh release archive, reuse an existing cache for the pinned packages only.
verify-cached-proofs packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    just verify-proofs

# Rebuild the reported quantities from the nine archived operator files.
verify-operators root=".local":
    uv run --locked --offline python research/data-centers/operators.py {{quote(root)}}

# Regenerate links from Lean proof terms, including the standalone studies.
proof-links:
    cd proofs && lake build
    python3 proofs/dependencies.py

verify-transfer:
    cd research/procurement-locality && lean Pooling.lean
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/procurement-locality/test_procurement_transfer.py

verify-worlds: worlds
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/productive-capacity research/growth-feasibility research/procurement-locality

verify-worlds-data root:
    python3 research/productive-capacity/distance.py {{quote(root)}}
    python3 -m data.collections sql --root {{quote(root)}} --collection freight-v1 < research/productive-capacity/freight.sql
    python3 -m data.collections sql --root {{quote(root)}} --collection production-v1 < research/productive-capacity/copper.sql

# Check the arithmetic in Lean and compare finite solutions with SWI-Prolog.
logic:
    python3 research/early-warning/check.py

# Try each investigation with its complete optimal decision tree.
decisions:
    python3 research/value-of-information --trace

# The warehouse checks available space even when the input is a tiny fixture.
_scratch:
    @mkdir -p .local/tmp

# Exercise the PubMed pipeline with invented records in a temporary directory.
pubmed: _scratch
    export TMPDIR="${TMPDIR:-$PWD/.local/tmp}" && cd data/pubmed && uv run --locked python -m warehouse.demo

# Manage compressed, versioned US economic, logistics and health data.
[positional-arguments]
collections *args="check":
    @uv run --locked python -m data.collections "$@"

# Rebuild all six original US inputs in memory without contacting providers.
verify-collections root:
    @uv run --locked python -m data.collections.replay {{quote(root)}}

# Check cached Atlas study aggregates locally. The long refit is opt-in in forecast.md.
verify-atlas-studies root=".local/collections":
    #!/usr/bin/env bash
    set -euo pipefail
    export ATLAS_COLLECTIONS={{quote(root)}}
    study=research/export-entry
    verify_atlas_result() {
        local script="$1" expected="$2"
        shift 2
        uv run --locked --offline python "$study/$script.py" "$@" | cmp - "$study/$expected.json"
        printf '%s matched\n' "$expected"
    }
    uv run --locked --offline python "$study/check_forecast.py"
    verify_atlas_result fixed_fit fixed
    verify_atlas_result transfer_distance transfer
    verify_atlas_result product_leads leads
    verify_atlas_result threshold threshold
    verify_atlas_result persistence persistence
    verify_atlas_result followup_gaps gaps
    verify_atlas_result exporter_groups populations
    verify_atlas_result precision precision
    verify_atlas_result routes route-results --score
    verify_atlas_result lookback lookback
    verify_atlas_result consumer consumer-results --score

# Recompute queue scores, production scenarios and policy checks with Git alone.
verify-frontiers:
    uv run --locked --offline python research/value-of-information/score_slots.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/value-of-information/test_slots.py research/productive-capacity/test_production.py research/second-read/test_stream.py research/procurement-locality/test_holdout.py research/growth-feasibility/test_aneurysm.py

# Read three local databases and the verified subaward ZIP, returning aggregates only.
verify-company-network root=".local/source-cache":
    PYTHONPATH=. uv run --locked --offline python research/company-evidence/network.py {{quote(root)}} --check

# Four selected affiliations in the FY2025 graph. The archived records and external
# collections are separate so the large shared databases remain read-only.
verify-mark-influence:
    UV_NO_DEV=0 PYTHONPATH=. uv run --locked --offline python -m pytest -q research/company-evidence/test_mark_influence.py

verify-mark-influence-data root=".local/mark-influence/v1":
    PYTHONPATH=. uv run --locked --offline python research/company-evidence/mark_influence.py {{quote(root)}}/web

# Compare the scope and competition of two purchases by the same office.
verify-mark-tasks root=".local/mark-influence/v1":
    PYTHONPATH=. uv run --locked --offline python research/company-evidence/mark_tasks.py {{quote(root)}}

verify-mark-recount root=".local/mark-influence/v1":
    PYTHONPATH=. uv run --locked --offline python -u research/company-evidence/mark_recount.py {{quote(root)}}/source

verify-mark-influence-collections root=".local/mark-influence/v1":
    #!/usr/bin/env bash
    set -euo pipefail
    umask 077
    mkdir -p .local/mark-influence/v1
    run=$(mktemp -d .local/mark-influence/v1/build.XXXXXXXX)
    PYTHONPATH=. uv run --locked --offline python -u research/company-evidence/mark_influence.py {{quote(root)}}/web --root {{quote(root)}}/source --build "$run/output"
    cmp "$run/output/results.json" research/company-evidence/mark_results.json

# Rebuild patent-topic rankings and sourced process claims without a network connection.
verify-capabilities root=".local/source-cache":
    PYTHONPATH=. uv run --locked --offline python research/material-paths/patent_topics.py check {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/material-paths/capabilities.py {{quote(root)}} --check

# Offline evidence from additional patent years and three original address archives.
verify-footprint root=".local":
    PYTHONPATH=. uv run --locked --offline python research/material-paths/history.py {{quote(root)}} --check
    PYTHONPATH=. uv run --locked --offline python research/company-evidence/places.py {{quote(root)}}/source-cache --check

# Use cached environmental lists plus the existing procurement and legal entity databases.
verify-registries root=".local":
    PYTHONPATH=. uv run --locked --offline python research/company-evidence/registry_study.py {{quote(root)}} --check
    PYTHONPATH=. uv run --locked --offline python research/company-evidence/votes.py {{quote(root)}}/source-cache --check

verify-air root=".local":
    PYTHONPATH=. uv run --locked --offline python research/company-evidence/air.py {{quote(root)}} --check

verify-observability root=".local":
    #!/usr/bin/env bash
    set -euo pipefail
    export PYTHONPATH=.
    study=research/observability
    for job in imaging signals metal portfolios; do
        uv run --locked --offline python "$study/$job.py" {{quote(root)}} score | diff - "$study/$job.json"
        echo "$job matched"
    done

verify-observation-graph:
    #!/usr/bin/env bash
    set -euo pipefail
    uv run --locked --offline python research/observability/observe.py examples | diff - research/observability/decisions.json

verify-observation-costs:
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/observability/test_observation_costs.py

# Recompute energy and equipment scenarios from the public aggregates and test the graph.
verify-datacenter-model:
    uv run --locked --offline python research/data-centers/supply.py
    uv run --locked --offline python research/data-centers/buildout.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/data-centers

# Optional metadata discovery replay with the private arXiv Markdown library.
verify-datacenter-papers root:
    uv run --locked --offline python research/data-centers/paper_check.py {{quote(root)}}

# Read the saved generator vintages, hourly reports and first-party disclosures.
verify-data-centers root=".local":
    uv run --locked --offline python research/data-centers/schedule.py {{quote(root)}}
    uv run --locked --offline python research/data-centers/pipeline.py {{quote(root)}}
    uv run --locked --offline python research/data-centers/power_inputs.py {{quote(root)}}
    uv run --locked --offline python research/data-centers/fleet_history.py {{quote(root)}}
    uv run --locked --offline python research/data-centers/supply.py
    uv run --locked --offline python research/data-centers/hours.py {{quote(root)}}
    uv run --locked --offline python research/data-centers/operators.py {{quote(root)}}
    uv run --locked --offline python research/data-centers/build_inputs.py {{quote(root)}}
    uv run --locked --offline python research/data-centers/buildout.py

# Compare utility and gas forecasts, then run the 2027 energy scenarios.
verify-capacity-2027:
    uv run --locked --offline python research/data-centers/opening_output.py
    uv run --locked --offline python research/data-centers/utility_track.py
    uv run --locked --offline python research/data-centers/gas_schedule.py
    uv run --locked --offline python research/data-centers/build_pace.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/data-centers/test_build_pace.py research/data-centers/test_opening_output.py

# Rebuild the inputs from archived November plans, later outcomes and disclosures.
verify-capacity-2027-data root=".local":
    uv run --locked --offline python research/data-centers/calendar_fleet.py {{quote(root)}}
    uv run --locked --offline python research/data-centers/opening_output.py {{quote(root)}}
    uv run --locked --offline python research/data-centers/outlook_inputs.py {{quote(root)}}
    uv run --locked --offline python research/data-centers/utility_track.py {{quote(root)}}
    uv run --locked --offline python research/data-centers/power_inputs.py {{quote(root)}}
    uv run --locked --offline python research/data-centers/gas_schedule.py
    uv run --locked --offline python research/data-centers/build_pace.py

verify-capacity-2027-papers root:
    uv run --locked --offline python research/data-centers/paper_check.py {{quote(root)}} --turbines

# Check the national model, utility comparison, fleet estimates and frozen predictions.
verify-construction:
    uv run --locked --offline python research/data-centers/meter.py
    uv run --locked --offline python research/data-centers/next_supply.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/data-centers/test_construction.py research/data-centers/test_meter.py research/data-centers/test_next_supply.py

# National chart extraction needs Pillow only for these pinned images.
verify-construction-data root=".local":
    uv run --locked --offline python research/data-centers/utility_track.py {{quote(root)}}
    uv run --locked --offline python research/data-centers/meter.py
    uv run --locked --offline python research/data-centers/next_supply.py {{quote(root)}}
    uv run --locked --offline --with pillow==13.0.0 python research/data-centers/construction.py {{quote(root)}}

# Reconcile GPU sales scenarios, factory calendars and generator loading from Git.
verify-equipment:
    uv run --locked --offline python research/data-centers/gpu_power.py
    uv run --locked --offline python research/data-centers/ramp_output.py
    uv run --locked --offline python research/data-centers/power_gate.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/data-centers/test_equipment.py research/data-centers/test_ramp_output.py

# Read the generator and monthly fuel files once for both plant cohorts.
verify-equipment-data root=".local":
    uv run --locked --offline python research/data-centers/equipment_inputs.py {{quote(root)}}
    uv run --locked --offline python research/data-centers/cc_dispatch.py {{quote(root)}}
    uv run --locked --offline python research/data-centers/gpu_power.py
    uv run --locked --offline python research/data-centers/power_gate.py

verify-equipment-papers root:
    uv run --locked --offline python research/data-centers/paper_check.py {{quote(root)}} --equipment

# Check the broker counts, benchmark comparisons and revenue ceiling from Git.
verify-gpu-market:
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/data-centers/test_gpu_market.py

# Rebuild the aggregates from archived public pages and daily settlements.
verify-gpu-market-data root=".local":
    uv run --locked --offline python research/data-centers/gpu_market.py {{quote(root)}}
    uv run --locked --offline python research/data-centers/rental_prices.py {{quote(root)}}
    uv run --locked --offline python research/data-centers/rental_prices.py {{quote(root)}} --matched

verify-policy-signals:
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/policy-signals/test_policy_records.py

verify-policy-signals-data root=".local":
    uv run --locked --offline python research/policy-signals/policy_records.py --check {{quote(root)}}/policy-signals/v1

verify-policy-translations root=".local":
    uv run --locked --offline python research/policy-signals/translation_check.py {{quote(root)}}

# Score frozen recall pairs and exercise independent trajectory and overlap checks.
verify-remedy-time:
    @for name in remedy_score remedy_checks; do uv run --locked --offline python "research/remedy-time/$name.py" || exit 1; done
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/remedy-time

# Rebuild the sampling frame and completion rows, then check the route evidence.
verify-remedy-time-data root=".local":
    @for name in remedy_score remedy_checks; do uv run --locked --offline --with cryptography==51.0.1 python "research/remedy-time/$name.py" --check {{quote(root)}}/remedy-time/v1 || exit 1; done

# Read the published summaries and exercise the small counterexamples.
verify-constraint-tests:
    @for name in queue_power queue_curve daily_score daily_diagnostics launch pumps renewals policy ownership; do uv run --locked --offline python "research/constraint-tests/$name.py" || exit 1; done
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/constraint-tests

# Recompute using the 78 new inputs and five files shared with the hourly study.
verify-constraint-tests-data root=".local":
    @for name in queue_power queue_curve; do uv run --locked --offline python "research/constraint-tests/$name.py" --check {{quote(root)}}/delivery-frontier/v1 || exit 1; done
    @for name in daily_score daily_diagnostics; do uv run --locked --offline python "research/constraint-tests/$name.py" --check {{quote(root)}}/constraint-tests/v1/composition || exit 1; done
    @for name in launch pumps renewals policy ownership; do uv run --locked --offline --with cryptography==51.0.1 python "research/constraint-tests/$name.py" --check {{quote(root)}}/constraint-tests/v1 || exit 1; done

# External archives are supplied explicitly. The daily experiment needs the full job archive.
verify-constraint-originals root=".local":
    uv run --locked --offline python research/constraint-tests/daily_score.py --originals {{quote(root)}}/constraint-tests/originals/v1 {{quote(root)}}/delivery-frontier/originals/v1
    uv run --locked --offline python research/delivery-frontier/dd_hours.py --verify-sources {{quote(root)}}/delivery-frontier/originals/v1

# Delivery, acceptance and system load. Every public calculation runs without downloads.
verify-delivery-frontier:
    @for chapter in timing bids factory china grid hours; do uv run --locked --offline python "research/delivery-frontier/dd_${chapter}.py" || exit 1; done
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/delivery-frontier

# The PDF reader needs its optional provider for the utility bid documents.
verify-delivery-frontier-data root=".local":
    @for chapter in timing factory china grid; do uv run --locked --offline python "research/delivery-frontier/dd_${chapter}.py" --check {{quote(root)}}/delivery-frontier/v1/"$chapter" || exit 1; done
    uv run --locked --offline --with cryptography==51.0.1 python research/delivery-frontier/dd_bids.py --check {{quote(root)}}/delivery-frontier/v1/bids
    uv run --locked --offline python research/delivery-frontier/dd_hours.py --check {{quote(root)}}/delivery-frontier/v1

verify-delivery-grid originals:
    uv run --locked --offline python research/delivery-frontier/dd_grid.py --verify-sources {{quote(originals)}}
    uv run --locked --offline python research/delivery-frontier/dd_hours.py --verify-sources {{quote(originals)}}

verify-project-2025:
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/project-2025/test_project_2025.py

verify-project-2025-data root=".local":
    uv run --locked --offline python research/project-2025/project_2025.py --check {{quote(root)}}/project-2025/v1

verify-mandate-comparison:
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/mandate-comparison/test_mandates.py

verify-mandate-comparison-data root=".local":
    uv run --locked --offline python research/mandate-comparison/mandates.py --check {{quote(root)}}

verify-assembly:
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/domestic-output/test_vehicle_assembly.py

verify-assembly-data root=".local":
    python3 research/domestic-output/vehicle_assembly.py {{quote(root)}}

verify-physical:
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/domestic-output/test_physical.py

verify-physical-data root=".local":
    uv run --locked --offline python research/domestic-output/physical.py {{quote(root)}}

verify-producers:
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/domestic-output/test_producers.py

verify-producers-data root=".local/domestic-output/producers":
    python3 research/domestic-output/producers.py {{quote(root)}}

verify-epd-materials:
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/domestic-output/test_epd_materials.py
    python3 research/domestic-output/epd_materials.py

verify-epd-materials-data root=".local/epd-materials/sources":
    uv run --locked --offline --with cryptography==51.0.1 python research/domestic-output/epd_materials.py --sources {{quote(root)}}

# The public stress test uses only the committed scenarios. The inventory replay is offline.
verify-robot-scenarios:
    PYTHONPATH=. uv run --locked --offline python research/production-graph/study_replay.py

verify-robot-magnets:
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/production-graph/test_magnet_hours.py

verify-robot-magnets-data root=".local/robot-magnets/pinned":
    uv run --locked --offline python research/production-graph/magnet_hours.py --sources {{quote(root)}}

verify-robot-lifetimes:
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/production-graph/test_roomba_lifetimes.py

verify-robot-lifetimes-data root=".local/robot-lifetimes/pinned":
    uv run --locked --offline python research/production-graph/roomba_lifetimes.py --repairs {{quote(root)}}/openrepair-202607.csv | diff - research/production-graph/roomba-lifetimes-results.json
    uv run --locked --offline --with cryptography==51.0.1 python research/production-graph/roomba_lifetimes.py --sources {{quote(root)}}

verify-production-graph root=".local":
    PYTHONPATH=. uv run --locked --offline python research/production-graph/study_replay.py {{quote(root)}}

# Check the public fixed-design model or the kit against its source papers and schematics.
verify-component-model:
    PYTHONPATH=. uv run --locked --offline python research/production-graph/study_replay.py --kit

verify-robot-parts root=".local":
    PYTHONPATH=. uv run --locked --offline python research/production-graph/study_replay.py --kit {{quote(root)}}

# Test the search on synthetic transactions and check the published aggregates.
verify-brand-rules:
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/production-graph/test_brands.py

# Compare transaction text with recipient labels in equal six-month windows.
verify-brand-mentions root=".local":
    PYTHONPATH=. uv run --locked --offline python research/production-graph/brand_read.py {{quote(root)}}

# Separate exploratory check on repeated wording, with the same locked ZIPs.
verify-description-coverage root=".local":
    PYTHONPATH=. uv run --locked --offline python research/production-graph/description_coverage.py {{quote(root)}}

# Verify the published results without downloading data.
verify-trade-stop:
    PYTHONPATH=. uv run --locked --offline python research/trade-stop/replay_trade.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/trade-stop

# Search under the isolated solver lock and check the integer certificates.
verify-redirect:
    OPENBLAS_NUM_THREADS=1 uv run --locked --offline --script research/trade-stop/redirect.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/trade-stop/test_redirect.py

# Allow the delay to respond to the award and vary who accepts the extra order.
verify-award-selection:
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/trade-stop/test_award_selection.py

# Print scenario, true mass, false mass and probability. Optional args: sample N SEED.
[positional-arguments]
posterior *args:
    @cd proofs && lake exe posterior "$@"

# Run without the private observation archive.
verify-stop180:
    PYTHONPATH=. uv run --locked --offline --script research/trade-stop/stop180.py
    python3 research/trade-stop/solar_battery.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/trade-stop/test_stop180*.py research/trade-stop/test_solar_battery.py

verify-stop180-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/trade-stop/stop180_sources.py {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline --script research/trade-stop/stop180.py --data {{quote(root)}}

verify-cached-stop180 packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.ExportPause && lake env lean CheckStop180.lean

verify-bottlenecks:
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/bottlenecks.py --check
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/labor180.py --check
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/food180.py --check
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/scarce180.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/productive-capacity/test_bottlenecks.py research/productive-capacity/test_labor180.py research/productive-capacity/test_food180.py research/productive-capacity/test_scarce180.py

verify-bottlenecks-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/bottlenecks.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/labor180.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/food180.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/scarce180.py --root {{quote(root)}}

verify-cached-bottlenecks packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.ScarceInputs && lake env lean CheckScarceInputs.lean

verify-autonomy:
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/autonomy.py --check
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/adobe.py --check
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/robotics.py --check
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/sim_replay.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/productive-capacity/test_autonomy.py research/productive-capacity/test_adobe.py research/productive-capacity/test_robotics.py research/productive-capacity/test_sim_replay.py

verify-autonomy-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/autonomy.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/adobe.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/robotics.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/sim_replay.py --root {{quote(root)}}

verify-cached-autonomy packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.Autonomy && lake env lean CheckAutonomy.lean

verify-vintage:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/vintage.py --check
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/robot_trade.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_vintage.py research/capital-worlds/test_robot_trade.py

# Delivery by a deadline when lines can spend time making copies.
verify-history-capacity:
    PYTHONPATH=. uv run --locked --offline python research/leverage/history_capacity.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_history_capacity.py

verify-history-capacity-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/history_capacity.py --root {{quote(root)}}

# Joint record of receipt, translation, approval and dispatch.
verify-decision-records:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/decision_records.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_decision_records.py

verify-decision-records-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/decision_records.py --root {{quote(root)}}

# Inverse choices in a US-China tariff study.
verify-tariff-choice:
    PYTHONPATH=.:research/capital-worlds uv run --locked --offline python research/capital-worlds/tariff_choice.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_tariff_choice.py

verify-tariff-choice-data root=".local":
    PYTHONPATH=.:research/capital-worlds uv run --locked --offline python research/capital-worlds/tariff_choice.py --root {{quote(root)}}

# Chinese product choices, conditional on the 2018 list and sector.
verify-tariff-test:
    PYTHONPATH=.:research/capital-worlds uv run --locked --offline python research/capital-worlds/tariff_score.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_tariff_rank.py

verify-tariff-test-data root=".local":
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds uv run --locked --offline --with numpy==2.5.5 python research/capital-worlds/tariff_score.py --root {{quote(root)}}

# Which of the product conflicts predate the formal filing channel?
verify-tariff-calendar:
    PYTHONPATH=.:research/capital-worlds uv run --locked --offline python research/capital-worlds/tariff_calendar.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_tariff_calendar.py

verify-tariff-calendar-data root=".local":
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds uv run --locked --offline --with numpy==2.5.5 python research/capital-worlds/tariff_calendar.py --root {{quote(root)}}

# Private simultaneous actions with public learning and deviation bounds.
verify-tariff-tree:
    uv run --locked --offline python research/capital-worlds/tariff_tree.py --rebuild
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_tariff_tree.py

# Can buyer reports beat the family control? Include numerical tests.
verify-tariff-game:
    PYTHONPATH=.:research/capital-worlds uv run --locked --offline python research/capital-worlds/tariff_game.py
    PYTHONPATH=.:research/capital-worlds uv run --locked --offline python research/capital-worlds/tariff_game_challenge.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_tariff_game.py
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds UV_NO_DEV=0 uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python -m pytest -q research/capital-worlds/tariff_game_exercise.py

verify-tariff-game-data root=".local":
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python research/capital-worlds/tariff_game_challenge.py --root {{quote(root)}}

# Held-list filings, approvals and statements. Refit only on the sealed private inputs.
verify-filing-signals:
    PYTHONPATH=.:research/capital-worlds uv run --locked --offline python research/capital-worlds/filing_study.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_filing_*.py
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds UV_NO_DEV=0 uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python -m pytest -q research/capital-worlds/filing_exercise.py

verify-filing-signals-data root=".local":
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python research/capital-worlds/filing_assignment_check.py --root {{quote(root)}}
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python research/capital-worlds/filing_study.py --root {{quote(root)}}

# Matched motor sets, bidding for a shared campaign and the stop rule.
verify-magnets:
    python3 research/capital-worlds/magnets.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_magnet_case.py research/capital-worlds/test_magnet_market.py

verify-magnets-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/magnets.py --inputs {{quote(root)}}/world-resolution/v1/input

# Supplier objections, alternative orders and simultaneous steel deliveries.
verify-objection-supply:
    PYTHONPATH=.:research/capital-worlds uv run --locked --offline python research/capital-worlds/objection_study.py --check
    UV_NO_DEV=0 PYTHONPATH=.:research/capital-worlds uv run --locked --offline python -m pytest -q research/capital-worlds/test_objection_*.py
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds UV_NO_DEV=0 uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python -m pytest -q research/capital-worlds/objection_exercise.py

verify-objection-supply-data root=".local":
    mkdir -p .local/objection-supply/v1 .local/tmp
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 TMPDIR="$PWD/.local/tmp" PYTHONPATH=.:research/capital-worlds uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python research/capital-worlds/objection_study.py --rebuild --root {{quote(root)}} --work "$(mktemp -d .local/objection-supply/v1/replay.XXXXXXXX)"

# Recovering missing answers after fixing applicant and product grants.
verify-grant-depth:
    uv run --locked --offline python research/capital-worlds/grant_depth.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_grant_depth.py

verify-grant-depth-data root=".local":
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python research/capital-worlds/grant_depth.py --root {{quote(root)}}

# Information from timing a tariff. The deep calculation uses exact integer masses.
verify-tariff-learning:
    uv run --locked --offline python research/capital-worlds/tariff_learning.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_tariff_learning.py

verify-tariff-learning-deep:
    uv run --locked --offline python research/capital-worlds/tariff_learning.py --deep

# Chinese shipment losses and foreign offsets. Numerical exercises use the cached stack.
verify-trade-signal:
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python research/capital-worlds/trade_signal_replay.py
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds UV_NO_DEV=0 uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python -m pytest -q research/capital-worlds/trade_signal*exercise.py

verify-trade-signal-data root=".local":
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python research/capital-worlds/trade_signal_replay.py --root {{quote(root)}}/tariff-test/v1 --supplements {{quote(root)}}/trade_signal/v1

# Reconstruct Chinese and Canadian tariff choices on the dated menus.
verify-retaliation-transfer:
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds uv run --locked --offline python research/capital-worlds/retaliation_replay.py
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds UV_NO_DEV=0 uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python -m pytest -q research/capital-worlds/test_retaliation_*.py

verify-retaliation-transfer-data root=".local":
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python research/capital-worlds/retaliation_replay.py --root {{quote(root)}}

# How much could tuning common concession parameters change the result?
verify-response-bound:
    uv run --locked --offline python research/capital-worlds/response_bound.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_response_bound.py

verify-response-bound-data root=".local":
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python research/capital-worlds/response_bound.py --root {{quote(root)}}

# When did Chinese receipts of soybeans catch up, and where did US sales go?
verify-soy-trade:
    PYTHONPATH=.:research/capital-worlds uv run --locked --offline python research/capital-worlds/soy_replay.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_soy_*.py

verify-soy-trade-data root=".local":
    PYTHONPATH=.:research/capital-worlds uv run --locked --offline python research/capital-worlds/soy_replay.py --root {{quote(root)}}

# Recover partial-month bounds and audit masked inspection windows.
verify-calendar-flow:
    uv run --locked --offline python research/capital-worlds/calendar_flow.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_calendar_flow.py

verify-calendar-flow-data root=".local":
    uv run --locked --offline python research/capital-worlds/calendar_flow.py --root {{quote(root)}}

# What did tin mill users receive after the shift in imports?
verify-steel-balance-public:
    mkdir -p .local/tmp
    TMPDIR="$PWD/.local/tmp" PYTHONPATH=.:research/capital-worlds UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_steel_balance*.py

verify-steel-balance root=".local":
    mkdir -p .local/tmp
    TMPDIR="$PWD/.local/tmp" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds uv run --locked --offline python research/capital-worlds/steel_balance.py check --root {{quote(root)}}

# Frozen US steel forecasts, release dates and matched product quantities.
verify-trade-forecast:
    PYTHONPATH=.:research/capital-worlds uv run --locked --offline python research/capital-worlds/trade_forecast.py check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/trade_forecast_test.py

verify-trade-forecast-data root=".local":
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds uv run --locked --offline python research/capital-worlds/trade_forecast.py --root {{quote(root)}}/trade-forecast/v1 replay --rebuild --cutoffs

# Annual regional flows and Brazilian export tonnage.
verify-buyers:
    PYTHONPATH=. uv run --locked --offline python research/leverage/buyers.py

verify-buyers-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/buyers.py --root {{quote(root)}}

# CRS R48960 and the wording of four trade agreements.
verify-hemisphere:
    PYTHONPATH=. uv run --locked --offline python research/leverage/hemisphere.py

verify-hemisphere-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/hemisphere.py --root {{quote(root)}}

# Two return nets, native layout and electrostatic coupling.
verify-pad-loop:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/pad_loop.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_pad_loop.py

verify-pad-loop-data root=".local":
    PYTHONPATH=. OPENBLAS_NUM_THREADS=1 uv run --locked --offline --with olefile==0.47 --with shapely==2.2.0 --with scipy==1.18.1 --with numpy==2.6.0 python research/capital-worlds/pad_loop.py --root {{quote(root)}}

# Converter ripple, capacitor bias and the measured waveform.
verify-proof-bench:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/buck_boost.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_buck_boost.py

verify-proof-bench-data root=".local":
    PYTHONPATH=. uv run --locked --offline --with pillow==13.0.0 python research/capital-worlds/buck_boost.py --root {{quote(root)}}

# One night of physical feedback and an iterative two-player solver.
verify-overnight:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/overnight.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_overnight.py

verify-overnight-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/overnight.py --root {{quote(root)}}

verify-overnight-depth:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/overnight.py --deep

# Separate a policy decision, physical execution and what a receiver can observe.
verify-world-check:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/world_check.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_world_kernel.py research/capital-worlds/test_world_check.py

verify-world-check-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/world_check.py --root {{quote(root)}}

# Endogenize the capacity choice before a vendor names a price.
verify-scale-signal:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/scale_signal.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_scale_signal.py

# Replay the forecast comparison and the market for competing bid information.
verify-robot-game:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/robot_outlook.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_robot_game.py

verify-robot-game-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/robot_outlook.py --root {{quote(root)}}

# Count retained bipedal machines, using only the saved evidence and declared limits.
verify-bipeds:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/bipeds.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_bipeds.py

verify-bipeds-data root=".local":
    PYTHONPATH=. uv run --locked --offline --with cryptography==51.0.1 python research/capital-worlds/bipeds.py --root {{quote(root)}}

# Compare 2030 deployment targets against annual national and shared ceilings.
verify-robot-fleet:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/robot_fleet.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_robot_fleet.py

verify-robot-fleet-data root=".local":
    PYTHONPATH=. uv run --locked --offline --with cryptography==51.0.1 python research/capital-worlds/robot_fleet.py --root {{quote(root)}} --check

verify-vintage-data root=".local":
    PYTHONPATH=. uv run --locked --offline --with cryptography==51.0.1 python research/capital-worlds/vintage.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/robot_trade.py --root {{quote(root)}}

verify-cached-vintage packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.Vintage Studies.RobotTrade && lake env lean CheckVintage.lean

verify-payments:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/payments.py --check
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/markets.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_payments.py research/capital-worlds/test_markets.py

verify-payments-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/payments.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/markets.py --root {{quote(root)}}

verify-cached-payments packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.Payments Studies.Markets && lake env lean CheckPayments.lean

verify-pressure:
    PYTHONPATH=.:research/continuity uv run --locked --offline python research/material-pressure/pressure.py --check
    PYTHONPATH=.:research/continuity uv run --locked --offline python research/material-pressure/recheck.py --check
    PYTHONPATH=.:research/continuity uv run --locked --offline python research/material-pressure/copper.py --check
    PYTHONPATH=.:research/continuity uv run --locked --offline python research/material-pressure/cargo.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/material-pressure/test_pressure.py research/material-pressure/test_copper.py research/material-pressure/test_cargo.py

verify-pressure-data root=".local":
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.:research/continuity uv run --locked --offline --with numpy==2.5.5 python research/material-pressure/pressure.py --root {{quote(root)}}
    PYTHONPATH=.:research/continuity uv run --locked --offline python research/material-pressure/recheck.py --root {{quote(root)}}
    PYTHONPATH=.:research/continuity uv run --locked --offline --with cryptography==51.0.1 python research/material-pressure/copper.py --root {{quote(root)}}
    PYTHONPATH=.:research/continuity uv run --locked --offline --with cryptography==51.0.1 python research/material-pressure/cargo.py --root {{quote(root)}}
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.:research/continuity uv run --locked --offline --with numpy==2.5.5 python research/material-pressure/check_fits.py

verify-cached-pressure packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.WarningBlend Studies.AdjustedWarnings Studies.Copper Studies.Cargo && lake env lean CheckPressure.lean

verify-growth:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/transition.py --check
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/assurance.py --check
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/reproduction.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_transition.py research/capital-worlds/test_reproduction.py

verify-growth-data root=".local":
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. uv run --locked --offline --with scipy==1.18.1 --with numpy==2.5.5 python research/capital-worlds/transition.py --resolve
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. uv run --locked --offline --with scipy==1.18.1 --with numpy==2.5.5 python research/capital-worlds/assurance.py --resolve
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/reproduction.py --root {{quote(root)}}

verify-cached-growth packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.Delivery Studies.GrowthCases && lake env lean CheckGrowth.lean

verify-controllers:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/rondo.py --check
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/execution.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_rondo.py research/capital-worlds/test_execution.py

verify-controllers-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/rondo.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/execution.py --root {{quote(root)}}

verify-cached-controllers packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.RobotDeadline Studies.ExecutionScale && lake env lean CheckControllers.lean

verify-grid:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/power.py --check
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/window.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_power.py research/capital-worlds/test_window.py

verify-grid-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/power.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/window.py --root {{quote(root)}}

verify-cached-grid packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.EasternPower Studies.HourlyService && lake env lean CheckGridService.lean

verify-bargain:
    PYTHONPATH=. uv run --locked --offline python research/material-pressure/coercion.py --check
    PYTHONPATH=. uv run --locked --offline python research/material-pressure/license_demand.py --check
    PYTHONPATH=. uv run --locked --offline python research/material-pressure/shifting.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/material-pressure/test_coercion.py research/material-pressure/test_license_demand.py research/material-pressure/test_shifting.py

verify-bargain-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/material-pressure/coercion.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/material-pressure/license_demand.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/material-pressure/shifting.py --root {{quote(root)}}

verify-cached-bargain packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.ThreatRanking Studies.LicenseDemand Studies.CrisisWindow && lake env lean CheckBargain.lean

verify-repricing:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/repricing.py --check
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/software_shares.py --check
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/reset.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_repricing.py research/capital-worlds/test_software_shares.py research/capital-worlds/test_reset.py

verify-repricing-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/repricing.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/software_shares.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/reset.py --root {{quote(root)}}

verify-cached-repricing packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.Repricing Studies.Staging && lake env lean CheckRepricing.lean

verify-hosts:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/host_records.py --check
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/host_slots.py --check
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/priority_rents.py --check
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/host_load.py --check
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/host_capacity.py --check
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/host_follow.py --check
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/service_trade.py --check
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/scope_signals.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_host_slots.py research/capital-worlds/test_host_load.py research/capital-worlds/test_host_follow.py research/capital-worlds/test_service_trade.py

verify-hosts-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/host_records.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/host_slots.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/priority_rents.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/host_load.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/host_capacity.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/host_follow.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/service_trade.py --root {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/scope_signals.py --root {{quote(root)}}

verify-cached-hosts packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.ServiceList Studies.QuotaOffers Studies.RouteLoads Studies.TradeScale Studies.RevenuePact Studies.ScopeSignals && lake env lean CheckHostPanels.lean

verify-firms:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/firm_outcomes.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_firm_outcomes.py

verify-firms-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/firm_outcomes.py --root {{quote(root)}}

verify-cached-firms packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.FirmIntent Studies.ShopFloor && lake env lean CheckFirmEvidence.lean

verify-upgrade:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/first_upgrade.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_first_upgrade.py

verify-upgrade-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/first_upgrade.py --root {{quote(root)}}

verify-cached-upgrade packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.UpgradeOrder && lake env lean CheckUpgrade.lean

verify-commitment:
    uv run --locked --offline python research/trade-stop/order_commitment.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/trade-stop/test_commitment.py

verify-cached-commitment packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.CoolingMix && lake env lean CheckCommitment.lean

verify-fast-posterior:
    cd proofs && lake build posterior posterior-stream
    OPENBLAS_NUM_THREADS=1 uv run --locked --offline --script research/trade-stop/redirect.py --posterior-bounds
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/trade-stop/test_posterior*.py

verify-cached-fast-posterior packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    just verify-fast-posterior

# Pass one simulated set of stocks and audited counts per line into Lean.
verify-posterior:
    cd proofs && lake build Studies.CoolingMix Studies.AwardSelection
    uv run --locked --offline python research/trade-stop/posterior.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/trade-stop/test_posterior.py

verify-cached-posterior packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    just verify-posterior

# Rebuild the award proofs in a fresh release using the pinned package cache.
verify-cached-award-selection packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.AwardSelection

# Rebuild just the solver application and check its public inputs in a release archive.
verify-cached-redirect packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.Redirect && lake env lean CheckRedirect.lean

# Run the separate, pinned numerical experiments. No archived data required.
verify-trade-stop-examples:
    PYTHONPATH=. uv run --locked --offline --script research/trade-stop/market.py --examples

# Rebuild all non-solver analyses and check the source archive.
verify-trade-stop-data root=".local":
    PYTHONPATH=.:research/leverage uv run --locked --offline python research/trade-stop/replay_trade.py --data {{quote(root)}}/trade-stop/v1

# Two coupled jobs, one shared crew and the timing of a measurement.
verify-coupled-reserve:
    uv run --locked --offline python research/trade-stop/coupled_reserve.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/trade-stop/test_coupled_reserve.py

verify-coupled-reserve-data root=".local":
    PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run --locked --offline --with fonttools==4.69.1 --with numpy==2.5.5 --with scipy==1.18.1 python research/trade-stop/coupled_reserve.py --sources {{quote(root)}}/coupled-reserve/v1/raw

# Certified thresholds between Kalman filter readings.
verify-filter-clock:
    uv run --locked --offline python research/trade-stop/filter_clock.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/trade-stop/test_filter_clock.py

verify-filter-clock-data root=".local":
    PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python research/trade-stop/filter_clock.py --sources {{quote(root)}}/filter-clock/v1/raw

# Two trip types, a price ceiling and the remaining capacity guarantee.
verify-trips:
    uv run --locked --offline python research/trade-stop/trips_report.py
    uv run --locked --offline python research/trade-stop/trips_sat.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/trade-stop/test_trips.py

verify-trips-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/trade-stop/trips_report.py --sources {{quote(root)}}/spec-search/v1/raw
    uv run --locked --offline --with python-sat==1.9.dev28 python research/trade-stop/trips_sat.py --replay

# Overlapping sealed bids. Timings are replayed from the pinned host.
verify-sealed:
    PYTHONPATH=. uv run --locked --offline python research/trade-stop/sealed.py
    UV_NO_DEV=0 PYTHONPATH=. uv run --locked --offline python -m pytest -q research/trade-stop/test_sealed.py

verify-sealed-data root=".local":
    PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run --locked --offline --with highspy==1.16.1 --with numpy==2.6.0 --with python-sat==1.9.dev28 python research/trade-stop/sealed.py --sources {{quote(root)}}/path-auction/v1/raw

# A continuous stock guarantee, weighted allocation and competitive prices.
verify-clearing:
    PYTHONPATH=. uv run --locked --offline python research/trade-stop/clearing.py
    UV_NO_DEV=0 PYTHONPATH=. uv run --locked --offline python -m pytest -q research/trade-stop/test_clearing.py

verify-clearing-data root=".local":
    PYTHONPATH=. uv run --locked --offline --with python-sat==1.9.dev28 python research/trade-stop/clearing.py --sources {{quote(root)}}/clearing/v1/raw

# Candidate assemblies, the continuous converter envelope and netlist parity.
verify-converter:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/converter.py
    UV_NO_DEV=0 PYTHONPATH=. uv run --locked --offline python -m pytest -q research/capital-worlds/test_converter.py

verify-converter-data root=".local":
    PYTHONPATH=. OPENBLAS_NUM_THREADS=1 uv run --locked --offline --with olefile==0.47 --with shapely==2.2.0 --with scipy==1.18.1 --with numpy==2.6.0 python research/capital-worlds/converter.py --layout {{quote(root)}}/clearing/v1/layout

# A decision from a rank-deficient calibration and a nonlinear inventory law.
verify-stock-fit:
    PYTHONPATH=. uv run --locked --offline python research/trade-stop/stock_fit.py
    UV_NO_DEV=0 PYTHONPATH=. uv run --locked --offline python -m pytest -q research/trade-stop/test_stock_fit.py

verify-stock-fit-data root=".local":
    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. uv run --locked --offline --with numpy==2.5.5 python research/trade-stop/stock_fit.py --numpy --evidence {{quote(root)}}/certificates/v1/raw

# Test small decision problems with exact rationals and verify the method sources.
verify-policy-proof:
    PYTHONPATH=. uv run --locked --offline python research/trade-stop/policy_proof.py
    UV_NO_DEV=0 PYTHONPATH=. uv run --locked --offline python -m pytest -q research/trade-stop/test_policy_proof.py

verify-policy-proof-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/trade-stop/policy_proof.py --evidence {{quote(root)}}/policy-proof/v1/evidence

# Compare standing orders, responsive buyers and two supplier rules.
verify-order-agents:
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 UV_NO_DEV=0 PYTHONPATH=. uv run --locked --offline --with numpy==2.5.5 python -m pytest -q research/trade-stop/test_order_agents.py

verify-order-agents-data root=".local":
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. uv run --locked --offline --with numpy==2.5.5 python research/trade-stop/order_agents.py {{quote(root)}}

# Include national and joint allocations with the locked numerical dependencies.
verify-trade-stop-market root=".local":
    PYTHONPATH=. uv run --locked --offline --script research/trade-stop/market.py --data {{quote(root)}}/trade-stop/v1

# Civilian and replacement floors during a worldwide Chinese export stop.
verify-civil-reserve:
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 UV_NO_DEV=0 PYTHONPATH=. uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python -m pytest -q research/trade-stop/test_civil_reserve.py
    python3 research/trade-stop/civil_magnets.py

verify-civil-reserve-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/trade-stop/civil_magnets.py --evidence {{quote(root)}}/civil-reserve/v1/evidence
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=. uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python research/trade-stop/civil_reserve.py {{quote(root)}}/trade-stop/v1/io.tsv.gz

# The Census and Japan Customs clocks are checked separately from the numerical examples.
verify-magnet-balance:
    UV_NO_DEV=0 PYTHONPATH=. uv run --locked --offline python -m pytest -q research/reallocation/test_magnet_balance.py

verify-magnet-balance-data root=".local/trade-balance/v1":
    PYTHONPATH=. uv run --locked --offline python research/reallocation/magnet_balance.py {{quote(root)}}/input

# The three selected case reports are not observations of US deliveries.
verify-magnet-cases-data root=".local/trade-balance/v1":
    PYTHONPATH=. uv run --locked --offline python research/reallocation/magnet_cases.py {{quote(root)}}/checks

# Extra Japanese supply relative to a prior monthly production and inventory path.
verify-magnet-window:
    PYTHONPATH=. python3 research/reallocation/magnet_window.py
    UV_NO_DEV=0 PYTHONPATH=. uv run --locked --offline python -m pytest -q research/reallocation/test_magnet_window.py

verify-magnet-window-data root=".local/trade-balance/v1":
    PYTHONPATH=. python3 research/reallocation/magnet_window.py --root {{quote(root)}}/input

# Check the frozen import tests and aggregate history, including synthetic reader failures.
verify-reallocation:
    PYTHONPATH=. uv run --locked --offline python research/reallocation/replay_offsets.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/reallocation

# Rebuild the import panel from the pinned Census archives and four reference pages.
verify-reallocation-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/reallocation/replay_offsets.py --data {{quote(root)}}/reallocation/v1

# Recompute denominators and errors from the published layouts independently of the scorer.
verify-reallocation-sql root=".local":
    uv run --locked --offline python research/reallocation/audit_imports.py {{quote(root)}}/reallocation/v1

# Check the mining risk scores and fractional insurance allocations.
verify-pooled-reserve:
    PYTHONPATH=. UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/continuity/test_pooled_reserve.py

verify-pooled-reserve-data:
    PYTHONPATH=. uv run --locked --offline python research/continuity/pooled_reserve.py .local/continuity/v1

# Recheck the frozen decisions, published aggregates and synthetic boundary cases.
verify-continuity:
    PYTHONPATH=. uv run --locked --offline python research/continuity/continuity_replay.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/continuity

# Rebuild both historical comparisons and the study tables from verified inputs.
verify-continuity-data root=".local":
    PYTHONPATH=.:research/production-graph uv run --locked --offline python research/continuity/continuity_replay.py --data {{quote(root)}}/continuity/v1

# Official appointments, historical handovers and the scope of each risk claim.
verify-succession:
    PYTHONPATH=. uv run --locked --offline python research/leverage/succession.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_succession.py

verify-succession-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/succession.py --raw {{quote(root)}}/succession/v1/raw

# Public arithmetic, registered decisions, simulated games and generated checks.
verify-leverage:
    PYTHONPATH=. uv run --locked --offline python research/leverage/leverage_replay.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage

# Check the historical product origin match in the separate fiscal-year archive.
verify-leverage-origin root=".local":
    PYTHONPATH=.:research/production-graph uv run --locked --offline python research/leverage/leverage_replay.py --origin {{quote(root)}}/leverage/origin-v1

# Rebuild the eight measurements from the frozen evidence bundle.
verify-leverage-data root=".local":
    PYTHONPATH=. uv run --locked --offline --with cryptography==51.0.1 python research/leverage/leverage_replay.py --data {{quote(root)}}/leverage/v1

# Large archives follow the layout used by the industrial studies.
verify-leverage-collections root=".local":
    PYTHONPATH=.:research/production-graph:research/material-paths uv run --locked --offline python research/leverage/leverage_replay.py --collections {{quote(root)}}

# Show only incident, sourced edges. Adjacent edges need not describe one purchase.
leverage-firm term:
    PYTHONPATH=. uv run --locked --offline python research/leverage/leverage_replay.py --firm {{quote(term)}}

# Daily support for a documented refusal and gas interruption.
verify-summer:
    PYTHONPATH=. uv run --locked --offline python research/advantage/summer_report.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/advantage/test_summer.py

# Rebuild the three decisions, observations and calendar checks without downloads.
verify-summer-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/advantage/summer_report.py --data {{quote(root)}}/advantage/finland/v1

# Run the compiled Lean definitions on the same 24 private series.
verify-summer-lean root=".local":
    cd proofs && lake build Studies.GasCalendar
    PYTHONPATH=. uv run --locked --offline python research/advantage/summer_report.py --data {{quote(root)}}/advantage/finland/v1 --lean

# Check the commitment games, locked decisions and published physical quantities.
verify-advantage:
    PYTHONPATH=. uv run --locked --offline python research/advantage/replay_advantage.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/advantage

# Rebuild from all pinned inputs, including a second CSV and fixed-width reader.
verify-advantage-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/advantage/replay_advantage.py --data {{quote(root)}}/advantage/v1

# Procurement review. Leave case-level leads on the compute host.
[positional-arguments]
supply-review *args="check":
    PYTHONPATH=. uv run --locked --offline python research/supply-review/review.py "$@"

verify-supply-review:
    just supply-review check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/supply-review

verify-supply-review-data:
    just supply-review replay

# Trace a monitor assembly separately from candidate module flows.
verify-monitor:
    PYTHONPATH=. uv run --locked --offline python research/reallocation/monitor.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/reallocation/test_monitor.py

verify-monitor-data:
    PYTHONPATH=. uv run --locked --offline python research/reallocation/monitor.py .local/reallocation/monitor

# Check the exact graph projection and print the checked theorem signatures.
verify-monitor-path:
    python3 research/reallocation/compile_monitor.py
    cd proofs && lake build Studies.Monitor && lake env lean CheckMonitor.lean

# In a release archive only, with the existing cache of pinned packages.
verify-cached-monitor packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    just verify-monitor-path

# Check the compiler against malformed, incomplete and surplus evidence.
verify-monitor-projection:
    python3 research/reallocation/compile_monitor.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/reallocation/test_compile_monitor.py

# Vietnam and five other origins, with a separate same-year shipment bound.
verify-diversion:
    PYTHONPATH=. uv run --locked --offline python research/reallocation/diversion.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/reallocation/test_diversion.py

verify-diversion-data:
    PYTHONPATH=. uv run --locked --offline python research/reallocation/diversion.py .local/reallocation/diversion

# Two retrospective choices, a cooling stock comparison and a prospective import lock.
verify-decision-cases:
    PYTHONPATH=. uv run --locked --offline python research/decision-cases/replay_cases.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/decision-cases

verify-decision-cases-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/decision-cases/replay_cases.py --root {{quote(root)}}/decisions/v1

verify-cached-decision-cases packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.WindowUnits && lake env lean CheckWindowUnits.lean

# Historical product evidence, origin totals and stock under unknown loss timing.
verify-window-trace:
    PYTHONPATH=. uv run --locked --offline python research/decision-cases/window_trace.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/decision-cases/test_window_trace.py

verify-window-trace-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/decision-cases/window_trace.py --root {{quote(root)}}/window-trace/v1

verify-cached-window-trace packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.WindowLoss && lake env lean CheckWindowLoss.lean

# Separate supplier and customer concentration in the Honghai disclosures.
verify-honghai:
    PYTHONPATH=. uv run --locked --offline python research/decision-cases/honghai.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/decision-cases/test_honghai.py

verify-honghai-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/decision-cases/honghai.py --root {{quote(root)}}/window-trace/company

# Taiwan survey overlap and engagement with an endogenous US backup.
verify-forum:
    PYTHONPATH=. uv run --locked --offline python research/leverage/forum.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_forum.py

verify-forum-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/forum.py --root {{quote(root)}}/conflict-review/v1

verify-cached-forum packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.Forum && lake env lean CheckForum.lean

# US and Chinese robot orders, software gains, alternative suppliers and retaliation.
verify-ai-trade:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/ai_trade.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_ai_trade.py

verify-ai-trade-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/ai_trade.py --raw {{quote(root)}}/ai-payoffs/v1 --archive {{quote(root)}}/ai-payoffs/v1

# Continuation prices, transferable surplus, certification and the outside game.
verify-shifting:
    PYTHONPATH=. uv run --locked --offline python research/leverage/shifting_power.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_shifting_power.py

verify-shifting-data root=".local":
    uv run --locked --offline --with fonttools==4.69.1 python research/leverage/shifting_evidence.py {{quote(root)}} --archive {{quote(root)}}/crisis-bargaining/v1

verify-cached-shifting packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build ResearchLab.Economics.ShiftingPower && lake env lean CheckShiftingPower.lean

verify-truces:
    PYTHONPATH=. uv run --locked --offline python research/leverage/truces.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_truces.py

verify-truces-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/truces.py --data {{quote(root)}}/policy-reversal/v1 --archive {{quote(root)}}/policy-reversal/v1

verify-reply:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/reply.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_reply.py

# CAISO cross-tabs, the older project cohorts and a separate entry equilibrium.
verify-queue-entry:
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/queue_entry.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/productive-capacity/test_queue_entry.py

verify-queue-entry-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/queue_entry.py --root {{quote(root)}}

verify-cached-queue-entry packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.QueueEntry && lake env lean CheckQueueEntry.lean

verify-desk-prices:
    PYTHONPATH=. uv run --locked --offline python research/trade-stop/desk_prices.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/trade-stop/test_desk_prices.py

verify-desk-prices-data root=".local":
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. uv run --locked --offline --with numpy==2.5.5 python research/trade-stop/desk_prices.py --root {{quote(root)}}

verify-incidence:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/incidence.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_incidence.py

verify-incidence-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/incidence.py --root {{quote(root)}}

verify-intake:
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/intake.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/productive-capacity/test_intake.py

verify-intake-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/intake.py --root {{quote(root)}}

verify-desk:
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/desk.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/productive-capacity/test_desk.py

verify-desk-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/desk.py --root {{quote(root)}}

verify-doctoral:
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/doctoral.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/productive-capacity/test_doctoral.py

verify-doctoral-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/doctoral.py --root {{quote(root)}}

verify-automakers:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/automakers.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_automakers.py

verify-automakers-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/automakers.py --root {{quote(root)}}

verify-returns:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/returns.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_returns.py

verify-returns-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/returns.py --root {{quote(root)}}

verify-spillover:
    PYTHONPATH=. uv run --locked --offline python research/leverage/spillover.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_spillover.py

verify-spillover-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/spillover.py --root {{quote(root)}}

verify-cached-spatial packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.ActiveLines && lake env lean CheckActiveLines.lean

verify-relearn:
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/relearn.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/productive-capacity/test_relearn.py

verify-relearn-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/productive-capacity/relearn.py --root {{quote(root)}}

verify-steelgraph:
    PYTHONPATH=. uv run --locked --offline python research/production-graph/steelgraph.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/production-graph/test_steelgraph.py

verify-steelgraph-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/production-graph/steelgraph.py --root {{quote(root)}}

verify-controlgame:
    PYTHONPATH=. uv run --locked --offline python research/leverage/controlgame.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_controlgame.py

verify-controlgame-data root=".local":
    PYTHONPATH=. uv run --locked --offline --with cryptography==51.0.1 --with fonttools==4.69.1 python -m research.leverage.controlgame --root {{quote(root)}}

verify-reach:
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/reach.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/capital-worlds/test_reach.py

verify-reach-data root=".local":
    just verify-automakers-data {{quote(root)}}
    just verify-steelgraph-data {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/capital-worlds/reach.py --root {{quote(root)}}

verify-cached-inputmap packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.SoftwareInputs && lake env lean CheckSoftwareInputs.lean

verify-inputmap:
    PYTHONPATH=. uv run --locked --offline python research/production-graph/inputmap.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/production-graph/test_inputmap.py

verify-inputmap-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/production-graph/inputmap.py --root {{quote(root)}}

verify-workerfood:
    PYTHONPATH=. uv run --locked --offline python research/production-graph/workerfood.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/production-graph/test_workerfood.py

verify-workerfood-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/production-graph/workerfood.py --root {{quote(root)}}

verify-taskinputs:
    PYTHONPATH=. uv run --locked --offline python research/production-graph/taskinputs.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/production-graph/test_taskinputs.py

verify-taskinputs-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/production-graph/taskinputs.py --root {{quote(root)}}

verify-cloudchain:
    PYTHONPATH=. uv run --locked --offline python research/production-graph/cloudchain.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/production-graph/test_cloudchain.py

verify-cloudchain-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/production-graph/cloudchain.py --root {{quote(root)}}

verify-workpaths:
    PYTHONPATH=. uv run --locked --offline python research/production-graph/workpaths.py --check
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/production-graph/test_workpaths.py

verify-workpaths-data root=".local":
    just verify-taskinputs-data {{quote(root)}}
    just verify-cloudchain-data {{quote(root)}}
    just verify-workerfood-data {{quote(root)}}
    just verify-inputmap-data {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/production-graph/workpaths.py --check --root {{quote(root)}}

verify-cached-collective packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.Collective && lake env lean CheckCollective.lean

verify-collective:
    PYTHONPATH=. uv run --locked --offline python research/leverage/collective.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_collective.py

verify-collective-data root=".local":
    just verify-strikeforce-data {{quote(root)}}
    just verify-knighthood-data {{quote(root)}}
    just verify-delegation-data {{quote(root)}}
    PYTHONPATH=. uv run --locked --offline python research/leverage/collective.py --root {{quote(root)}}

verify-strikeforce:
    PYTHONPATH=. uv run --locked --offline python research/leverage/strikeforce.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_strikeforce.py

verify-strikeforce-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/strikeforce.py --root {{quote(root)}}

verify-knighthood:
    PYTHONPATH=. uv run --locked --offline python research/leverage/knighthood.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_knighthood.py

verify-knighthood-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/knighthood.py --root {{quote(root)}}

verify-delegation:
    PYTHONPATH=. uv run --locked --offline python research/leverage/delegation.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_delegation.py

verify-delegation-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/delegation.py --root {{quote(root)}}

verify-cached-outside packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.OutsideOptions Studies.Agency && lake env lean CheckOutside.lean && lake env lean CheckAgency.lean

verify-outside:
    PYTHONPATH=. uv run --locked --offline python research/leverage/outside.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_outside.py

verify-cached-factoryloop packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.FactoryLoop && lake env lean CheckFactoryLoop.lean

verify-factoryloop:
    PYTHONPATH=. uv run --locked --offline python research/leverage/factoryloop.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_factoryloop.py

verify-factoryloop-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/factoryloop.py --root {{quote(root)}}

verify-cached-throughput packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.Throughput && lake env lean CheckThroughput.lean

verify-throughput:
    PYTHONPATH=. uv run --locked --offline python research/leverage/throughput.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_throughput.py

verify-throughput-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/throughput.py --root {{quote(root)}}

verify-cached-race packages:
    test -d {{quote(packages)}}/mathlib/.lake/build
    mkdir -p proofs/.lake
    ln -sT "$(realpath {{quote(packages)}})" proofs/.lake/packages
    cd proofs && lake build Studies.AsiaIndex && lake env lean CheckAsiaIndex.lean

verify-race:
    PYTHONPATH=. uv run --locked --offline python research/leverage/race.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_race.py

verify-race-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/race.py --root {{quote(root)}}

verify-frontierodds:
    PYTHONPATH=. uv run --locked --offline python research/leverage/frontierodds.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_frontierodds.py

verify-frontierodds-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/frontierodds.py --root {{quote(root)}}

verify-outlook:
    PYTHONPATH=. uv run --locked --offline python research/leverage/outlook.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_outlook.py

verify-outlook-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/outlook.py --root {{quote(root)}}

verify-metalfutures:
    PYTHONPATH=. uv run --locked --offline python research/leverage/metalfutures.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_metalfutures.py

verify-metalfutures-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/metalfutures.py --root {{quote(root)}}

verify-oceans:
    PYTHONPATH=. uv run --locked --offline python research/leverage/oceans.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_oceans.py

verify-oceans-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/oceans.py --root {{quote(root)}}

verify-iceclock:
    PYTHONPATH=. uv run --locked --offline python research/leverage/iceclock.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_iceclock.py

verify-iceclock-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/iceclock.py --root {{quote(root)}}

verify-climate:
    PYTHONPATH=. uv run --locked --offline python research/leverage/climate.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_climate.py

verify-climate-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/climate.py --root {{quote(root)}}

verify-afghandoctrine:
    PYTHONPATH=. uv run --locked --offline python research/leverage/afghandoctrine.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_afghandoctrine.py

verify-afghandoctrine-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/afghandoctrine.py --root {{quote(root)}}

verify-afghanchoices:
    PYTHONPATH=. uv run --locked --offline python research/leverage/afghanchoices.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_afghanchoices.py

verify-afghanchoices-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/afghanchoices.py --root {{quote(root)}}

verify-helmand:
    PYTHONPATH=. uv run --locked --offline python research/leverage/helmand.py
    UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/leverage/test_helmand.py

verify-helmand-data root=".local":
    PYTHONPATH=. uv run --locked --offline python research/leverage/helmand.py --root {{quote(root)}}
