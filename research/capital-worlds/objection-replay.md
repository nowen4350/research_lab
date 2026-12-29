# Reproduce the steel objection tests

[Study](objection-supply.md) · [Source register](objection-inputs.json) · [Runner](objection_study.py) · [Lock and pin verifier](objection_release.py) · [Exhibit builder](objection_results.py) · [Lineage](../../frontier/lineage/objection-supply.json)

Run `just verify-objection-supply` for all public checks and `just verify-objection-supply-data .local` for the cold rebuild. The second command makes a fresh private replay directory each time. The equivalent direct commands follow.

Use the [frozen release](../../releases/objection-supply-v1.json) with `just replay objection-supply-v1 objection-supply`, `just replay objection-supply-v1 objection-supply-data` and `just replay objection-supply-v1 knowledge`. The middle command needs all 91 inputs.

## Public check

From the repository root with the locked environment on PN51, no archive required.

```sh
export PATH=/srv/data/research-lab/repo/.local/bin:/srv/data/research-lab/lean433/bin:$PATH
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds
export UV_OFFLINE=1 TMPDIR="$PWD/.local/tmp"
mkdir -p "$TMPDIR"
study=research/capital-worlds
run=.local/objection-supply/v1
mkdir -p "$run"
uv run --locked --offline python "$study/objection_study.py" --check
uv run --locked --offline python -m pytest -q "$study"/test_objection_*.py --basetemp "$run/pytest-ordinary"
```

This checks lock file hashes against score references, locked source files, counts, pins, canonical tables, selected arithmetic and feasibility inequalities. It does not recompute a held probability. The ordinary 77 cases include deliberate failures on bad dates, hashes, counts, units, capacities, extraction and unmatched inputs. The [separate 20 exercises](objection_exercise.py) include implicit gradients, alternative optimizers, independent network and enumeration checks and adverse capacity calendars.

```sh
steelpython() {
    uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python "$@"
}
steelpython -m pytest -q "$study/objection_exercise.py" --basetemp "$run/pytest-heavy"
uv run --locked --offline ruff check "$study"/{objection_,test_objection_}*.py
uv run --locked --offline ruff format --check "$study"/{objection_,test_objection_}*.py
```

Use fresh test directories if another run is active. The reference machine uses CPython 3.14.10, openpyxl 3.1.5, pypdf 7.4.2 and pytest 9.2.0 with `uv.lock` SHA-256 `afe757ce9bd5037718e42abe6f9cebe5bb1c1757d94ac9a27583ac0f31cd0ec3`. BLAS threading, hardware, solver builds and versions can affect exact bytes.

## Rebuild from archived inputs

Restore the 91 objects under the relative names printed by `--pins` in a private source root. They total 4,102,107,711 bytes. Each value is a SHA-256 digest. Twelve Census paths reuse earlier archived bytes. No prior analysis output, database, cached projection, fitted model or live service is needed. Only files below the private study directory are accepted as output. Supply an empty work directory or a new path. Run after the shell setup above.

```sh
uv run --locked --offline python "$study/objection_study.py" --pins
steelpython "$study/objection_study.py" --rebuild --root "$run/final-inputs" --work "$run/independent-1"
```

The command verifies all byte counts and hashes, recreates the development projections, solves the games and checks each digest before running its scorer. It then reconstructs the twelve exploratory exhibits. Require **20 distinct** exact matches to the Git JSONs and the final `Exact offline replay complete` message. To repeat only the exhibits, give `--exhibits` the same input root and **completed** work directory. It requires all eight forecasts and scores to match first. That shortcut trusts the private projections and cannot certify a cold start.

For a checkpoint after the first 19 matches, `--finish` verifies all 91 inputs and the 19 matching artifacts, then reproduces the [final menu](objection-menu.json). That step independently checks the three projection hashes, whole applicant day, response identities, array hashes and the [call game](objection_calls.py). The research run proceeded in these two phases. The first cold pass for the 19 artifacts used the 90 inputs needed there. The final packet of 33 forms was added for the last step. The single `--rebuild` command includes both phases. The campaign audit rechecks the reversal lock, so one success line repeats.

## Four prediction locks

These are retrospective time splits in later snapshots. Prior views and exact requirements are recorded separately in each protocol. The second challenge used the first failure. The third followed an exploratory search using 2020 results. The fourth followed the failed third test. Later tests inherit information from earlier ones. No test was selected as the winner after scoring.

| Stage | Protocol commit | Digest commit | Score commit | Held probabilities |
| --- | --- | --- | --- | ---: |
| [Entry](objection-protocol.md) | `86c5db4` | [`cc954f1`](objection-predictions.json) | [`3b068f6`](objection-scores.json) | 987,984 |
| [Reversal](objection-reversal-protocol.md) | `eadf37b` | [`eac5a09`](objection-reversal-predictions.json) | [`2644553`](objection-reversal-scores.json) | 2,823,360 |
| [Route](objection-route-protocol.md) | `8f92e79` | [`9907c58`](objection-route-predictions.json) | [`422c85e`](objection-route-scores.json) | 37,056 |
| [Renewal](objection-renewal-protocol.md) | `422c85e` | [`32ae5d4`](objection-renewal-predictions.json) | [`81f2d84`](objection-renewal-scores.json) | 117,840 |

Each probability digest covers the ASCII Python shape tuple immediately followed by contiguous row-major little-endian binary64 values. The total **3,966,240** counts scored models and panels, including repeated requests and predictions for unresolved cases. The first lock lists the projection, game and forecast code. Its scorer was committed alongside the lock. The three later locks include scoring code hashes. Source selection and ordering are part of the comparison. `objection_release.LOCKS` gives the four file hashes. For adjudication denominators, in-sample comparisons and failures see [the game results](objection-game.md).

The [later pairing plan](objection-pairing-plan.md) at `e912465` expands the form audit. There was no new sealed forecast there. All supply examples, capacity optimizations, comparisons to decisions outside the protocols, dossier selection rules and adversarial assignments are exploratory.

## What the archive contains

- The [old and new microdata](objection_inputs.py), codebook and download page, the exact firm workbook, original request and objection templates, selected docket originals, rules and court opinions. Core filenames and archive members are checked. The [source audit](objection_sources.py) checks 140 text landmarks including 67 selected pages of 41 PDFs, eight HTML pages, 21 template cells, four decision links, plant reports and a 26-request court list. The restart calculation also reads two overlapping annual tables. The last audit checks the three cases mentioned in the original article and the earlier code correction.
- Eight private bundles of original spreadsheets with ordered receipt lists, attachment hashes, sizes and missing or protected status. The [first](objection_archive.py), [recovery](objection_recover.py) and [expansion](objection_capture.py) readers check membership and contents. Docket folders use `BIS-2018-0006-` with at least four ID digits. Second attempts use attachment 2. The final day census takes all 33 requests matching the buyer and posting date of 15855, using attachment 1 including any earlier overlap. Compound workbooks are retained as opaque objects. No password or private submission is needed. Live capture is separate, opt-in and subject to server changes. It cannot replace the tested receipts.
- Public company reports, industry data and two private numerical transcriptions. `us-quarters.json` records quarterly Flat-Rolled totals, comparative and cumulative amounts and restart months from the [2018–19 links](objection-mills.md#common-units-and-dated-production). `restart.json` records Q1 and Q2 figures from the [2020–21 links](objection-restart.md#what-ran). Replay pins the transcriptions. Full texts of the quarterly pages remain external. Recheck the figures against the published tables if revising. The source checks do not authenticate every descriptive or historical assertion in the notes.
- Twenty-two Census import releases with their own field layouts, country, district and commodity dictionaries. [The tape checks](objection-cargo.md#checking-the-tapes) include the rule for a missing May file, alternative date windows and a deletion test.

Individual filings, fitted arrays, document inventories, attachments and candidate sets stay private. Committed results are aggregate. A reproducible conditional rejection does not validate the assumptions turning an objection into a call.
