# Working in Research Lab

Keep the research reproducible from Git. Keep the underlying collections private. Start with the [lab overview](README.md) and the closest study README.

## Pick up an investigation

- **Lab hosts.** Run research jobs, simulations, replays and QA on the PN51 (`fedora@data-server`). Keep `wow-server` available for coordination and lightweight edits. Use `/srv/data/research-lab/repo` on the compute host with `.local/source-cache` linked to the read-only source cache. Fetch changes into a separate branch and preserve outstanding work.

- Run `git status -sb`. Preserve unrelated work. Check [open questions](frontier/questions.md) and `python3 frontier show ID` before repeating a study. Run `python3 frontier init` when setting up or bringing in new public entries.
- Search the [local paper library](papers/) first. Record the snapshot, identifiers, query, filters and missing coverage. Verify important claims against sources. Use live searches for verification, gaps and explicit requests.
- Put each investigation in `research/<topic>/`. Link it from [research](research/README.md). Reuse a nearby script or add a small command with a test. Keep shared ingestion recipes in [data](data/README.md), reusable reasoning in [concepts](concepts/README.md), and notebook operations in [frontier](frontier/README.md).
- Prefer compact Markdown and JSON. Build screens only on request.
- Give each study one entry point in its README. Document the fastest check that uses existing files before the commands for a full rebuild. Keep live downloads opt-in for replay. Promote a tool to a shared directory when another study needs it.
- Keep study definitions, SQL and scoring with the study. Share loaders and stable data contracts. Version changed inputs and recipes side by side. Key caches by source and recipe, never by a mutable “latest” path alone.
- For small studies prefer read-only DuckDB attachments and temporary views in memory. Keep SQL in Git. Materialize only when repeated scans or joins justify the writes, with a versioned cache and a replay check.
- For repeated warehouse queries, check `just marts` and reuse a [named set of DuckDB tables](data/marts/) when its population fits. Keep query bindings in the study and source dependencies in the warehouse. Compare new projections with the original SQL on full inputs, test an empty cache and a warm one, and retain older locks. Keep DuckDB files, receipts and drafts private.
- Preserve [named releases](releases/). For a changed shared dependency or published result, replay the affected prior check from its pinned tree and test the current one. Pin new results to a tested commit and input digests. Add a release for a correction and explain the change. Never rewrite an old release or replace the inputs it needs.
- A worktree has its own private files. When pinning new inputs on the PN51, copy the missing objects named by that release into `/srv/data/research-lab/repo/.local/releases/sha256` without overwriting existing files. From the checkout with the new manifests, run [`just verify-archive /srv/data/research-lab/repo/.local/releases/sha256`](releases/#check-a-restored-archive). Keep notebook backups and external datasets separate.
- Put the replay command and input requirement in the [study index](research/README.md). Run `just docs` after moving pages. It checks local links, headings and the index against published paths. Use `python3 frontier next --goal ID` for work that advances a particular dependency chain.

## Full research papers

For a full paper or a brief worth promoting, follow the [paper standard](research/paper-standard.md). Keep the manuscript in its study folder. Record the exact version, headline claim, release and review in the [register](frontier/full-papers.json). Preserve ordinary briefs. The graph's review priority is editorial and has no bearing on evidential strength.

## Lean proofs

- Follow [the Lean layout](proofs/#where-a-proof-belongs). Use the pinned project in `proofs/` for new work. Put reusable mathematics in `ResearchLab/` and study applications in `Studies/`. Keep published standalone proofs replayable.
- Import new modules directly from their library entry point. Link each application from the study with its hypotheses, units, theorem name and the check for any numerical inputs. Keep paper-only claims as explicit hypotheses. Run `just verify-proofs` as well as the study replay. Python QA does not run Lean.
- Give every named result a companion research note. Run `just proof-links` after changing Lean and review the compiled dependency changes. Put assumptions connecting the result to measured inputs on the application. State their scope, evidence and failure test.

## Keep the knowledge graph current

- Follow [the dependency guide](frontier/knowledge.md). For each research note record its primary evidence, models, reused studies and relevant questions in `frontier/lineage/`. Cite the precise source for any borrowed premise. Keep untested choices explicit and seek owner review before using a contested assumption for a real forecast.
- Before correcting a source run `just knowledge impact ID` and save a private export. Recheck the affected claims, including ones that lose a link. Stage new files, refresh `frontier/knowledge-index.md` with `just knowledge index` redirected there, then run `just knowledge check`. A citation alone does not establish dependence.

## Record what changed

- State the question, comparison, budget and success criterion. For a held-out test, commit the protocol and a digest of predictions before scoring. Label exploratory work and changes after seeing results.
- For decisions that others can respond to, record who knows what before each commitment and whose outcomes become observable. [Test the recommendation](research/trade-stop/selection.md) under a plausible change in who accepts or who can react. If available evidence permits opposite decisions, report the ambiguity and the observation that would resolve it.
- Record the input version, exclusions, denominators, uncertainty, failure cases, exact commands and next discriminating check. Distinguish retrieval relevance, decisions and patient outcomes.
- Use [paper links](frontier/README.md#connect-papers) for citations and reading judgments. Review the reason and source locator. Add new public questions under fresh IDs in `frontier/agenda.json` and regenerate `frontier/questions.md` with `python3 frontier/render.py > frontier/questions.md`. Preserve existing seeded definitions and local notes.
- When several papers reuse a dataset, [record the release](frontier/README.md#find-reports-using-the-same-data) only where the paper documents its use. Check the population, measure and period separately before combining estimates. Keep citations, shared sources and overlapping observations distinct.
- When a published question meets its original test, append a short sourced result to `frontier/findings.json` and regenerate the questions page. Leave partial answers in the study. Update the remaining public step in `frontier/progress.json` when it changes and remove that entry when the question closes. Preserve the original definition. Use a fresh linked question for a changed test.

## Keep Git small

- Commit research code, protocols, tests, source links, schemas, small synthetic fixtures, reviewed paper graphs and aggregate findings. Include negative results.
- Put inputs and intermediates under `.local/<topic>/` or an existing private warehouse. Reuse existing caches. Open source databases read-only. Keep case text, medical details, full papers, downloaded datasets, labels, individual rankings, notebooks, logs and credentials out of Git.
- Keep a short private run index beside the files when several runs share inputs. Name the reference run, the comparison runs and their checks. Include the input version and state what is safe to regenerate. Add ignore rules and a test for new private output names.
- Run `just qa` and the study's reproduction check. Check that real cases ran. Review `git diff --cached` and run `just audit` before pushing. The audit catches paths and common formats. Review text and JSON for private material yourself.
