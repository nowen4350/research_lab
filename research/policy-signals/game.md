# Can a clear order be a poor forecast?

Yes. A governor may know exactly what proposal the central government wants to see and still lack the equipment to execute it. Two small models separate a leader giving a clear instruction from a sponsor trying to persuade a decision maker. Neither assigns a credibility score to a real speaker.

## A completely clear instruction

Suppose the public instruction is one of **two** messages. A subordinate takes one of two administrative actions, such as authorizing or declining a study. A separate fact is whether construction is physically feasible. All four combinations of the leader’s desired action and that fact are possible. The subordinate uses only the message and always takes the desired action. Completion of construction is outside this model.

Consider the two possible messages. The subordinate must use one for authorization and the other for rejection. For a fixed desired action, changing feasibility cannot change the message. Watching both the instruction and the agency’s action therefore cannot tell an outsider feasibility correctly in every case. This argument grants the bureaucracy perfect coordination.

- [`ResearchLab.CheapTalk.exact_instruction`](../../proofs/ResearchLab/Economics/CheapTalk.lean#L61) proves equality of the two messages for fixed intent as the fact changes.
- [`Studies.PolicySignals.feasibility_not_identified`](../../proofs/Studies/PolicySignals.lean#L42) rules out a universally correct decoder given the message and the action, for either fixed intent.

The hypothesis is narrow. Four distinct messages can encode both bits. A technical annex or a second observation can supply extra information. If the choice of priority is correlated with feasibility, the priority itself may improve a probabilistic forecast. This proof rules out perfect recovery over all four cases. It entails no estimated frequency of failures. Public speeches are richer than a yes-or-no instruction.

## A sponsor asking for approval

In the separate cheap-talk game, the sender privately knows whether a project is needed. A reviewer decides whether to approve it after a binary recommendation. Words carry no direct payoff and cannot commit the reviewer. The distinction between preferences and information in [Crawford and Sobel, Strategic Information Transmission (1982)](https://www.haverford.edu/sites/default/files/CrawfordSobel1982.pdf#page=2) motivates this question. The binary specification, parameters and proofs here are our own.

| State | Sponsor’s incremental payoff from approval | Reviewer’s preferred action |
| --- | ---: | --- |
| Needed | `b` | Approve |
| Unneeded | `b − c` | Decline |

Take `b > 0` and `c ≥ 0` in illustrative integer payoff units. Declining gives the sponsor zero. The cost falls on the sponsor if an unnecessary project goes ahead. The cost attaches to the project, so there is no penalty for merely saying yes. The reviewer gets one point for the right action and zero otherwise. Positive natural-number state weights give prior odds, with no normalization needed. No payments, sanctions, repeated play, observation of engineering data or hidden reviewer signal enter this game.

[`Equilibrium`](../../proofs/ResearchLab/Economics/CheapTalk.lean#L17) checks pure strategies. Each type of sponsor compares both reports. For each message the reviewer maximizes the weight of correct actions among types sending it. An unused message has zero mass for either action. This is a Bayesian best-response test with positive weights. There is no refinement selecting beliefs after unused messages. The formal pointwise inequalities also make sense with zero weights but still check both sender types.

## What the proofs say

| Claim | Formal result |
| --- | --- |
| The truthful recommendation followed literally is an equilibrium exactly when the sender weakly wants correct choices. Substituting the project payoffs gives **`b ≤ c`**. Equality permits indifference. | [`ResearchLab.CheapTalk.literal_iff`](../../proofs/ResearchLab/Economics/CheapTalk.lean#L24) and [`Studies.PolicySignals.aligned_threshold`](../../proofs/Studies/PolicySignals.lean#L13) |
| If `b > c`, both types want approval. Any report that induces approval is available to both. The induced action is the same across states in every pure equilibrium. | [`ResearchLab.CheapTalk.constant_action`](../../proofs/ResearchLab/Economics/CheapTalk.lean#L48) and [`Studies.PolicySignals.always_wants_build`](../../proofs/Studies/PolicySignals.lean#L19) |
| A constant report and a decision that ignores it and picks a most likely state always work. Even if `b < c`, when need is at least as likely as no need, truth and unconditional endorsement can both be equilibria. | [`ResearchLab.CheapTalk.pooling`](../../proofs/ResearchLab/Economics/CheapTalk.lean#L38) and [`Studies.PolicySignals.two_outcomes`](../../proofs/Studies/PolicySignals.lean#L30) |

For example, set the approval benefit to two and the cost to three, with equal state weights. A reviewer following truthful reports is making the correct choice. If everyone always recommends approval and the reviewer always approves, changing the message alone achieves nothing and the reviewer is indifferent on the observed message. The same incentives support both outcomes. A prevailing convention or enforcement mechanism needs evidence of its own. None of the illustrative numbers comes from a country.

## A test for the lab

**Question.** The [open test](../../frontier/questions.md#worlds-signals) asks whether dated, verifiable instructions improve our predictions of the next administrative step beyond the existing project record and public speeches. The current sample was chosen after reading the sources. It supplies examples for design only. No prospective scores have been calculated.

1. Spend the first hour checking whether a register exposes both recommended and unsuccessful proposals, city, decision dates, any exception and the relevant pre-decision denominator. For [Fujian](README.md#from-an-instruction-to-a-factory) look for planning of new centers. Neither extensions nor completed centers define the initial decision. Verify duration in operation and citywide occupancy, including how racks are counted. If only successful projects are public, report the selection problem. A missing decision is unknown.
2. Define one eligible proposal at a known observation date, one observable outcome and a horizon. An example outcome is a published planning authorization within 180 days, with coverage through that date. Require a stable reporting frame to code a confirmed negative. Also record deferrals, denials, exceptions and losses to follow-up. Restrict the window to the applicable rule. Distinguish a presumption from a ban.
3. Compare otherwise identical forecasts using (a) preexisting project and site information, (b) that information plus dated speeches and (c) both plus the operative rule and its interaction with eligibility. Hold out later windows and entire issuing authorities where possible. Keep quotations, reposts, translations and reports citing the same plan together. A common national speech during a single window has no cross-city variation. If dates, issuers or exposure cannot distinguish the comparisons, say which contrast is unidentified.
4. Before looking at outcomes, commit the cohort, prediction rules, missing-data treatment, dates, exclusions and digests of the predictions. For resolved cases report the mean squared probability error for the binary outcome, paired changes on the same cases, calibration, counts and uncertainty grouped by city and shared source. Bound the effect of unresolved decisions by assigning both possible outcomes. Repeat with alternative translations and timing conventions. A smaller error for administrative compliance would still leave untested the change in metered service or factory output.

No forecast here assumes credibility by regime. For an enforced order, investigate who can impose a sanction, what the subordinate can observe and what happens after noncompliance. Evidence that a message changes payoffs or restricts choices breaks the cheap-talk application.

## Replay

Run `just verify-proofs` with the [pinned Lean toolchain](../../proofs/) and `just verify-policy-signals` from the repository root. The [independent enumeration](test_policy_records.py) compares weighted payoffs after every whole-strategy deviation. It checks 4 benefits × 6 costs × 3 low weights × 3 high weights × 16 pure profiles = 3,456 profiles, including the tie. A second check enumerates all 16 binary message rules on four inputs and four possible action rules. Two pairs implement every order correctly. For those pairs it checks both desired actions against all 16 outsider rules, 64 cases, and constructs a four-message counterexample to show the limit of the result.
