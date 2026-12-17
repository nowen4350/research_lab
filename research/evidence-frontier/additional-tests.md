# Follow-up designs

These are exploratory. The NIST 2019 results in [the primary replay](protocol.md) were visible before these questions were framed. Treat the primary ordering as frozen.

## Pay for missing context

Imagine that the disease is known. A reviewer's options are to stop, to open one more paper or to spend some time retrieving a field that already exists in the brief. This is a search exercise with no test ordering. The field may contain a gene, variant or another molecular description. The public topic already includes it. The replay masks it.

Use the same split, same BM25 lists and same utility as before. Use five units total. Opening the next unread abstract costs one unit. Fetching context consumes 1, 2, 3 or 4 units and adds no direct reward. All units cost 0.05 in the score. After lookup use the disease-plus-field order and skip papers already opened. The label for an opened paper remains a judgment for the complete question. Even the disease-only pool was selected for that question. These simulated costs and the availability of a complete field favor some policies.

Compare reading disease results, buying context first, buying it after one miss, and a planner trained on the 80 earlier topics. Fit a small decision tree by backward induction under a uniform empirical distribution of training cases. Branch on the grades seen, never on the concealed field or a future grade. The lookup changes the order of unseen papers. It does not reveal whether the next one will succeed. With no observed training history to match, continue reading the current list. Stop at grade 2. Report top-grade counts and net utility. This estimates the value of context for a retrieval task selected for molecular detail. It cannot establish the value of any diagnostic procedure.

## Pay for full text

Use the [Evidence Inference 2.0](https://evidence-inference.ebm-nlp.com/download/) prompt and annotation files. Exclude the three lists flagged by the authors. Keep accepted labels with accepted reasoning and a usable PubMed abstract matched by unique PMC identifier. A prompt is one comparison for one outcome. Treat it as an opportunity to read beyond the abstract when **none** of its accepted evidence rows were marked as coming from the abstract. This is where the reviewers went. The same result might also be stated elsewhere.

Use the authors’ article splits. Fit on train only. Compare random selection in expectation to prioritizing low overlap of outcome words with the abstract and to a smoothed empirical estimate using overlap bins for the outcome, intervention and comparator. Use no label, answer text or reviewer features to rank. Break ties by a fixed hash. Evaluate 10%, 25% and 50% budgets on the test set. Also check the 25% rule with one deterministic question per article. The estimates simulate separate review assignments. They measure how often opening a full paper would reach a question whose cited evidence went beyond the abstract, without pricing actual staff time or predicting patient outcomes.

## Next validation with independent questions

Prepare a prospective set of public, fictionalized imaging vignettes. Have a reader specify the clinical setting, comparator, outcome and time horizon **before** seeing any candidate paper. Freeze the questions. Reserve completely new trial families, including studies that report reassuring or inconclusive results. Include deliberately unanswerable questions and ask reviewers to mark uncertainty.

Randomize the order in which reviewers see a standard term search or a trial-linked search with a full-text suggestion. A different reviewer sees each version of a case to avoid remembering the answer. Give each the same time limit. Log the initial answer, sources opened, time, final answer, confidence, and all unresolved fields. A separate blinded panel should identify the trial, actual comparison, endpoint, denominator, time horizon and uncertainty from the full record. Start with a small pilot to estimate reviewer variation before sizing a comparison.

The primary outcome is more correctly supported answers within the time limit. Report unsupported confident answers, correct abstentions and time separately. Estimate differences with repeated cases, shared trials and readers clustered appropriately. Compare against a simpler policy that always asks for the missing field first. Discard the more complex policy if it saves reads by increasing unsupported answers. A later clinical study would need its own patient-centered outcome and oversight.
