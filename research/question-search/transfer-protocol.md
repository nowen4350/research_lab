# Does the question rule transfer to ICU summaries?

The [first comparison](README.md) qualified the question rule for another test. We saw those results before designing this one. The new test uses the 30 [NIST 2016 Clinical Decision Support topics](https://trec.nist.gov/data/clinical2016.html). Only the input structure, type counts and file hash were checked when this plan was written. No 2016 judgments enter prediction or method choice.

## Hold the article collection fixed

Use the same 674,392 searchable records from the same PubMed snapshot and the same four [ranking rules](protocol.md#equal-reading-budgets). The source manifest and counts must agree with the [earlier run](commitment.json) for the shared inputs. Use one short summary per topic. Include the 10 diagnosis, 10 test and 10 treatment questions. Confirm that no summary repeats exactly after normalizing case and whitespace, within or across editions. Do not query with notes, longer descriptions or outcome information. Keep only the short summaries, number and type in private storage. The public question is about literature retrieval.

The [organizers](https://trec.nist.gov/pubs/trec25/papers/Overview-CL.pdf) describe the move from constructed cases to topics derived from de-identified ICU admission notes. They also expanded the article collection to about 1.25 million. We deliberately retain the older collection to isolate what our existing search can do on new questions and avoid fetching four large archives. We cannot reproduce the official track on these inputs. We cannot assume the older IDs all remain eligible, that assessment coverage is constant or that a difference between editions comes from case mix alone.

## Score once on new cases

Commit this plan. Then commit a digest of the 120 private rankings and the ranking code before fetching the 2016 assessments for scoring. Check the input hashes, earlier snapshot, exclusions, software and rank digest before using the grades. No changes to terms, weights, filters, budget or methods. Do not pool these results with the first 60 cases.

The primary comparison is the number of cases with a known grade 2 match in the first five for the question rule versus summary alone, paired over all 30. Only count it as repeating the observed advantage if the rule beats **both summary and wrong question**. Treat a tie on either comparison as a failure to repeat. Call the advantage robust to incomplete grading only if the worst possible net against summary is positive. These criteria guide the next research step. They provide no test of statistical significance.

Use the [previous outcome definitions](protocol.md#outcomes-and-decision-rule) including shared unknowns and both controls. Report first-read successes, five-read wins and losses, assessed slots, either positive grade, and the first five judged candidates where available. Show question categories and the number of known definite matches lost at the old ID list, local index, top 100 and top five. Include cases with no known match in the index in the primary denominator and describe that subset separately. Report the closest point of failure if the advantage does not repeat. Reserve any revised policy for other data.
