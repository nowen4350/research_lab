# Which missing applications are worth recovering?

[US filing study](filing-signals.md) · [Fixed grant totals](filing-margins.md) · [Results](grant-depth.json) · [Proofs](#proof-and-replay) · [Lineage](../../frontier/lineage/grant-depth.json)

**Two well-chosen counts can remove 65% and 66% of the uncertainty in an adjusted score. Two conventional totals need not narrow the range at all.** Even if the record holder sees both requests before deciding which one to withhold, the chosen pair still removes 29.93% and 28.57% in the worst case. This is an exploratory design for a data request, conditional on what can be recovered.

The question is whether statements of no comparable supplier outside China line up with more approvals than expected once applicant and product grant totals are fixed. We measure uncertainty as the difference between the highest and lowest possible scores as we fill in missing answers. This width has units of excess grants. It is neither a probability nor a confidence interval. A narrower interval can still straddle zero.

## The two requests

Use the two US Section 301 lists separately. Take the first posting per applicant and ten-digit product in the [eligible menu](filing-sources.md#unit-and-calendar), excluding the two pilots. Retain denials. The graph uses normalized applicant names. Splitting a real company or combining distinct names can change which decisions are free to move. Assign each missing statement a weight using **only the grant record and which answers are missing**. The calculation below measures how much changing that answer could move the score.

1. Among the grants, ask how many of the highest-weight missing answers say no alternative was available.
2. Ask the same about denials. Use the sample sizes in this table, choosing ties before any answers are seen.

| Per list | List 1 | List 2 |
|---|---:|---:|
| First applications after exclusions | 2,868 | 736 |
| Decisions that can change while preserving totals | 121 | 22 |
| Of these, statements already linked | 37 | 5 |
| Of these, statements missing on grants / denials | 44 / 40 | 8 / 9 |
| Request sizes on grants / denials | **36 / 31** | **8 / 9** |
| Initial range of adjusted scores | −15.62 to +18.43 | −3.51 to +3.67 |

A record holder would need to recover the relevant fields, including answers missing from the public files. If an answer never existed this may require a new survey, changing what is measured. There were 56 and 10 influential requests without delivered attachments. Even perfect reading of all the PDFs in hand leaves at least **67.86% and 70.36%** of the width, rounded to two decimals. The next practical check is whether a records officer can supply complete counts on these preselected groups, with a statement of coverage. A partial count omitting unknown failures does not qualify.

## What a refusal costs

| Information returned | Worst width remaining, List 1 | List 2 |
|---|---:|---:|
| Counts among all grants and all denials | 100% | 100% |
| Two individual answers, best choice | 94.78% | 79.64% |
| One of our two counts, holder chooses which | 70.07% | 71.43% |
| Both counts among all influential missing answers, split by disposition | 42.58% | 33.93% |
| Both targeted counts | **35.40%** | **33.93%** |
| Four optimized counts | 20.32% | 11.07% |
| Eight optimized counts | 9.51% | 2.86% |

The analyst specifies disjoint sets of applications. The holder knows the full table, can withhold at most one response in the refusal scenario and must report other counts truthfully. We take no information from the choice to withhold. Every adverse transcript used here can arise from a single fixed table. There is no assumption of random missingness. The comparison prices each count as one reply. Counting 36 answers may cost much more than finding one. If a holder can release an exact weighted sum or the sign itself, one reply suffices. The comparisons here concern ordinary unweighted counts.

The [conditional score](#which-sign-can-be-known) is sensitive to the reporting rule. Many grants or denials have exactly zero weight. For example, on List 2, at least 90 grants with no delivered attachment have zero weight. Only eight grants have an influential missing answer. A total can be held constant while moving all eight positive statements between these groups. There is enough slack on both dispositions of both lists to hide the two extremes. Broad totals can help for some reported numbers. In the worst case they leave the entire initial interval possible.

## Which sign can be known

Follow the [conditional model](filing-margins.md#which-variation-is-left). Let D count all ways to assign grant decisions while preserving each applicant's and product's grant totals. Let mᵢ count how many of those assignments grant application i, gᵢ denote its observed grant and xᵢ indicate a statement of no alternative. The score at zero is

    U = Σᵢ (Dgᵢ − mᵢ)xᵢ / D.

Under the specified additive logistic model, the null makes the D assignments equiprobable. The score compares the observed overlap with its conditional mean. Outside that model this is still a descriptive comparison. It cannot show that a claim caused approval, that the supplier statement was accurate, or that an exclusion could actually be used. The [earlier four-answer example](filing-margins.md#can-the-same-summaries-lead-to-different-answers) allowed additional constraints on two hypothetical completions. Here each missing statement is an unrestricted binary value.

The [independent counter](filing_assignment_check.py) obtains D = 34,063,140 and 39. It computes mᵢ by branching on grant margins. The original [polynomial calculation](filing_support.py) checked the same frequencies. Set cᵢ = Dgᵢ − mᵢ. The exact initial width is Σ |cᵢ| / D over unknown answers. Each recovered bit shrinks the width by exactly |cᵢ| / D whatever it says. Reading the largest first would require 26 and six individual answers to halve the width.

**Guaranteeing the sign is harder.** Imagine an analyst who adapts every next query to the answers so far. Each query returns one missing bit. On each list there is a path that requires every influential bit to decide U > 0. Reading those 84 and 17 bits is sufficient. The result covers every deterministic order and each fixed random seed when correctness is required on every input and seed. It says nothing about the average number of reads.

To see why, begin at the minimum and express each bit as a choice to add zero or |cᵢ|. On List 1, a subset of 43 other answers leaves the integer numerator at −1,505,410. Even the least weight, 1,665,872, takes it to +160,462. On List 2, seven other answers leave −4 and the least weight takes it to +5. Thus the smallest answer can tip either decision. After any other query one reply preserves this possibility. If that smallest bit is queried first, exchange its role with the next smallest. One branch again has a pivotal smallest bit. Induction proves the full depth, even though many actual paths can stop sooner.

## Why these counts are optimal

For any group of unknowns with a reported count r, the largest possible numerator uses the r largest signed coefficients. The smallest uses the r smallest. The difference peaks at half the group size rounded down. This maximum equals the sum of absolute deviations of its coefficients from their median. Unrequested rows instead pay their distances from zero. Since the groups are disjoint, every worst count can occur together. Even a plan adapting later disjoint groups to earlier replies can be answered halfway each time. Its realized partition costs at least the best fixed partition.

This gives a one-dimensional [k-medians problem, §4.2](https://arxiv.org/pdf/1701.07204#page=10) with a free center fixed at zero. Insert a marked zero and sort. For any chosen centers assigning each point to its nearest center gives contiguous groups, with ties broken consistently. Replacing a group's center by its median only helps, except that the marked group's center stays zero. The [solver](grant_depth.py) therefore minimizes over prefix cuts with k + 1 segments, including the marked segment. A marked zero on its own leaves no unrequested rows.

For one count with a positive median, including negative coefficients cannot help. For a given center a, the saving from a positive coefficient c is |c| − |c − a|, nondecreasing in c. Search prefixes in descending order of magnitude on that side. For an independent upper bound, sum just the positive savings at a given center. This function is piecewise linear with knots at zero, each magnitude and twice each magnitude. The solver checks all these knots. The negative case is symmetric. The two best opposite-sign prefixes on these data achieve the unrestricted two-count optimum above.

They also solve the one-refusal game. If two medians have opposite signs, the holder can leave only the weaker of the best single-sign savings. If both medians have the same sign, disjointness bounds their combined savings by the total weight on that side. The weaker saves at most half that total. A zero median saves nothing. On both lists twice the smaller of our savings exceeds the larger side's total weight. This certifies optimality under one strategic refusal. The argument does not cover overlapping requests, falsified counts, coordinated prior constraints on answers or suppression below a minimum group size.

## Proof and replay

Run `just verify-grant-depth` for the public aggregates and small exhaustive tests. Run `just verify-grant-depth-data .local` to reproduce both tables using the two action notices, two status workbooks and five application archives under `.local/filing-signals/v1/inputs/` plus the April 2018 Census ZIP in `.local/reallocation/v1/`. The [reader](grant_inputs.py) checks the source pins, both sets of grant margins, attachment receipts and the pivotal subset, excluding the smallest row from that subset. No application identities or answer vectors are published.

Use `just replay grant-depth-v1 grant-depth`, `just replay grant-depth-v1 grant-depth-data` and `just replay grant-depth-v1 knowledge` for the [frozen checks](../../releases/grant-depth-v1.json). Only the second needs the ten saved inputs. They match the corresponding files in the [filing release](../../releases/filing-signals-v1.json).

Run `just verify-proofs` for the [query lemmas](../../proofs/ResearchLab/Information/QueryDepth.lean), [application](../../proofs/Studies/GrantDepth.lean) and [aggregate check](../../proofs/CheckGrantDepth.lean). `ResearchLab.QueryDepth.worst_case` and `all` sandwich individual query depth. `Studies.GrantDepth.reorient` rewrites the signed bit, and `exact_depth` applies both depth bounds conditional on the measured integer witness. `ResearchLab.QueryDepth.count_bound` bounds the difference between any two tables with an equal count. `ResearchLab.QueryDepth.refusal` proves the limit under strategic withholding given the two single-count bounds and the sign totals. Python checks these premises, the measurements, and that the chosen disjoint groups reach the bound. The [tests](test_grant_depth.py) enumerate binary tables, noncontiguous partitions, refusal choices and small decision trees.

This is an exploratory follow-up after seeing both lists. Local title searches on PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, no date filters, found four results for “stochastic Boolean function evaluation” and nine for “k medians clustering”. [Deshpande, Hellerstein and Kletenik, §2](https://arxiv.org/pdf/1303.0726#page=3) study expected costs given a distribution. We use worst-case depth here. The one-dimensional algorithm above adapts the median objective of Grønlund and coauthors. “Threshold functions evasive”, “threshold evasive”, “linear threshold decision tree” and “one dimensional k median” returned no title matches. This narrow search cannot establish novelty.
