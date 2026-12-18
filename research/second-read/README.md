# Which chest X-rays deserve a second look?

[The protocol](protocol.md) fixes two ways of choosing ten films for each of 35 readers before comparing the second reads. The outcome is agreement with an expert panel on one finding.

From the repository root, check the [selection digest](lock.json) against the pinned, private copy of Collab-CXR. The first run can add `--download` to retrieve the 36.2 MB public table from [OSF](https://osf.io/z7apq/).

```bash
uv run --locked python research/second-read/selection.py --check
```
