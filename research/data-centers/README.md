# How much of a data center build becomes usable computing capacity?

A utility can connect a building before the servers arrive. A customer can subscribe to installed servers and leave them idle. We follow those stages separately.

## Generator schedules

The first [test](grid-protocol.md) compares a plant's reported construction stage with an assumption that every MW scheduled for January through November will be in service by November. Training uses three older years. The [locked prediction](grid-lock.json) preserves the 2026 comparison.

Run `uv run --locked --offline python -m pytest -q research/data-centers` on the small public examples. To reproduce the prediction, keep the eight [EIA-860M archives](grid-files.json) in `.local/datacenters/raw/` with their original names and run the following from the repository root.

```sh
uv run --locked --offline python research/data-centers/schedule.py .local --freeze | diff - research/data-centers/grid-lock.json
```
