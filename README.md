# Research Lab

Research Lab is a shared home for studies in medicine, supply chains, public investment and decision making. We use one question to connect them.

**Can an agent predict which missing piece of evidence will most improve a decision, then show that it helped on cases it has never seen?**

[Study results and replay commands](research/) · [Shared Lean proofs](proofs/) · [Search local papers](papers/) · [Explore the questions](frontier/questions.md) · [Start a local notebook](frontier/) · [How to test the idea](concepts/frontier.md)

A paper can describe an intervention. A grant can show who funded the work. Industry tables can suggest which inputs a hospital depends on. County data can show where to look next. Each source answers a different question, so we keep the links and their limits explicit.

**How the lab works.** Git holds questions, methods, source versions and reviewed findings. Private object storage keeps compressed inputs for replay. Local DuckDB files turn a chosen set of inputs into tables for a study. Start with [the data catalog](data/), [the US collections CLI](data/collections/) or [the study index](research/).

**Where to start.** [Which review could change a conclusion?](research/question-search/transfer-review.md) uses the overlap between two reading lists to plan 27 missing judgments. [Which measurement could change a decision?](research/micromachines/fork.md) tries the same idea with two simulated cameras. Both studies can be checked from Git alone. [Independent checks still needed](research/#what-needs-an-independent-check) include a comparison of surveillance policies and an audit of confident errors.

For new investigations, follow the [working guide](AGENTS.md). Git holds protocols, tools and reviewed findings. Large collections and private research inputs stay in local storage.

Start literature discovery in the [local paper browser and command line](papers/). Check the snapshot and open the source record before relying on a hit. Use live sources to fill a coverage gap, verify current or consequential claims, or follow an explicit request for web research.

**Which detail is worth a reading slot?** In [60 case searches](research/question-search/), using the type of question found a definitely relevant paper in the first five for 32 cases, up from 29 using the summary alone. A [second test on 30 new summaries](research/question-search/transfer.md) found 11 vs 9. Missing judgments could reverse both results. Try the [review planner](research/question-search/review.md) with `python3 research/question-search/review.py`.

The [early warning study](research/early-warning/) asks what evidence would show that detecting a recurrence sooner helps someone with cholangiocarcinoma. Even deciding which papers to combine is difficult. A report mentions 53 participants from a smaller cohort. The study it cites is restricted to a cancer site with just 35 participants in the larger report. [Check the counts](research/early-warning/cohorts.md) and see what remains unresolved.

**Can we predict which measurements are worth buying?** In [6,856 flight forecasts](research/transit/), paying for updates helped. Checking the closest calls saved more than the model's preferred choices. In [28 replication forecasts](research/replication/), even stopping did better than the model. An [exact example of hidden motion](research/micromachines/measurement.md) shows why the timing of the next measurement can matter more than the number of measurements.

| Area | What you can do |
| --- | --- |
| [Papers](papers/) | Search PubMed and arXiv together. Read an abstract, find a passage in local Markdown or compare recorded references. |
| [Questions](frontier/) | Connect questions and papers in SQLite. [Record citations and reading suggestions](frontier/#connect-papers) and share a reviewed graph as JSON. |
| [Data](data/) | Build a [PubMed](data/pubmed/) warehouse, [link arXiv and journal records](data/arxiv/), [rank preprints and read selected papers](data/arxiv/markdown.md), or inspect a [shipment model](data/supply-chain/) small enough to check by hand. |
| [Research](research/) | [Check a claim about two papers](research/agent-language/), explore [which paper to read next](research/evidence-frontier/), compare [decision policies](research/value-of-information/), [screen reported statistics](research/statistical-checks/), or [trace changes in reported methods](research/cholangiocarcinoma/). |
| [Concepts](concepts/) | Work through the value of a second question, how to model uncertainty and cost, and [what a research language could verify](concepts/research-language.md). |

**Which films deserve a second look?** In a [chest X-ray replay](research/second-read/), revisiting the largest disagreements between AI and a reader missed 22 fewer panel positives but made 53 more extra positive calls than revisiting the least certain readings. A [reader count audit](research/second-read/units.md) explains why 227 people generated 326 session identifiers.

## Choose a question

**When should an agency check a missing publication?** In the [funding study](research/grant-traces/), 556 of 711 early gaps had a paper by year five. A [second cohort](research/grant-traces/transfer.md) showed why the first attempt at prioritizing checks fell short. [Trace a paper](research/grant-traces/#follow-one-paper) through USAspending, NIH and PubMed.

From the repository root with Python 3.12–3.14, create a private notebook. These commands use the standard library.

```bash
python3 frontier init
python3 frontier next --goal lab.challenge
python3 frontier next --minutes 30
python3 frontier show cca.reuse
```

## Try a decision

Start with a late shipment. If you have time for one check, call the supplier. With time for two, look at tracking first. In the [synthetic example](data/supply-chain/), a current scan rules out the need for a call in 60% of cases. More time for questions actually **lowers** expected spending.

```bash
python3 research/value-of-information supply --trace
```

| Questions allowed | Best first move | Expected cost | Expected net utility |
| ---: | --- | ---: | ---: |
| 0 | Wait | 0.00 | 0.00 |
| 1 | Call | 1.00 | 1.00 |
| 2 | Check tracking | 0.90 | 3.10 |

Try `python3 research/value-of-information rounding --trace` for a case where either observation alone is worthless. The [experiment](research/value-of-information/) compares exact planning with one-step lookahead and tabular Q-learning.

## Try a research program

Run a [seven-sentence search](research/agent-language/biliary.plan) on invented records and check a citation against the source. Changing 2022 to 2023 makes the check fail.

```bash
python3 research/agent-language demo --claim 'In biliary, paper 201 cited both 11 and 12 in 2022.'
```

The [PubMed experiment](research/agent-language/) asks how often two papers that seem unconnected in a narrow search already have a link in a wider one.

## Try the PubMed pipeline

On Linux with [uv](https://docs.astral.sh/uv/), build a temporary example from invented XML records. The first command installs the locked Python packages. The demo itself runs offline.

```bash
uv sync --locked
(cd data/pubmed && uv run --locked python -m warehouse.demo)
```

The example applies a revision and a deletion, builds a DuckDB database, counts citations, and flags one deliberately mismatched p-value for review. The [PubMed guide](data/pubmed/) shows how to keep this database for SQL queries or fetch a sample from the National Library of Medicine.

The repository includes code, documentation, synthetic examples, published aggregate estimates and derived research summaries. Supply-chain weights and payoffs are illustrative. Clinical examples contain no patient records. The literature tools produce leads for manual review.

## Check the lab

Run `just releases` to find a study version and its required files. Try `just replay lab-v1` with Git alone. [Named releases](releases/) keep the original SQL, shared code, dependency lock and input hashes together.

Use `just marts` to see [versioned DuckDB inputs](data/marts/) for specific questions. With the private files installed, `just study-sql research/statistical-checks/interval_counts.sql` opens the saved query's exact population. The seven versions share 11 files totaling 56.4 MiB in the reference build.

To check the original study inputs and code together, run `just replay marts-v1 marts .local/marts` for the published summaries and `just replay marts-v1 queries .local/marts` for the complete set of PubMed queries. [Rebuild a missing version](releases/#rebuild-an-old-warehouse-version) from the original sources.

With Python 3.12–3.14 and `just`, run `just verify-public` from a fresh checkout. It checks the public questions and graph round trip in a temporary database, the [two cameras](research/micromachines/fork.md), [printed counts](research/statistical-checks/percentages.md), [vehicle schedules](research/early-warning/spillover.md) and [27-review policy](research/question-search/transfer-review.md). It needs no third-party Python packages, private data or network access.

The full unit tests use the locked environment.

```bash
uv run --locked python -m pytest -q
```

With `just` and ShellCheck installed, `just qa` also checks formatting, lint, and the SQL launcher. The tests use temporary databases and simulated cloud storage. They require no R2 account or PubMed download. With [Lean and SWI-Prolog](research/early-warning/#reproduce-the-checks), `just logic` proves the count bounds and compares two independent enumerations.

The warehouse checks for 5 GiB of free space even on tiny fixtures. `just qa` and `just pubmed` use the ignored `.local/tmp` directory by default. Set `TMPDIR` to another volume to override it. The production checks stay in force.

`just docs` checks local documentation links and the [study index](research/). `just verify-saved` runs nine checks with the required private inputs installed. Run `just --list` for individual checks.
