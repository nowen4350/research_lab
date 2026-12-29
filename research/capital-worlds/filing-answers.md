# What did the applicants actually report?

[Main comparison](filing-signals.md) · [Reported sources](filing-answers.json) · [Replication](filing-repetition.json) · [Last test](filing-pooling.md) · [Why eligibility matters](filing-sources.md)

A company could say it had no comparable sources. That statement was associated with winning an exclusion request. Our model of private difficulty failed to predict which applicants would say it. These are different propositions. We tested them on different previously unread applications after the disposition forecasts had already been scored.

## The question on the form

Questions 8 and 9 of [USTR's official form, p. 2](https://ustr.gov/sites/default/files/enforcement/301Investigations/Section%20301_Product%20Exclusion%20Request%20Form.pdf#page=2) ask about comparable products available domestically and in third countries. The [claim protocol](filing-claims-protocol.md) defines a positive claim as **no** in both places. Exclude the first spreadsheet row on each list used to inspect field metadata. Take a deterministic hash sample of 737 first applications from List 1 and the other 736 first applications from List 2. The [field reader](filing_forms.py) checks the native Yes/No options against the blank form. It uses one primary PDF per document and requires both choices and the exact ten digits. It excludes scans without fields, code disagreements, multiple suffixed fields, encryption and incomplete answers. We never infer a response from the decision.

| Initial sample | List 1 | List 2 |
|:--|--:|--:|
| Selected after pilot | 737 | 736 |
| Primary PDFs obtained | 466 | 445 |
| HTTP 403 / too large | 271 / 0 | 290 / 1 |
| No requisite fields / incomplete / encrypted | 151 / 3 / 0 | 146 / 2 / 1 |
| Choices present, code fails | 15 | 16 |
| Both choices and matching code | 297 | 280 |
| Claims no alternative | 188 | 185 |
| Granted among selected / among linked | 198 / 64 | 219 / 74 |

The [List 1](filing-forms1.json) and [List 2](filing-forms2.json) bundle hashes cover both successful attachments and private receipts for failures. A 403 means no usable PDF from that request. It does not establish anything about the existence or content of other attachments. The public files cannot show whether an official verified a claim. Specifications within a ten-digit code can differ.

## Predicting the claim

The [forecast lock](filing-claims-lock.json) covers every selected held application, prior to retrieval. The indexes and earlier sector results were known. The [additional sign check](filing-claims-challenge.md) was chosen after seeing List 1 statements, before the List 2 forms. Fit only the readable List 1 observations. On List 2 the 280 linked first applications cover 120 codes and 206 names.

| Forecast of no alternative | List 2 mean log loss | AUC |
|:--|--:|--:|
| Training rate | 0.64223 | 0.500 |
| China value | 0.63926 | 0.591 |
| High posterior after updating, positive slope allowed | 0.64223 | 0.500 |
| Same, sign free | 0.64274 | 0.502 |
| Full linear control with timing and histories | 0.65403 | 0.534 |
| Add updated posterior, positive slope allowed | 0.65403 | 0.534 |
| Add updated posterior, sign free | 0.65358 | 0.536 |

The nonnegative slopes hit zero for the prior, arrival posterior and history-updated posterior. Raw rank AUC on the held data was 0.468, 0.448 and 0.498 respectively. The updated posterior ranked 198 opposite-answer pairs in 31 codes at 0.535 and 626 pairs within headings at 0.511. Its AUC for no third-country alternative alone was 0.503 and for no domestic alternative 0.545. Neither secondary response benefited from adding the constrained signal.

For any assignment to the 456 missing statements, keep both trained forecasts fixed. Each missing observation can add the smaller or the larger of its two possible loss differences. The sign-free addition gains between −0.00334 and +0.00455 nat per document on the 736. It cannot reach the 0.01 threshold even at its best. This bound leaves training nonresponse unresolved. For the raw posterior the sharp AUC range is 0.178–0.825. For each possible number of missing positives assign them to the smallest or largest available ranks. See the [bound calculations](filing_claim_score.py).

## Why a statement cannot simply stand for proof

These are post-score implications of the [common-state model](filing-model.md). Two simple interpretations of the form encounter different problems.

* If a statement perfectly reveals the product state, everyone sharing a code gives the same response. Of 51 List 2 codes with multiple readable first applications, 31 have both responses. At least 46 of 280 answers would have to change for agreement within every code. This lower bound sums minority counts. It permits differences of specification as well as reporting or linkage problems.
* If the statement is literal verified evidence, it can arise only in a high state and then independently with probability 0.7. Condition on the complete number of first names k per code, before using any decisions. The posterior weights are proportional to w exp(−λ) λᵏ. Let q be their sum on high states. If readability were independent of state and verification given k, only 76.3 positive claims would be expected on the 280 readable forms. There were 185. Applying the agency's full proof premium to these answers gives approval loss 0.7608, compared with 0.6199 for the history model alone on the same cases. Treating the answer as the state gives 0.6227.

**Allow arbitrary selection of readable forms.** There are at least 185 such statements on the 737 first filings, including the pilot in the universe. The fitted game expects 201 proofs in that universe given the counts. The total alone is unexceptional. But those observed statements span **at least 87 different codes**. The model expects only 49 codes with proof and 56.8 high codes out of 187 active ones. Missing answers cannot reduce 87. This test allows all high applicants to claim difficulty and requires only that low codes cannot produce that claim.

Under independent codes with fixed parameters, convolve Bernoulli laws with probabilities q, or q(1−0.3ᵏ) for any proof. The 95th percentile for high codes is 64. The chance of at least 87 is about 6.3 × 10⁻¹¹. The fitted complete-overlap, no-proof-premium and adverse-premium alternatives expect 67.5, 69.0 and 69.2 high codes. None has a 95th percentile above 79. The product grouping and utility scales come from assumptions. These are model checks after seeing data, with no allowance for estimation error or search across tests.

The [measurement check](filing_measurement.py) also relaxes independence. Let I indicate an observed positive statement at a code. Under the high-only interpretation, E[I/q | own k] ≤ 1 at an active code and zero otherwise. So the expected sum of I/q is at most the model's expected active count. Markov's inequality bounds the upper tail at the realized sum by 0.00142. Removing the largest term from the observed sum raises that bound to 0.0159 and removing five raises it to 0.0715. This argument retains each code's own marginal model. The sensitivity to very small fitted q and the concentration of product activity caution against reading the tail numbers as evidence of misrepresentation.

## Predicting statements from decisions

A different relationship suggested itself when the held answers opened. Among the 185 List 2 filings reporting no alternative, 61 were granted (33.0%). Among the other 95, 13 were granted (13.7%). The original List 1 sample showed 42/188 against 22/109. The [reverse comparison](filing-claims-challenge.md) adds the claim to a model of approvals trained on the readable development records. Held approval loss fell from 0.6531 to 0.6453. The heading bootstrap range for the gain is −0.0040 to 0.0178. All statuses had already been seen.

Within each ten-digit code, condition on the number of grants and positive answers. Under uniform assignment the number of positive claims on grants is hypergeometric. Sum the independent group laws by convolution and tilt by a common odds ratio to invert the tails. The [calculation](filing_selection.py) keeps only groups with variation on both margins. List 2 has 20 informative codes and 120 filings at those codes. The observed count was 41 against 31.69 expected, conditional odds ratio 7.00 with equal-tail 95% interval 2.23–29.51. The originally sampled List 1 comparison had ten informative codes, 28 postings and odds ratio 1.36 (0.31–6.73). Repeated organizations and different products sharing a code can invalidate the independence and exchangeability assumptions.

For the raw List 2 approval difference, complete every missing answer holding all known decisions fixed. The 45,552 possible aggregate tables give bounds −0.535 to +0.592. If the largest fraction readable in the four answer-by-decision cells is at most twice the smallest, the bounds narrow to +0.075 to +0.391. A ratio of 2.672 is first sufficient to erase the sign. There is no design guarantee of the twofold restriction.

## A fresh repetition

The [replication protocol](filing-replication-protocol.md) and [weight lock](filing-replication-lock.json) reverse the prediction direction. We knew dispositions and chose groups with both decisions. We had yet to retrieve any of these forms. For an exact assignment of m positive claims to n readable forms with g grants and j positive grants, assign probability proportional to 3ʲ, normalized over all assignments with those margins. Divide the log gain over uniform by readable n in informative codes. The weight approximately transported the earlier List 2 contrast.

| Frame | Attempted | Linked | Informative codes / observations | Loss at odds 1 / 3 | Gain |
|:--|--:|--:|--:|--:|--:|
| Additional List 1 firsts | 1,227 | 453 | 52 / 225 | 0.37444 / 0.33422 | +0.04023 |
| First remaining List 2 repeats | 143 | 52 | 6 / 23 | 0.44063 / 0.45608 | −0.01545 |

On the fresh List 1 firsts the odds estimate was 3.71 (1.89–7.81). Gains remained positive when deleting any one of 27 informative headings (0.0342–0.0446), any one of 295 readable names (0.0364–0.0481), or excluding repeated PDF bytes (0.0427). The prespecified conditional comparison passes. The List 2 repeat check is small and fails. Its estimate was 1.43 (0.26–8.66).

Selection remains serious. The [scorer](filing_repeat_score.py) enumerates possible full margins within every code. Completing all List 1 firsts can move the gain per frame member anywhere between extrema of −0.147 and +0.118. The observed total advantage is only 9.05 nats. Ten strategically located extra readable responses among the 774 missing could erase it, with the rest still excluded. The minimum comes from dynamic programming over how many grant and denial records to add per code. At a fixed number of each, the most adverse answers place positives on denials and negatives on grants. Adding a uniformly random remaining positive to an assignment increases its likelihood weight by a factor between one and three, which proves the direction of this bound.

The [two archives](filing-replica-archives.json) also contain applications for a matched-name check. They cover 1,667 and 268 unique attempts combining both designs. Among 92 and 18 eligible same-name, same-code groups with conflicting decisions, 30 and ten supplied readable forms on both sides. **39 of 40 gave identical answers.** The sole discordant pair had the claim on the grant. One pair per name leaves 36 agreements out of 37. These diagnostics overlap the code test. A repeated application can concern another article, and only one informative pair cannot separate firm identity from the reported reason. The [last test](filing-pooling.md) directly compares clustering by name and by product.
