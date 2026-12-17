# Does telling search what the reader needs help?

A reader has time for five abstracts. The case summary is available. Does it help to know whether the question is about diagnosis, testing or treatment? This is a test of finding articles with existing relevance judgments. It cannot establish the right diagnosis, the effect of an intervention or the benefit to a patient.

## Design fixed before scoring

Use all 30 [2014](https://trec.nist.gov/data/clinical2014.html) and 30 [2015](https://trec.nist.gov/data/clinical2015.html) NIST Clinical Decision Support topics. Use the short summaries, never the long descriptions. The 2015 Task B file adds a working diagnosis to the 20 testing or treatment questions. Reserve that field for a separate comparison. The topic counts, field layout and track descriptions were available at design time. These are historical benchmarks with public judgments. This exercise separates prediction from scoring and makes no claim of blinding the original assessors or of a new clinical trial.

**Freeze.** Commit this protocol. Produce ranks without using the relevance files, including for candidate selection or tuning. Commit the ranking code, input hashes and a digest of the private ranks before running the scorer. Retain a local copy of the unchanged ranks. Report failed hypotheses. Record any deviations explicitly.

**Search space.** Both editions use the same [PMC collection](https://trec.nist.gov/pubs/trec24/papers/Overview-CL.pdf). Use the [valid document ID file](https://trec.nist.gov/data/clinical/docnos-2014.txt) as the eligibility list. It has 733,328 distinct numeric IDs. The overview reports 733,138 articles. Use the file as distributed and account for unmatched IDs. Join to the local PubMed snapshot by PMCID. Drop ambiguous mappings, records empty in both fields and records tagged as retracted publications, retraction notices, expressions of concern or published errata. Include title-only records. Report all losses. These are modern metadata and reference lists, subject to later revisions. The original track judged full papers.

**Candidates.** Build one in-memory SQLite FTS5 index with Porter stemming over Unicode tokens. Query the union of distinct ASCII alphanumeric summary terms of at least three characters, omitting numbers and a fixed list of common words. Use BM25 with title weight 2 and abstract weight 1. Take 100 candidates per case. Break ties by ascending numeric PMCID. Require five results per case. Larger retrieval scores below mean better matches, using the negative of SQLite's BM25 output.

## Equal reading budgets

1. **Summary.** Keep the lexical ranking.
2. **Question.** Multiply the lexical score by `1 + 0.05 × min(3, n)` where `n` is the number of distinct term families for the requested question found in the title or abstract. A family matches an ASCII token prefix, counted once. No labels are used to choose words.
3. **Wrong question.** Use the same rule with the question rotated from diagnosis to test, test to treatment, and treatment to diagnosis. This checks whether a generic boost works as well.
4. **Citations.** Use the same multiplier with `n` equal to the number of other distinct candidates among these 100 that list the candidate as a reference in PubMed. No outside citations, model judgments or reading suggestions enter the count.

| Question | Eight families |
| --- | --- |
| Diagnosis | diagnos, differential, present, manifest, mimic, syndrome, etiolog, recogn |
| Test | imag, screen, detect, sensitiv, specific, biops, assay, marker |
| Treatment | treat, therap, management, intervent, random, efficac, outcome, surg |

**Cost of extra context.** For the 20 eligible 2015 questions, append the benchmark's working diagnosis to the summary before forming the lexical query. Charge one slot to look it up, leaving four reads. Compare with five summary reads. Repeat with equal reading counts at five and show what happens as lookup cost rises to four slots. Each slot is an illustrative unit of reviewer attention. The field is already available in Task B. There is no clinical test here.

## Outcomes and decision rule

- Primary outcome is the number of cases with at least one article graded definitely relevant (2) in the first five. Compare question against summary on the same 60 cases. Report each year and each question type. Report wins, losses and ties. Also show first-read success, known slots, the number of cases with any known grade 2 in the top 100, and the two controls.
- Missing or negative judgments are unknown. A known hit requires explicit grade 2. For each pair compute the minimum and maximum possible change in successes under every assignment of missing grades to hits or misses. A shared article in the same case has the same outcome in both lists. Sum the case bounds. They quantify sensitivity to missing labels. They do not quantify sampling uncertainty or generalization.
- As a sensitivity check, compare the first five judged results within the common 100 candidates for cases with at least five judgments there. Keep this conditional comparison separate from actual retrieval. Show a second threshold accepting either positive grade at the original five-read budget.
- Promote the question rule for further testing only if it beats both summary and wrong question on known five-read successes overall and does no worse than summary in either year. Claim robustness to missing judgments only if the lower bound against summary is positive. Treat the remaining comparisons as descriptive. No tuning on these cases.
- Keep source files, rankings, individual grades and case text private. Publish the protocol, implementation, digests and aggregates. Use separate future cases for any revised policy.
