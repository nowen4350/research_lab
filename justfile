# Run the offline checks after installing the locked environment.
qa: audit
    uv sync --locked
    uv run --locked ruff format --check data frontier papers research
    uv run --locked ruff check --no-cache data frontier papers research
    uv run --locked python -m pytest -q
    bash -n data/pubmed/sql
    shellcheck data/pubmed/sql

# Detect ignored files in the Git index, including files staged with force.
audit:
    @python3 frontier/check_tree.py

# Replay both clinical search comparisons and check the 512 possible review outcomes offline.
verify-search run=".local/question-search":
    python3 research/question-search/score.py {{quote(run)}}/inputs {{quote(run)}}/predictions.json {{quote(run)}}/grades --check --budget
    python3 research/question-search/score.py {{quote(run)}}/inputs {{quote(run)}}/transfer/predictions.json {{quote(run)}}/grades --transfer --check --budget
    python3 research/question-search/review.py --verify {{quote(run)}}/inputs {{quote(run)}}/predictions.json {{quote(run)}}/grades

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

# Recompute the three hidden-state examples, decisions and finite observation probabilities.
verify-motion:
    python3 research/micromachines/motion.py --check

# Check the arithmetic in Lean and compare finite solutions with SWI-Prolog.
logic:
    python3 research/early-warning/check.py

# Try each investigation with its complete optimal decision tree.
decisions:
    python3 research/value-of-information --trace

# Exercise the PubMed pipeline with invented records in a temporary directory.
pubmed:
    cd data/pubmed && uv run --locked python -m warehouse.demo
