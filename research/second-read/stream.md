# When to spend ten reviews

On 1,750 [Collab-CXR](https://doi.org/10.17605/OSF.IO/Z7APQ) pairs, reserving reviews for potentially better opportunities increased the weighted score by 7.03 while using 16.5 fewer reviews. These are totals across 35 readers, averaged over 64 simulated orders per reader. Each had up to ten reviews in fifty arrivals.

| Policy | Reviews | Net misses avoided | Net extra positives avoided | Score |
| --- | ---: | ---: | ---: | ---: |
| Take positive predictions immediately | 281 | 4.27 | 37.30 | 36.04 |
| Reserve when future value is higher or tied | 264.5 | 5.02 | 41.25 | 43.07 |
| See all initial features in advance | 281 | 5.00 | 50.00 | 50.95 |

The score weights a miss by three, an extra positive by one and each review by 0.05. Predictions exclude the target reader and target films from training. Reserving improved 24 readers, hurt seven and tied four. Dropping any single reader without refitting left a gain of at least 4.90.

The [protocol](stream-protocol.md) and [choices](stream-lock.json) preceded scoring this comparison. The readings had already been studied. Shared films, simulated order and assumed costs limit interpretation. This measures changes between paired calls. It cannot isolate AI effects or establish improved patient outcomes. Test on independent, timestamped cases with measured review times and separate reader-level results.

After [input setup](README.md#replay), compare [results](stream-results.json) from the repository root with `set -o pipefail` enabled in Bash.

```sh
uv run --locked python research/second-read/stream.py | diff - research/second-read/stream-results.json
```
