# What can Washington infer from economic talks?

**A more valuable deal can leave the frequency of talks unchanged while the US buys more backup capacity.** The reason in this game is that a government planning to restrict trade later also wants the benefits of trade now. The US responds to that incentive. This is a conditional result. The survey and meeting below test one premise about public consent and illustrate the kinds of agreement we need to distinguish. They do not estimate the game’s payoffs.

## What happened at Shenzhen

On [November 11, 2026](https://www.gwytb.gov.cn/m/speech/202611/t20261111_12822585.htm), Beijing’s Taiwan Affairs Office invoked its one-China principle, the APEC memorandum and precedent for Taiwan’s participation. On [November 18](https://www.gwytb.gov.cn/m/fyrbt/202611/t20261118_12823740.htm) it described political dialogue on cross-Strait relations and unification on the basis of its one-China principle and the 1992 Consensus. These are translations of separate statements about different venues.

[Taiwan’s envoy Stan Shih attended](https://focustaiwan.tw/politics/202611190024) and [discussed AI and semiconductor supply](https://focustaiwan.tw/business/202611190021). The [November 18–19 APEC declaration](https://www.apec.org/meeting-papers/leaders-declarations/2026/2026-apec-leaders-declaration) addresses regional AI cooperation. These observations establish participation. They give no evidence that Taipei accepted the separate political precondition or Washington obtained a binding guarantee of supply.

## How much of the public could support both positions?

The [Mainland Affairs Council summary](https://ws.mac.gov.tw/001/Upload/297/relfile/8010/6976/365e5ddf-5983-4d82-8037-292648b8e53e.pdf#page=2) reports 1,074 valid telephone interviews of adults aged 20 and over on November 12–16. In the [Chinese tables, questions 5, 7 and 11](https://ws.mac.gov.tw/001/Upload/295/relfile/7837/84700/af42c9c5-5a78-4a95-8fbf-9d7edd2e0a86.pdf#page=2), 71.8% supported attending APEC on terms of parity and dignity. Of all respondents, 64.2% rejected the stated political precondition for official interaction, 14.9% agreed with it and 20.9% expressed no view. A separate 83.2% opposed the one-country, two-systems proposition as described.

Assume the same weights and denominator. The share answering yes to A and taking position B lies between max(0, A + B − 100%) and min(A, B). Those bounds are attainable for each pair using just its two reported margins. We have no individual cross-tabulation.

| Supported APEC participation and also… | Range using printed margins | Lower bound allowing rounding | Lower bound under wider stress |
|---|---:|---:|---:|
| Rejected the political precondition | 36.0–64.2% | 35.9% | 29.92% |
| Opposed one country, two systems | 55.0–71.8% | 54.9% | 48.92% |

A small detail changes the interpretation. **More than half the APEC supporters** must have rejected the precondition, even allowing half a tenth of a percentage point of rounding in each margin. Twice the minimum overlap exceeds the corresponding support by only 0.05 points in the worst rounding case. For the entire sample the overlap could be below or above half. And the first conclusion can flip if rejection is only 0.2 points lower than printed.

The last column moves each margin down another 2.99 points, the survey’s stated sampling error. It is a sensitivity check, without simultaneous confidence coverage. Framing, nonresponse, sponsor effects and different weights could also change the inference. No question asked about an actual package of trade benefits in exchange for concessions. Respondents have no assumed legal veto. See [Putnam on domestic constraints](https://www.cambridge.org/core/journals/international-organization/article/abs/diplomacy-and-domestic-politics-the-logic-of-twolevel-games/B2E11FB757C4465C4097015BD421035F) for the motivation to check what a negotiated package might command at home.

## What an agreement reveals

Building on the [earlier response game](taiwan.md#two-games-in-which-leverage-has-different-signs) and [costly signal model](../constraint-tests/policy.md), suppose a narrow economic arrangement is available and participation does not settle the political question. The following game is ours. [Fearon’s work on costly signals](https://web.stanford.edu/group/fearon-research/cgi-bin/wordpress/wp-content/uploads/2013/10/Signaling-Foreign-Policy-Interests-Tying-Hands-versus-Sinking-Costs.pdf) motivates distinguishing the payoff from an action from what it reveals.

1. Beijing privately knows its type. A flexible type values holding out at 1, a demanding type at 8. Either can participate and obtain economic surplus G. Assume G exceeds 3. Surplus is the net benefit after paying for compute, physical inputs and implementation. Cheaper software may raise it. Losing access to valuable imported components could reduce it.
2. Washington observes whether Beijing participates. It can buy backup supply for 1 or risk losing 5 if the type is demanding. Assume full protection, risk neutrality and a prior of one third demanding. Washington minimizes this one exposure. These units are hypothetical. We do not subtract losses already incurred under both actions.
3. Either type in Beijing also gains 2 if Washington defers its backup. This represents the continuation value of retaining an exposed trading partner. The flexible type always participates because even 1 + 2 is less than G. A refusal then reveals the demanding type and Washington buys backup. When refusal never occurs we retain that off-path belief.

Let x be the demanding type’s probability of participating and y the probability that Washington defers after participation. The demanding type compares G + 2y with 8. Washington compares 1 with 5 times the posterior demanding share, x / (2 + x). Its indifference point is x = 1/2. The demanding type’s indifference point is y = (8 − G)/2.

| G | Demanding type participates | Overall participation | Demanding share after participation | US buys backup after participation |
|---:|---:|---:|---:|---:|
| 5 | 0 | 2/3 | 0 | 0 |
| 6.5 | 1/2 | 5/6 | 1/5 | 1/4 |
| 7.5 | 1/2 | 5/6 | 1/5 | 3/4 |
| 9 | 1 | 1 | 1/3 | 1 |

**At 6.5 and 7.5 the participation history looks identical.** To keep the demanding type willing to sometimes hold out as surplus increases, Washington has to make the reward from inducing dependence less frequent. Including refusals, the chance of buying backup rises from 3/8 to 19/24. Expected US cost including uncovered losses stays at 1 in each case. The US is indifferent after participation. Inferring worsening private information from the extra backup purchases would be a mistake in this example.

### Which premises matter?

- If Washington had to commit to the same backup policy before observing Beijing’s choice, the benefit from deferral would cancel in the participation decision. Both middle cases would then induce only the flexible type to participate. Changing who moves first removes the result.
- With a prior of one tenth demanding, at 6.5 both types participate and Washington defers. With less exposure or a higher backup price, the same arrangement can give no information at all.
- If economic rewards also change political values or the cost of replacing suppliers, vary those terms too. The [Honghai case](../decision-cases/honghai.md) demonstrates why a supplier’s revenue concentration cannot set the buyer’s loss. An alternative that shares a bottleneck may provide little protection.
- The prior concerns a stylized economic type. Neither the prior nor any entry in the table is the [probability of an invasion](taiwan.md). No military outcome enters these payoffs.

## What would test this?

For an upcoming negotiation, register separately whether the parties attend, whether they accept a named condition, when ordinary buyers actually receive goods and whether a US backup contract became binding before or after the meeting. Look for a change in the net benefits of normal trade with evidence on the price and effectiveness of backup. If backup was irrevocable before the talks, drop this signaling mechanism for that case. An isolated summit cannot distinguish the middle rows. Track actual deliveries alongside the count of meetings.

## Checks

Run `just verify-forum` for [public arithmetic](forum-results.json) and [1,215 comparisons of candidate strategies](test_forum.py) using the original payoffs. Run `just verify-forum-data .local` for the seven [archived sources](forum-inputs.json) in `.local/conflict-review/v1/`, including Chinese and English survey versions. [The reader](forum.py) checks the published figures and solves the strict cases. It excludes exact parameter boundaries where replies can tie.

[InsuranceSignal](../../proofs/ResearchLab/Economics/InsuranceSignal.lean) proves the best response conditions and the unique solution in the three open regions for an interior receiver threshold. [Studies.Forum](../../proofs/Studies/Forum.lean) proves the middle comparison with real mixing rates and proves `majority`, `overlap` and `opposite` on a common 10,000-point survey grid. [CheckForum](../../proofs/CheckForum.lean) reads the three margins. The hypothetical game is independent of the survey weights. Run `just verify-proofs` and inspect the [dependencies](../../frontier/lineage/forum.json).

[Release forum-v1](../../releases/forum-v1.json) pins the three margins and the meeting records. Use `just replay forum-v1 forum`, `just replay forum-v1 forum-data`, `just replay forum-v1 cached-forum proofs/.lake/packages` and `just replay forum-v1 knowledge` with the archived inputs and pinned packages.
