# Which seven results should a reviewer look up?

[Protocol](protocol.md) · [Forecast digest](commitment.json) · [Value of information](../value-of-information/) · [Lab challenge](../../concepts/frontier.md)

Can a reviewer improve forecasts by buying evidence near a decision threshold? We use 28 published comparisons from [Many Labs 2](https://doi.org/10.1177/2515245918810225). The costs and decisions are hypothetical. The [protocol](protocol.md) fixes the comparison before scoring.

## Reproduce

Run from the repository root. The first command shows the decision rule without any files. The second checks the frozen forecasts with private inputs installed. Both use the Python 3.12–3.14 standard library.

```bash
python3 research/replication/packets.py
python3 research/replication/forecast.py --check
```

**From scratch.** The only download is [one pinned table](https://github.com/wwiecek/BEAR/blob/68dd24f6066ef0c87597333e6e26f2b7a08e07a3/replications/ManyLabs2.md) of aggregate statistics, about 52 KiB. The converter uses an isolated `pyreadr` environment. Omit `--download` to use an existing `.local/replication/ManyLabs2.rds`. Existing files are checked before reuse. No paper warehouse, R installation or participant records are required.

```bash
umask 077
uv run --no-project --python 3.12 --no-build --script research/replication/sites.py --download
python3 research/replication/forecast.py
python3 research/replication/forecast.py --check
```

[Conversion](sites.py) puts the three sets of observations under `.local/replication/`. [Selection](packets.py) uses only the pilot information. [Forecasting](forecast.py) then averages over the packet contents and saves private probabilities. [Scoring](grade.py) must reproduce those probabilities and match the published digest before it can read the evaluation partition.

To check the mathematics with invented data, run `uv run --locked python -m pytest -q research/replication`. The tests enumerate pilot subsets, ranking ties and packet draws for smaller budgets and compare with the exact calculation.
