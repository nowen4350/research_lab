# Run the offline checks after installing the locked environment.
qa:
    uv sync --locked
    uv run --locked ruff format --check data research
    uv run --locked ruff check data research
    uv run --locked python -m pytest -q
    bash -n data/pubmed/sql
    shellcheck data/pubmed/sql

# Try each investigation with its complete optimal decision tree.
decisions:
    python3 research/value-of-information --trace

# Exercise the PubMed pipeline with invented records in a temporary directory.
pubmed:
    cd data/pubmed && uv run --locked python -m warehouse.demo
