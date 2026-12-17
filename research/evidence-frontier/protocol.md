# Protocol for the Precision Medicine replay

We want to measure the value of looking at one more abstract in a limited reading session. This is a simulation of literature review. There are no clinical actions, treatment effects, or individual outcomes in the score.

## Freeze before fitting

- Use the [2017](https://trec.nist.gov/data/precmed2017.html) and [2018](https://trec.nist.gov/data/precmed2018.html) NIST Precision Medicine scientific abstract judgments for training. Reserve all [2019](https://trec.nist.gov/data/precmed2019.html) topics for evaluation. Remove every 2019 judged numeric PMID from training, even when attached to a different question.
- Use the current PubMed record for numeric PMIDs available in the warehouse from publication years 1980–2026. Revisions and indexing may postdate original assessment. Exclude meeting identifiers outside PubMed and unavailable records. Report the denominator loss. Work inside each topic's judged set. This measures reranking under selection and cannot estimate open PubMed recall.
- Compare disease-only BM25 with disease and gene BM25. For the latter keep the first 100 candidates for a relevance model fitted on the earlier topics. Estimate three grade probabilities by backing off sparsely observed combinations of disease and gene mentions, rank and same-sentence co-occurrence to the parent distribution with 20 pseudo-observations. Model features omit demographics. Silence about a patient's eligibility must remain uncertainty.
- Compare a model using these probabilities alone with one that gives a previously seen neighbor's grade one vote against four prior votes. A link is an explicit trial ID, a direct citation, or at least two shared references. This last update is a heuristic. Repeated reports can share outcomes as well as biases.
- Allow at most five reads. Grade 2 earns 1, grade 1 earns 0.25 and grade 0 earns 0. Only the best grade found matters. Each read costs 0.05 regardless of its result. These are invented review preferences. Both lexical policies stop at the first grade 2. Both modeled policies may stop earlier if no immediate expected improvement exceeds the price. This is one-step lookahead.
- Report the number finding a grade 2, mean number read, and mean best utility less cost. Show sensitivity to prices of 0.01 and 0.10. Resample disease groups for paired descriptive uncertainty. Keep topics with no grade 2 in the main comparison.
- Use the [track definition](https://pmc.ncbi.nlm.nih.gov/articles/PMC8629155/) of relevance. Even the top grade may describe an animal study and can allow missing demographics. No score estimates patient benefit.

The separate known-paper question panel and registry matching study have different targets. Do not combine the three sets of numbers.
