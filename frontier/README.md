# A local research notebook

[Browse the questions and results](questions.md) · [Read the first study](../research/early-warning/) · [See how to evaluate a research decision](../concepts/frontier.md)

The [industrial research plan](industrial.md) connects physical output, substitution, software costs and evidence quality. It lists the next comparisons and reasons to keep a result out of a forecast.

The [knowledge graph](knowledge.md) connects research papers, implementations, assumptions, versioned evidence and Lean declarations. Start with [the reading copy](knowledge-index.md) or run `just knowledge why q:worlds.design`. This uses the repository alone and never opens a private notebook.

Git holds the reviewed questions, findings and links. Each checkout can import those records into its own SQLite notebook. Private notes, claims on work and local questions stay in that notebook. DuckDB reads the literature only when asked.

## Start a session

Run from the repository root with Python 3.12–3.14 and SQLite 3.38 or newer.

```bash
python3 frontier init
python3 frontier next
python3 frontier next --goal lab.challenge
python3 frontier next --kind collect --minutes 20
python3 frontier show cca.reuse
python3 frontier --json show links.audit
```

`init` creates `.local/questions.sqlite3` and imports the [public agenda](agenda.json), [later findings](findings.json) and [reviewed paper graphs](graphs/) together. Any conflict rolls back the entire batch. To keep a separate investigation, pass `--db .local/other.sqlite3` **before** the command and repeat it for each invocation. Use `init --empty` to create or upgrade the tables without importing public records.

A new finding closes an untouched, ready question. If you have already worked on it or a prerequisite is still open, the finding appears as a supporting note. Local answers, claims and decisions to reopen stay in force. Repeating the same import leaves history alone. A resolution citing the same reference already counts as recorded.

[Work in progress](progress.json) gives updated instructions for questions that still need evidence. `next` and `show` display the new step and source for a ready question only when its original public definition matches. `show` keeps the original step visible. The JSON fields `original_step` and `progress_ref` identify these updates. Displaying them changes no rows. A private question with the same ID keeps its own instructions.

`next` shows open, unclaimed questions whose prerequisites have been answered. It sorts by editorial priority from 5 down to 1, then estimated time and ID. The minutes cover the next step only. This order is a judgment call. [Estimating the value of a question](../research/value-of-information/) requires a model of actions, evidence and cost.

| Filter | Typical work |
| --- | --- |
| `--kind collect` | Find a source, record a denominator, or check a version. |
| `--kind check` | Verify a claim, try a counterexample, or run an independent calculation. |
| `--kind reason` | Choose a model or comparison, explain assumptions, or decide what the evidence warrants. |
| `--track cca` | Limit the result to a topic. Other examples include `systems`, `supply` and `agents`. |
| `--goal lab.challenge` | Follow only prerequisites of that question, including shared and indirect ones. The question itself appears once ready. Related links alone never make something a prerequisite. |

Use `list` for the whole graph, `show ID` for the sources, neighbors and history, or `--json` before a command for a structured result. A program can ask for a short collection task, claim it, attach a source and release it for review. Neither the notebook nor the public agenda starts agents or makes decisions on the reader's behalf.

Use `python3 frontier/render.py --check` to rebuild the public reading copy and import all reviewed graphs twice in a temporary database. It verifies that the exported links match the originals. This leaves the local notebook alone.

With the [local paper library](../papers/) installed, run `just verify-citations` to check all published paper IDs and each recorded citation direction against the named PubMed snapshot. It reports publication flags. A citation says that one paper references another. A reader must separately check support for a claim, shared data and the reasons for reading suggestions. Additional references in the library are allowed because the reviewed graphs can be selective.

With `list --goal ID` you can see the full dependency chain, including completed checks and any claims or pauses. `next --goal ID` shows only the work that is available now. An empty result can mean that someone else holds the remaining steps. Inspect the full chain before treating the goal as complete.

## Record an investigation

Here is a self-contained example for a fresh scratch file. The question concerns the [invented shipment model](../research/early-warning/).

```bash
(
  set -eu
  mkdir -p .local
  scratch="$(mktemp -d .local/demo-XXXXXXXX)"
  notebook() { python3 frontier --db "$scratch/questions.sqlite3" "$@"; }
  notebook init --empty
  notebook add shipment.clock "Does one more check change the first move?" \
    --track supply --kind check --priority 4 --minutes 10 --by reader \
    --reason "Decide whether to reserve time for a second check." \
    --next-step "Compare the one- and two-question policies." \
    --test "Reproduce the optimal action and expected gain for each budget."
  notebook claim shipment.clock --lease 20 --by reader
  python3 research/early-warning/routing.py
  notebook note shipment.clock "The numbers depend on invented shipment costs." \
    --kind note --by reader
  notebook resolve shipment.clock "One check gives zero gain. Two start with linkage and gain 0.07738." \
    --ref repo:research/early-warning/routing.py --by reader
  notebook show shipment.clock
)
```

- Add a prerequisite with `link CHILD needs PARENT --by NAME`. Prerequisites must form an acyclic graph. Use `related` for a connection without a dependency.
- `claim` reserves an eligible question on this machine. The default lease is 60 minutes. `release` gives it back. Names coordinate cooperating readers and confer no access rights.
- Notes can be `note`, `lead`, `supports` or `challenges`. All evidence roles and `resolve` require a reference. Prefer `pmid:39772829`, `arxiv:2601.06407`, `nct:NCT06690281`, `repo:path` or a stable source URL.
- `park ID "reason" --by NAME` sets a question aside. `reopen ID "reason" --by NAME` reopens an answer or a parked question. Reopening a premise also reopens dependent answers and cancels claims downstream. The old answers stay in the history.

## Connect papers

The [example graph](graphs/evidence.context.json) connects seven papers with ten links. Ask which papers point to [Raphael et al.](https://pubmed.ncbi.nlm.nih.gov/24261372/) and why.

```bash
python3 frontier init
python3 frontier graph evidence.context --target pmid:24261372
```

Two papers cite it. A third link records our choice of a first read for a [published case](https://pubmed.ncbi.nlm.nih.gov/39330010/). We chose it retrospectively because the study distinguishes spread from a second cancer, benign disease and unresolved results. We knew the case outcome. This is a reading judgment. The study cannot tell us whether reading it would have changed care.

With the [local library](../papers/) installed, save only the direct citations among the selected papers. Use `--json show pmid:…` in place of `--json overlap …` for all recorded outgoing citations of one paper. Missing references are inconclusive.

```bash
python -m papers --json overlap pmid:39330010 pmid:24261372 pmid:19843719 \
  pmid:33097964 pmid:21257895 pmid:30666287 pmid:33883210 |
  python3 frontier cite evidence.context
```

Add your own observation and export a review copy. The link goes from the paper under review to the one you would open next.

```bash
python3 frontier relate evidence.context pmid:24261372 lead pmid:19843719 \
  "Compare how the two studies count inconclusive results." --at "Abstract, Results" --by reader
python3 frontier --json graph evidence.context --source pmid:24261372 > .local/review.json
python3 frontier import-graph .local/review.json
```

| Relation | Meaning of the target | Provenance |
| --- | --- | --- |
| `cites` | A reference listed by the source paper | PubMed snapshot, from `references` or `cites_selected` |
| `first_read`, `lead` | The first paper to read, or another candidate | Author, location in the target and reason |
| `supported_by`, `challenged_by` | Evidence for or against a claim in the source | Author, location and the specific claim being assessed |
| `uses_data` | A dataset release used by the paper | Reviewer, location **in the source paper** and scope of use |

The [SQLite table](paper-links.sql) keys each link by question, source, relation and target. Each source can have one first read per question. The [JSON Schema](paper-links.schema.json) defines the portable fields. Import also checks IDs, duplicates and self-links. Repeating the same graph adds nothing. A conflict rolls back that file. Import checks structure, so verify citation provenance against the named snapshot before relying on an unfamiliar file.

Filter with `--source`, `--target` or `--relation`. Export includes only the selected links, without notebook history. Review the free text before copying a file to `frontier/graphs/`. Use a public question ID from `agenda.json` there. Keep private investigations under `.local/`.

## Find reports using the same data

Start with [the biliary example](../research/cholangiocarcinoma/shared-data.md). Eleven reports use the same named release. The graph keeps each paper's **methods** separate from the citations recorded in PubMed.

```bash
python3 frontier init
python3 frontier graph cca.source --target data:gbd:2021
python3 frontier --json reuse cca.source data:gbd:2021 pmid:38642570
```

`reuse` compares the set of PubMed reports using a release with two clues in **this question's graph**. It counts unordered pairs linked by a direct citation in either direction, pairs that cite the supplied reference and their overlap. Check `citation_snapshots` before interpreting this comparison. Only recorded edges count. A sparse graph can miss many real links.

To record evidence, use `relate QUESTION PAPER uses_data data:NAME:RELEASE "Scope" --at "Methods, data source" --by READER`. Choose a stable lowercase name and release identifier and document what they mean in the study. A method citation alone cannot establish use. A shared dataset alone cannot establish identical estimates.

`init` adds `dataset_links` and a combined `research_links` view alongside existing `paper_links`, leaving prior entries intact. Exports containing dataset links use version 2. Paper-only exports remain version 1. Both are checked against the same [schema](paper-links.schema.json) and key rules.

## Look up evidence

For discovery across the installed collections, start with [paper search](../papers/). The notebook command below adds local question history and supports `--unseen`. Its default PubMed input is a four-topic screen. Pass a full native file explicitly when using that command to check coverage.

Run `uv sync --locked` and prepare whichever inputs you need.

| Input | Default location | Preparation |
| --- | --- | --- |
| arXiv titles and abstracts | `.local/arxiv/catalog-316/` | [Build the Parquet catalog](../data/arxiv/#build-a-local-catalog). |
| arXiv citation counts and text availability | `.local/arxiv/reading.duckdb` | [Prepare the reading index](../data/arxiv/markdown.md). |
| PubMed topic screen | `.local/pubmed-screen.duckdb` | Run `uv run --locked python frontier index-screen "$OUT/cohort.jsonl.gz"` on the [four-topic extract](../research/evidence-frontier/#build-the-full-study). |
| Full PubMed | Supply `--path "$PUBMED_ROOT/native/full.duckdb"` | Open a [native database](../data/pubmed/) read-only. |
| Candidate publication pairs | `.local/publication-links.parquet` | [Build the DOI comparison](../data/arxiv/#look-for-related-pubmed-records) from both collections. |

```bash
uv run --locked python frontier search arxiv "value of information" --titles
uv run --locked python frontier search arxiv "value of information" --titles --cited --available
uv run --locked python frontier search pubmed ctDNA resection
uv run --locked python frontier search pubmed ctDNA resection --unseen --limit 5
uv run --locked python frontier matches pmid:31467326
```

Search requires all supplied phrases, ignoring case. More title matches rank first, then newer years and the record ID. The output identifies the snapshot. PubMed queries omit records marked as retractions, retracted publications, expressions of concern or published errata. Check corrections separately when verifying a claim. A topic screen has narrower coverage than the complete database.

For arXiv, `--available` requires a nonempty Markdown extraction. `--cited` requires a citation match and orders results by the number of works citing the preprint in the July 2026 Crossref data. You can omit the phrases with `--cited`. Global ranks stay fixed when filtering. Records missing citation counts remain discoverable without that flag. Both filters work locally. Use [the reader](../data/arxiv/markdown.md#read-one-paper) to fetch a paper.

DuckDB joins results to the SQLite reference IDs in memory. `--unseen` excludes exact identifiers mentioned in notes or at either end of a paper link. A preprint and a journal record have different identifiers even when a DOI links them. `matches` retains all candidates, including ambiguous records and the snapshot versions. A shared DOI alone cannot establish independence.

To search inside the papers themselves, use the [offline Markdown search](../data/arxiv/markdown.md#search-the-markdown-offline). It can search one division or year and reuse the matching IDs for later queries.

## Keep personal work separate

Each worktree can have a different `.local/questions.sqlite3`. Rebuilding from Git restores reviewed entries. It cannot restore local history or merge another investigator’s notes. Give each notebook a separate backup location. The [schema](schema.sql) uses a local write-ahead log. Keep the live database and its journal files on the same local filesystem. Keep secrets and identifiable clinical information out of the notebook.

Use [SQLite’s online backup](https://sqlite.org/backup.html) while the notebook is in use. From the repository root, this example takes a private snapshot, checks a restored copy and leaves the live database in place.

```sh
python3 - <<'PY'
import gzip, sqlite3, tempfile
from contextlib import closing
from pathlib import Path

folder = Path(tempfile.mkdtemp(dir=".local", prefix="notebook-"))
archive = folder / "questions.sqlite3.gz"
with tempfile.TemporaryDirectory(dir=folder) as work:
    db = Path(work) / "copy.sqlite3"
    with closing(sqlite3.connect("file:.local/questions.sqlite3?mode=ro", uri=True)) as live:
        with closing(sqlite3.connect(db)) as copy:
            live.backup(copy)
    archive.write_bytes(gzip.compress(db.read_bytes()))
    restored = Path(work) / "restored.sqlite3"
    restored.write_bytes(gzip.decompress(archive.read_bytes()))
    with closing(sqlite3.connect(restored)) as check:
        assert check.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        assert check.execute("PRAGMA foreign_key_check").fetchall() == []
print(archive)
PY
```

The archive contains private text. Compression provides no encryption. Keep a protected copy on separate storage. The [release archive check](../releases/#check-a-restored-archive) covers saved study inputs only.

### Publish a reviewed finding

For a new public question, add a fresh ID to `agenda.json`, then run `python3 frontier/render.py > frontier/questions.md` and the tests. The page generator reads the public JSON in a disposable database. It never opens the local notebook. If an existing definition changes, `init` stops before importing anything. Review that difference in a new notebook or give the new question its own ID instead of overwriting an investigation.

For a result on an existing open question, append its `id`, short `body` and source `ref` to `findings.json` and regenerate the page. Each question can receive one such answer. Use a new linked question to test a revision or extension. The generated page requires every published answer's prerequisites to be resolved in the public records alone.
