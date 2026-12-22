# How far can we trace a product?

A product can have a documented input, several compatible makers and a reported purchase. Each supports a different claim. The aim is to tell which missing link is worth checking next.

## Replay

Run `python -m pytest -q research/production-graph` for small invented cases. To reproduce the [masked input test](input-protocol.md), use the read-only [USLCI collection](../../data/collections/uslci-v1.json) in the named cache. The split uses 126 training products and 48 held-out products. The [forecast digest](input-lock.json) is checked before scoring.

```sh
PYTHONPATH=. python research/production-graph/hidden_inputs.py .local/source-cache --freeze | diff - research/production-graph/input-lock.json
PYTHONPATH=. python research/production-graph/hidden_inputs.py .local/source-cache
```
