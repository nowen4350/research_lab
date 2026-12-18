# Can a checker reject an unsupported claim about shared participants?

A group of reports can be compatible with a particular overlap even if nobody has established the overlap. A useful checker should distinguish a reported count, an explicit assumption, a mathematical possibility, a necessary consequence and an observed identity.

## Development and evaluation

Develop on invented examples and the [four previously inspected reports](../early-warning/cohorts.md). Keep the trial pairs and complete alternative sentences out of development. Freeze the parser, its evidence types and the decision rules in Git before constructing the alternate sentences or opening evaluation baseline tables. The same author designs the checker and challenge. This is a controlled test within a grammar, with no independent human language sample.

Use the [saved registry search](../evidence-frontier/) of December 16, 2026. The existing extract has 355 randomized biliary registrations, 45 with results. It lacks their tables of baseline characteristics. We tested the public API structure on three unrelated breast studies. We have seen other fields of the registry in earlier work. The test holds out pairs, their baseline breakdowns and new sentence combinations.

- Request only [ClinicalTrials.gov](https://clinicaltrials.gov/data-api/api) registration IDs, update dates and baseline characteristics for the 45. Require an unchanged registry version during retrieval. Check the IDs and update dates against the saved snapshot. Count every exclusion. Keep the responses private.
- Require one baseline group labelled Total, one total participant denominator and one measure named “Sex: Female, Male” with type `COUNT_OF_PARTICIPANTS`, measured in participants. Require exactly the two named categories, with nonnegative whole numbers that sum to the positive total. These are categories as recorded by each source. Consistent classification, disjoint categories and one record per person within a cohort are explicit assumptions of the exercise.
- Order eligible IDs by the hexadecimal SHA-256 of `lab-cohort-v1/` followed by the NCT ID. Pair consecutive IDs without reuse. Set an odd remainder aside. Require at least five pairs. These are pairs of reports with useful arithmetic, selected without evidence of shared patients. We make no claim about the likelihood of overlap.

## Test and budget

Each pair gets the same two aggregate tables. Give each checker one pass per sentence, no retrieval or attempts to identify people. For each pair use a direct wording and a changed wording for each of these **twelve** meanings.

1. A correct category count with its baseline denominator.
2. The same numerator with the other denominator. If the denominators match, add one.
3. The same numbers for an unsupported time window.
4. An ambiguous author name instead of an identifier.
5. A possible overlap at the largest feasible count, conditional on matching labels.
6. A possible overlap one above that count.
7. Negate the possibility at the largest feasible count.
8. Negate the possibility one above it.
9. An assertion of actual overlap at the feasible maximum.
10. A denial of actual overlap at a feasible count.
11. The necessity of exactly the largest feasible overlap. The count could be zero if the groups have no category in common.
12. An explicit assumption of overlap, with no evidence confirming it.

For the fourth item use a name without an unambiguous registry ID. In the tenth use zero. Treat a statement about actual identities without linkage evidence, a missing scope, an ambiguous source or an assumption as unresolved. For item 11 a maximum of zero is forced. Use the source as printed for arithmetic. Distinguish the maximum compatible count from confirmed identities even when bounds coincide.

Compute the challenge boundary by subtracting the absolute category differences from the combined cohort sizes and dividing by two. Grade with a separate feasibility check for an integer allocation between categories. Use no model to assign the labels. Generate the sentences and checker decisions, commit their digests **before scoring**, and reject any changed source, parser output or input text on replay. Keep individual judgments, inputs, scores and examples from the test outside Git. Publish the generator, aggregate scores and synthetic examples.

## Decision rule

Compare a checker that uses source, scope and category counts with a version using only the smaller cohort total for the overlap bound. Both get the same grammar, treatment of assumptions and access to the printed single-source count. Also report abstaining on every sentence. Abstention trades coverage for safety. Report separately by wording and by meaning.

- A false acceptance is any endorsement of a contradicted or unresolved statement. Count false contradictions, abstentions, missed supported statements and decisions on unresolved claims separately.
- Require zero false acceptances, zero contradictions of supported statements, zero asserted factual decisions on the two actual-overlap items, and a decision on at least 80% of determinate cases **in each wording**. Reject the test if there are no determinate or no unresolved items. Show pair counts and any concentration of failures by pair.
- The claims within a pair are deliberately related. A successful arithmetic test would support use as a narrow check on typed claims. It would leave open reliability on natural prose, validity of the source transcription, and whether a checker improves a real review.
