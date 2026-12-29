# What depends on this finding?

[Challenges](knowledge-index.md#challenges) · [Reused papers](knowledge-index.md#most-reused-papers) · [Assumptions](knowledge-index.md#assumptions) · [Claims](knowledge-index.md#claims) · [Models](knowledge-index.md#models) · [Evidence](knowledge-index.md#evidence) · [Papers](knowledge-index.md#papers) · [Lean results](knowledge-index.md#proofs) · [Questions](questions.md)

Start with a claim, a paper, a source file or a theorem. Follow **why** to its inputs. Follow **impact** back to each place that uses it. An arrow reads **depends on**. A result on the review list needs a person to check what changed. The graph cannot decide whether it is wrong.

## Three different ways the argument could fail

| What comes under review | What to check | What survives that change alone |
| --- | --- | --- |
| [Treating export breadth as spare capacity](../research/export-entry/breadth.md#a-deliberately-fragile-application) | The hypothetical country ranking. A different definition of breadth already reverses the ordering. | The observed counts and the proof that committed units alone leave the gain undetermined. |
| [Repeating a historical dispatch increase](../research/data-centers/power-gate.md#what-would-have-to-run-harder) | The projected energy balance. Trace the choice back to the eligible plant panel and its source files. | The independent [ideal storage result](../research/data-centers/hourly.md#a-limit-we-can-prove). An annual balance alone cannot certify hourly service. |
| [A buyer pays up to a known ceiling](../research/productive-capacity/income.md#an-optional-price-model) | The proposed price. The answer can depend even on who wins a tie. | The accounting identity for any pair of observed payments. |

The first example has two distinct paths. The **empirical** branch runs from `claim:proxy` through `assumption:breadth-transfer` to `evidence:export-counts`, the scale rule, code, input digests and Atlas downloads. Only the inputs to that rule are observed. The bridge to actual spare capacity remains contested. The **mathematical** branch goes through `claim:gain` to a theorem about common funding limits and usable stock. Evidence belongs on the application. Removing the bridge leaves the conditional theorem intact.

## Full papers and review priority

The [paper standard](../research/paper-standard.md) explains the [editorial register](full-papers.json). Each [full paper](knowledge-index.md#full-papers) appears first among matching `just knowledge find` results. `just knowledge priority --kind model` weights a model's downstream papers by editorial priority, two points for a full paper and one otherwise. Each distinct paper counts once, including indirect uses. Multiple paths, mere citations and self-reference add no points. The weights determine review order only. `just knowledge rank` keeps the original reuse counts.

## Look up a dependency

For a trace from a measurement to a proof, try `just knowledge why claim:november-energy`. The [Texas study](../research/data-centers/texas.md#what-the-measured-peaks-bound) uses the sum of individual peaks reported on [page 9](https://www.ercot.com/files/docs/2026/12/17/ERCOT-Monthly-Operational-Overview-November-2026.pdf#page=9). The [record](lineage/peaks.json) names the archived file, extraction code, empirical assumption, coverage hypothesis, calendar convention and imported theorem. The [numerical check](../proofs/CheckPeak.lean) passes the reported integers through Lean. A change to the calendar alone should flag the monthly energy bound while leaving the common-hour power bound intact.

Run from the repository root. These commands use the Git file list and current worktree contents. They need the locked Python environment. They never query the private notebook, raw data or a live source.

```sh
just knowledge find transfer
just knowledge why q:worlds.design --kind assumption
just knowledge why assumption:dispatch-repeat --kind input --limit 5
just knowledge impact lean:ResearchLab.Flow.deadline_iff --kind question
just knowledge impact assumption:breadth-transfer
just knowledge impact assumption:local-month --kind claim
just knowledge why claim:november-energy --kind field
just knowledge impact research/data-centers/operator-files.json#/tx-peak.pdf --kind claim
just knowledge impact https://dataverse.harvard.edu/api/access/datafile/13685115 --kind claim
just knowledge impact arxiv:0909.3890 --references --depth 1
just knowledge shared model:breadth model:entry --kind entry
just knowledge shared research/data-centers/power-gate.md research/data-centers/turbines.md --kind evidence
just knowledge shared model:peer-vote model:reader-stream --kind input
just knowledge rank --kind paper --limit 10
just knowledge risks
```

The default walk shows a shortest path to each recorded dependency or consumer. The final edge expanded during the search has a reason and location when available. A kind filter hides rows while keeping intermediate steps in the path. Raise `--limit` for a long list. The JSON export retains every path's individual edges. `rank` counts distinct downstream papers, even if several routes lead to one paper. The count measures how much to recheck. It says nothing about the probability of error.

A citation, import, preliminary reading, challenge or prerequisite for a research question can be useful context. Add `--references` to include them. `risks` lists contested or withdrawn entries and explicit challenges. An entry without a recorded challenge can still be wrong.

## Compare the claims in a paper

`just knowledge brief research/trade-stop/commitment.md --without assumption:lot-independence`
lists shared assumptions once, then the extra premises, existing concerns, test and location for each reported claim. A shortest dependency path marks each result to recheck. Pass more papers or claim IDs to compare them. Repeat `--without` for several withdrawals. Use `--json` for a machine-readable review.

In the [order study](../research/trade-stop/commitment.md), withdrawing independence reopens four calculations. The one-report rule has no path to independence. It still requires an accurate report before commitment and a particular definition of success. Changing the objective calls for a new comparison even when two numbers happen to match. The command never edits the graph. It considers directly reported claims and their recorded dependencies. Missing edges and omitted claims can hide a real effect. For an actual correction, compare the saved graph as well.

## Look for shared evidence

The [export breadth calculation](../research/export-entry/breadth.md) uses three tables. The [entry forecast](../research/export-entry/forecast.md) uses two. The `shared` query above finds **one** common Atlas entry, the four-digit product table. The same source can enter a different analysis under a different name. Use `--kind input` for byte identity, `--kind article` for publication IDs, and `--kind assumption` for common premises. With `--references`, background citations also enter the comparison.

Trace an example with `just knowledge why assumption:dispatch-repeat --kind entry`. The dispatch estimate depends on five November inventories and five generation files. The combined replay reads earlier years for another calculation. The two uses have different exposure to an upstream correction. An entry ID uses the manifest path followed by a JSON Pointer, such as `research/data-centers/output-files.json#/f923_2022.zip`. For a change affecting the release as a whole, inspect its entries with `--references --depth 1`.

Sharing a file can mean using disjoint rows. Different files or article identifiers can describe the same people, sites or underlying observations. Check the population, unit, period and follow-up in [the notebook](README.md#find-reports-using-the-same-data). For example, the [six-effect table](../research/evidence-frontier/effects.csv) records an earlier related report in the notes. That reference is not a seventh estimate. A lack of shared links never proves independence.

The [turbine schedule](../research/data-centers/turbines.md#why-december-deserves-a-closer-look) and the [power study](../research/data-centers/power-gate.md#which-2027-projects-were-already-underway) draw on the same [Yates disclosures](lineage/disclosures.json). A delivery report and a projected start leave acceptance dates and alternative offers unknown. The [open capacity question](questions.md#worlds-slack) therefore records a lead only. Reproduce the disclosure checks with `just replay capacity-2027-v1 capacity-2027-data .local` and the [archived inputs](../research/data-centers/README.md#2027-replay).

## Correct a source or retire an assumption

1. Run `just knowledge impact ID` and save a private snapshot before the edit. For an upstream correction record the original ID, exact version, changed field or passage, and how to recognize affected uses.
2. Keep the old [release](../releases/). Add the replacement under a fresh ID when the meaning changes. Mark a superseded premise `withdrawn` and keep the old explanation. Use `challenged_by` for contrary evidence and `contested` for a live dispute. Keep a disputed extrapolation out of a real forecast pending owner review.
3. Inspect both the old and new dependents. Recheck the data, derived result, calibration, conditional application and higher conclusions in that order. Record what survived and why in the affected studies. If the proof statement changes, check its downstream uses with Lean too.
4. Review the public diff and regenerate the reading copy. Stage new dependencies before indexing. Pin a corrected result to a new tested commit. A graph snapshot contains the public research only.

```sh
mkdir -p .local
just knowledge export > .local/before.json
# After editing and staging new paths
just knowledge changes .local/before.json --kind claim --explain
just knowledge changes .local/before.json --kind paper --explain
just knowledge index > frontier/knowledge-index.md
just verify-knowledge
```

`changes` compares file digests, cited sections, node metadata and dependency edges and follows **both** graphs. A deleted link can otherwise make its former consumers invisible. A change to a calibration paragraph brings its application back for review. New or revised contrary evidence also flags its target. Use `--explain` for one shortest route to a reason per alert. Additional reasons may exist. A changed dependency can flag a paper whose text is identical.

Use a named release with a graph, for example `just knowledge changes @capital-v1 --kind paper --explain`, to rebuild the baseline if you have no export. The release comparison uses the current extractor with the earlier public files. The export retains the actual recorded edges and base commit even between releases.

The graph cannot detect a change at an external URL until someone checks and records a new version. A change anywhere in a shared file can flag multiple results. Check the cited location before treating each as affected.

The first graph in `capital-v1` recorded some disclosures only as links or as parts of larger manifests. The [review of those citations](lineage/disclosures.json) added specific evidence for six papers. The data-center overview also uses one of them. Comparing `capital-v1` with `knowledge-v1` under the same extractor shows those seven review items. An export made with the earlier extractor also flags changes in how whole manifests and PDF pages are linked. Neither difference is a revision to the paper text.

For a specific number, use a reviewed target such as `field:research/data-centers/operator-results.json#/ercot/approved_loads_nov_2026/hours`. A missing or nonnumeric field fails the check. With two snapshots, `changes` compares each selected value independently. A withdrawal of the entire file via `impact` includes all of its fields. Check units, keys and population definitions separately. Use a whole-file dependency too when adjacent metadata can change the meaning.

## Add a paper, model or proof

- Give the paper a question, scope, units, comparison, source versions and a test that could change the conclusion. Keep methods, results and interpretation distinguishable. Link precise passages in the study and reuse existing internal studies by path.
- Add a small JSON file to [lineage](lineage/) or extend a related one. The [trade](lineage/trade.json), [dispatch](lineage/electricity.json) and [income](lineage/income.json) examples show complete paths. A node needs a stable ID, title, status and specific test. A link needs a source, relation, one or more targets, an existing Markdown location and the reason for the connection. File paths start at the repository root.
- Use `reports` for a paper's claims, `uses` for required inputs, `assumes` for a premise, `calibrated_by` for evidence or a model used to set it, and `applies` for a named theorem. Trace an empirical premise through to its measurements. Record hypotheses, invented scenarios and observations separately. Use `context` for inspiration. When a question uses just one finding, link the question directly to that claim.
- For a citation to an archived URL, link the specific entry that supplied the observation. Use `context` on that entry for background only. The check matches PDF page links to the underlying URL. If a whole manifest is a required input, all its entries count as dependencies. Point to individual entries when the study only needs a subset. Check the version manually if the same URL served more than one file.
- For Lean, [refresh the compiler record](../proofs/README.md#trace-and-revise-a-proof). Record why the application satisfies each hypothesis. Keep vendor versions and file checks with the [proof library](../proofs/). Include the replay command for numerical inputs.
- Run `just knowledge gaps`, `just knowledge check` and `just qa`. Also run `just verify-proofs` when Lean changes. The checks reject missing primary links, unreviewed program or record files, dangling targets, missing source locations, stale proof digests, uncovered named theorems, dependency cycles and empirical premises without calibration.

## Coverage and limits

The [extractor](knowledge_sources.py) records versioned files, Markdown links, recognized article and trial IDs, reviewed CSV tables, JSON input hashes and URLs, public notebook records, static program references and [compiled proof dependencies](../proofs/declarations.json). A research document includes study READMEs and reports. Protocols and forms are separate. [Reviewed links](lineage/studies.json) record main inputs and cross-study dependencies. The [archive links](lineage/archives.json) identify frozen inputs by release and file. The file inventory is broader than the set of arguments reviewed premise by premise. Legacy assumptions inside prose or programs still need explicit review. A program import alone cannot tell us what ran. An identifier in a literature search does not establish support.

An `empirical` assumption must link to observed evidence or a calibrated model with a recorded source. This describes how it was selected. It supplies no guarantee that it transfers to a different population, year or intervention. Keep error ranges and competing definitions in the study. A proof establishes the implication under its stated hypotheses. No threshold in this system promotes an estimated probability to a logical truth.

The direction of derivation follows the distinction between usage and derivation in [W3C PROV-DM, sections 5.1 and 5.2](https://www.w3.org/TR/prov-dm/). The [relations and checks](knowledge.py) are local to the lab. They carry no assumption of causal identification or independent evidence.
