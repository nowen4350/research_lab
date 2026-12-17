# Working in Research Lab

Keep the research reproducible from Git. Keep the underlying collections private. Start with the [lab overview](README.md) and the closest study README.

## Pick up an investigation

- Run `git status -sb`. Preserve unrelated work. Check [open questions](frontier/questions.md) and `python3 frontier show ID` before repeating a study. Run `python3 frontier init` when setting up or bringing in new public entries.
- Search the [local paper library](papers/) first. Record the snapshot, identifiers, query, filters and missing coverage. Verify important claims against sources. Use live searches for verification, gaps and explicit requests.
- Put each investigation in `research/<topic>/`. Link it from [research](research/README.md). Reuse a nearby script or add a small command with a test. Keep shared ingestion recipes in [data](data/README.md), reusable reasoning in [concepts](concepts/README.md), and notebook operations in [frontier](frontier/README.md).
- Prefer compact Markdown and JSON. Build screens only on request.

## Record what changed

- State the question, comparison, budget and success criterion. For a held-out test, commit the protocol and a digest of predictions before scoring. Label exploratory work and changes after seeing results.
- Record the input version, exclusions, denominators, uncertainty, failure cases, exact commands and next discriminating check. Distinguish retrieval relevance, decisions and patient outcomes.
- Use [paper links](frontier/README.md#connect-papers) for citations and reading judgments. Review the reason and source locator. Add new public questions under fresh IDs in `frontier/agenda.json` and regenerate `frontier/questions.md` with `python3 frontier/render.py > frontier/questions.md`. Preserve existing seeded definitions and local notes.

## Keep Git small

- Commit research code, protocols, tests, source links, schemas, small synthetic fixtures, reviewed paper graphs and aggregate findings. Include negative results.
- Put inputs and intermediates under `.local/<topic>/` or an existing private warehouse. Reuse existing caches. Open source databases read-only. Keep case text, medical details, full papers, downloaded datasets, labels, individual rankings, notebooks, logs and credentials out of Git.
- Run `just qa` and the study's reproduction check. Check that real cases ran. Review `git diff --cached` and run `just audit` before pushing. The audit catches paths and common formats. Review text and JSON for private material yourself.
