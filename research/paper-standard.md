# Writing a full Research Lab paper

Use this route when a result is worth citing across studies. Keep briefs available for exploration, intermediate estimates and individual proofs. A full paper earns extra review attention through an explicit decision to promote it. Length, favorable results and formal notation earn no credit on their own.

## Choose the claim

Start with the strongest sentence a skeptical reader could defend after following the evidence. State the decision, unit, timing, population or model class, comparison and condition that could reverse it. Give the reader one reason the result changes what they would measure, compute or do. If several examples use the same technique, select the one with the most consequential test. Keep supporting demonstrations in the linked notes.

For a new investigation, use the [lab workflow](../AGENTS.md). For a synthesis, cite the internal results at their exact locations. Identify shared inputs and say whether a second calculation provides independent evidence. Preserve earlier releases and corrections.

## Practices to borrow

These are examples of research design. Adopt the relevant move and write the argument in the lab's own words.

| Paper and passage | Decision for an author |
| --- | --- |
| [Davies et al., Nature, 2021, PDF p. 3](https://www.nature.com/articles/s41586-021-04086-x.pdf#page=3) | Show the promising claim that failed. A specially chosen counterexample changed the mathematical statement even after success on several datasets. Preserve the failing case. |
| [Degrave et al., Nature, 2022, PDF pp. 3–5](https://www.nature.com/articles/s41586-021-04301-9.pdf#page=4) | Give simulation and hardware separate endpoints. Identify the exact trial that connects them and the operating envelope it covers. |
| [Carvalho et al., Quarterly Journal of Economics, 2021, PDF pp. 28–29](https://www.kellogg.northwestern.edu/faculty/alirezat/JapanEQ.pdf#page=28) | Test a rival network. Say what the placebo preserves and why the effect should weaken when the mechanism is broken. |
| [Immler, Journal of Automated Reasoning, 2018, PDF pp. 1 and 6](https://link.springer.com/content/pdf/10.1007/s10817-017-9448-y.pdf#page=1) | Identify the statement a proof assistant certifies. Separate search, approximation, containment of numerical error and assumptions about the system. |

[Source versions and passages](trade-stop/stock-readings.json) are pinned with the [first application](trade-stop/stock-fit.md). These papers were selected for different methods. They are not a ranking of journals.

## Write for replication and disagreement

- **Abstract and introduction.** Give the question, closest comparison, main estimate or bound, strongest exception and scope. Explain what a reader can conclude beyond the nearest prior result.
- **Related work.** Search the local library, then primary sources and competing explanations. Record database versions, full queries, filters, dates, identifiers, searches with no hits and access limits. Follow substantive citations to the source and section. Explain how inputs, outcomes and assumptions differ. Reserve claims of exhaustive coverage for a reproducible systematic search.
- **Methods.** Make the question executable. Name each variable, unit, information set, decision time, baseline, objective and resource budget. Separate measured inputs from chosen ones. Explain selection, missingness, exclusions and leakage. Mark which choices preceded the results.
- **Results.** Give the strongest simpler alternative a fair test. Put absolute outcomes beside relative improvements. Show uncertainty in the units that matter. Give one table or figure a reader can interpret without the code, including denominators and data provenance. Link complete comparisons, including failures.
- **Challenge.** Change a material assumption or break the proposed mechanism. Report reversals and unresolved cases. Ask which alternative world could generate the same observations. Specify a measurement that distinguishes it.
- **Discussion and disclosures.** Separate what was observed, inferred and proved. Report exploration, conflicts, access gaps, assistance, independent review status and limitations relevant to the claim. Name a plausible failure that the current checks cannot detect.
- **Reproduction.** Link the source ledger, executable checks, pinned release, code and claims in the graph. Give the fast command first. State exactly what needs private inputs. Include numerical tolerances or exact units, and keep failed runs or changes to the protocol discoverable.

Use the pieces appropriate to the claim. An empirical prediction needs a genuine holdout or an explicit retrospective label. A mechanistic explanation needs an alternative mechanism and identifying evidence. For a theorem, give the quantifiers, proof idea, witness, exact limits and a separate test of the bridge to observations. Distinguish a proof of feasibility from one of optimality. A counterexample can be the headline.

## Promotion and revision

Keep the manuscript in its existing `research/<topic>/` folder. Link it from the local README and [study index](README.md). In a review section record the contribution, checks that ran, the strongest surviving threat and whether another reader has reviewed the result. The designation is an internal editorial choice. It confers no independent peer review or higher probability of truth.

1. Verify the release and use [reviewed lineage](../frontier/knowledge.md#add-a-paper-model-or-proof) to attach the paper to its exact claims, evidence and assumptions. Link the paper to its release with `uses` and its headline claim with `reports`.
2. Enter the reviewed version in [the register](../frontier/full-papers.json). Use the repository path as key. Record the version, SHA-256 of the final Markdown, claim ID, release path and the review heading's anchor. A changed manuscript, a withdrawn or contested headline or a broken release link needs a fresh check. Remove the entry to return it to ordinary status without deleting its history.
3. Stage the public paths. Regenerate the index, inspect the displayed result, run the [lab checks](../AGENTS.md) and verify the headline with `just knowledge why CLAIM`. Run an impact check on its weakest premise. Record which claims survive.
4. The [reading index](../frontier/knowledge-index.md#full-papers) highlights full papers. `just knowledge find` puts matching full papers first. `just knowledge priority` gives two review points per distinct downstream full paper and one per other paper. `just knowledge rank` still counts reports once. The weighting is a transparent editorial convention. It never multiplies evidence, changes a prior or turns citations into dependencies.
