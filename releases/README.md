# Replay a published result

Run `just replay lab-v1` from a full, trusted clone. This runs the original public checks with Python and `just`. The [first release](lab-v1.json) points to [the code before the funding study](https://github.com/nowen4350/research_lab/tree/36897e6fce73793ec3ad878ba46cf1b5f8f0b726).

| Check | Inputs |
| --- | --- |
| `just replay lab-v1` | Git alone. Use `motion` or `numbers` as the last argument for a smaller check. |
| `just replay lab-v1 reads` | One private Collab-CXR extract. Use `search`, `replication`, `transit`, `trials`, `policy`, `agents`, `cohorts` or `evidence` to replay another [study](../research/). |
| `just replay lab-v1 saved` | All nine saved checks. The 47 files total 198,521,727 bytes. |
| `just replay lab-v1 warehouse "$PUBMED_ROOT"` | The existing read-only native databases. The [checker](../data/pubmed/summary_tables.py) compares the snapshots, screen, interval parser and eight SQL tables. |
| `just replay grants-v1 grants "$FUNDING"` | The [FY2016 grant study](../research/grant-traces/) and its [three source releases](../data/funding/). The original query also checks the hash of a private 976 KB file of publication years. |

## What is fixed

The Git commit selects the complete study, shared helpers, SQL, reference results, `justfile` and `uv.lock`. The [runner](../research/release.py) extracts that tree into a fresh directory under `.local/tmp/`. Uncommitted edits stay in the working tree. No checkout or reset is needed.

For saved files the runner first looks in `.local/releases/sha256/`. If the object is absent it tries the named path under `.local/`. Each check sees only its declared copies. A digest mismatch stops the replay before the study runs. Keep the private copies backed up separately. A hash cannot restore a missing input.

External checks use the data directory you supply. They must validate their own source release and open the collection read-only. This avoids copying a warehouse into each release.

Saved and external checks use `uv` offline with the original locked runtime packages. If the cache is empty, run `uv sync --locked --no-dev` in a checkout of that commit first. Python, `uv`, `just` and the OS are supplied by the host. These checks compare the results specified by each study. They do not preserve a complete operating system, recreate a remote service or guarantee compatibility with future interpreters.

## Publish a new version

1. Keep cohort selection, scoring rules and SQL with the study. Give a shared loader a stable input schema and a test. Change a definition or source in a new run directory. Keep the original result and document which change explains a difference.
2. Commit the tested code and aggregates first. Choose a specific commit for the new release. For the same checks and paths, reuse the prior manifest as a template. The command reads the current named files, hashes them again and saves any new bytes privately.

```bash
python3 research/release.py pin lab-v2 releases/lab-v1.json --commit HEAD
just replay lab-v2 saved
just replay lab-v1 saved
```

For a new study, a small input specification can live in `.local/`. Each check selects its `verify-<name>` recipe from the pinned commit. Use an empty list for Git alone, exact files or directory prefixes for private extracts, and `"external"` for a separately verified warehouse. Every listed file must be used. Declare only safe, generic filenames.

```json
{
  "checks": {"public": [], "example": ["example/run-v1"]},
  "files": ["example/run-v1/observations.jsonl"]
}
```

3. Inspect the new manifest and the check results. Commit the new file under `releases/`. `just audit` rejects staged changes to or removal of an existing release. It also protects versioned input and result files named `*-v1.json`, `*-v2.json` and so on under `data/` and `research/`. A correction gets a new version with a note explaining what changed.
