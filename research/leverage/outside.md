# Does having fewer alternatives make confrontation more likely?

**What someone stands to lose by resisting and what they need to get through the week are different constraints.** In one model, losing the next job makes resistance more attractive. Losing the money to wait makes it impossible. A third constraint belongs to the employer. If a qualified substitute is available, the employer may never make the demand.

These are conditional implications of a game. We have chosen a disputed claim as the unit of analysis. Only the model calculations are being tested here. We use no strike deaths, interviews or conflict records to estimate the payoffs or probabilities.

## What passes between models

| Component | What another component may use | What stays separate |
|---|---|---|
| Production | Working installations by the deadline, or completed lots of accepted work | Queued requests, idle kits and incomplete lots |
| Qualification | Interchangeable units left after prior commitments | Labor hours, output already promised and nominal plant capacity |
| Pricing | Additional payoff from exercising the alternative, relative to settlement | Sunk costs and expenditures already charged to other branches |
| Worker | Whether this person would resist a demand if made | The employer's decision to make one |
| Institution | Probability of force **given resistance** | Authorization and execution conditional on authorization |
| Dispute | Probabilities of six mutually exclusive outcomes | Requests and refusals, which overlap the outcomes |
| Population | Expected counts in a fixed set of disputes | Any probability of at least one incident or estimates of fatalities |

The [data types and solver](dispute.py) take exact probabilities. The [two production adapters](outside.py) can be exchanged. Each alternative carries its unit and deadline. Within a dispute the program rejects a mix of units or horizons. The population calculation accepts different activities over one horizon because it adds incidents. Shared resources must already be allocated once. Names cannot establish physical compatibility.

## A worker inside a dispute

A worker gets utility E by dropping the claim. This includes the value of any safe alternative. Resistance gives G if successful and −H otherwise. With the common belief p that force follows resistance, the worker resists precisely when both conditions hold.

1. Liquid funds cover the amount needed to wait.
2. (1 − p)G − pH > E.

Use risk-neutral expected utility in the stated payoff units, observable worker type, no borrowing beyond recorded funds and a tie in favor of dropping the claim. If G + H > 0, the second condition is p < (G − E)/(G + H). The liquidity gate rules out attempts that cannot be financed even when expected utility is positive.

Now let a sponsor anticipate that choice. On concession it receives B. On resistance it gains B − S if force occurs and may still have a fallback on failure. The charge C applies to any demand. It makes the demand only when the expected payoff strictly beats the outside option. A safe job for the worker can encourage dropping a claim. This specification assumes the sponsor retains B even then. If a departure deprives the sponsor of output, price that consequence in a different game.

| Worker type | Safe utility | Funds for a wait costing 10 | Response if asked | Chance of force with no substitute |
|---|---:|---:|---|---:|
| Good alternative | 60 | 10 | Drop claim | 0 |
| Poor alternative | 20 | 10 | Resist | ¼ |
| Poor alternative, cash short | 20 | 0 | Drop claim | 0 |

G = H = B = 100, S = 20, C = 8. The institution authorizes with probability ½ and implements half of authorized decisions. Their product is ¼ by the conditional probability rule. Resisting is worth 50. These three cases use the same overall p. In the executable rows it is represented as ¼ times one. The [example input](outside-example.json) and Lean example use ½ times ½. This changes the mix of denials and unexecuted orders.

## The alternative belongs to someone

Production takes place before choice. The sponsor can decline pressure, learn the state and take ordinary settlement or exercise the alternative. For q qualified, uncommitted units the option pays V = max(0, q × net margin − activation fee). We charge the fee only on exercise and assume the net margin already prices any displaced use. Concession or force precludes exercise. On resistance without force the option remains available with conditional probability k. Exercise after failure leaves the worker's success payoff unchanged. The sponsor never collects both B and V.

The branches below use the same [one-day team queues and commissioning rule](../productive-capacity/worlds.md#how-small-models-compose). Two teams share reviews. There are 16 kits and 16 reviews unless varied. Protect 12 prior orders and qualify at most four surplus units. Each is worth four to the sponsor with a total activation fee of three. Use the [earlier game](collective.md#a-threat-without-an-incident) with worker G = B, E = 0 and enough funds.

| Change | Available units | Sponsor's option | Charge | Outcome |
|---|---:|---:|---:|---|
| Neither | 0 | 0 | 32 | Ordinary settlement |
| Free coding alone | 4 | 13 | 32 | Replacement |
| Cheaper pressure alone | 0 | 0 | 8 | Resistance, ¼ chance of force |
| Both | 4 | 13 | 8 | Replacement |
| Both, 12 kits or 12 reviews | 0 | 0 | 8 | Resistance, ¼ chance of force |
| Both, at most three eligible | 3 | 9 | 8 | Resistance, ¼ chance of force |

For the fourth row, a demand facing resistance is worth ¼ × 80 − 8 = 12 if it rules out replacement. If a failed attempt preserves replacement with probability k, its value rises to 12 + ¾ × k × 13. **The decision reverses at k > 4/39**, just over 10%. At equality the sponsor prefers the certain 13. At k = 1 expected replacement use is three units, with a ¼ chance of force. This is an algebraic threshold in a hypothetical contract. Whether these branches are exclusive is an empirical question.

Swap in [the 90-day refit schedules](../productive-capacity/labor180.md#a-180-day-staffing-test). A post-day represents 40/7 hours of accepted work. For this experiment one fully interchangeable lot needs 2,000 post-days, with no prior claims and a maximum of four lots. Rebuilding the schedules gives 5,611.2 post-days at baseline and with twice the volunteers, enough for two lots. Twice the instructors gives 11,006.4, enough to use four. With the original study's material limit even the extra instructors give only 4,646.4. At the same chosen payoff per lot, the extra instructors change the decision only in the unrestricted comparison. The four-lot crossing occurs for lot sizes above 1,402.8 and at most 2,751.6 post-days. The schedule is hypothetical. The value conversion is a second, independent hypothesis.

## What the parties know

Both see the same signal before committing. States with identical signal labels remain indistinguishable. Within each signal let p be the mean conditional response, W the mean of V, and L the mean of (1 − response) × k × V. Take that last expectation **jointly**. Conditional on resistance the sponsor demands precisely if p(B − S) > C + W − L. On concession the rule is B > C + W. After the choice, score each underlying state separately.

- **Information.** Give equal probability to responses ¼ and ¾, with no replacement. A hidden state gives p = ½. The worker drops the claim at the tie. Reveal the state first and expected force rises to ⅛. The marginal probabilities and production are unchanged.
- **Dependence.** In two equally likely hidden states let response be 0.1 or 0.4 and replacement value be zero or 64. Permit retry. Pairing 64 with 0.1 gives W − L = 3.2. Pairing it with 0.4 gives 12.8. The sponsor compares 20 with 11.2 or 20.8. The resulting exposure is ¼ or zero. Using independent marginals would give eight as the lost option value and miss the second decision. With no pairing evidence, retain both answers.

## From one dispute to a population

Hold a set of 100 distinct disputes and their institutions fixed. Count potential disputes before observing the sponsor's choice. In the table above, take 40, 40 and 20 workers of the three types respectively. Without an employer substitute, the model gives 10 expected incidents. Move all 40 people with good alternatives into the second row and that rises to 20. If 60 of those 80 also lose the means to wait, it falls to five. With the original mix and an employer alternative worth 13 that expires on demand, 40 anticipated refusals deter the demand and 60 demands end in concession. All 100 disputes involve zero force in that last scenario.

Sum expected counts across matched games. No independence assumption is needed. Shared shocks still matter for tail risk. Reactions across sites, private information, changing claim volumes or one shared stock promised to several buyers require another model.

## What Lean checks

[Outside](../../proofs/ResearchLab/Economics/Outside.lean) proves the commitment limit (`protected_first`), reduction to the previous authority model (`choice`, `reduce`), and the positive-incidence `window` for C ≥ 0, L ≤ W, B > S and B + H > 0. At fixed response and worker, `compare` orders exposures by effective cost and `more_value` handles rising outside value at common k. [OutsideOptions](../../proofs/Studies/OutsideOptions.lean) checks `timing`, `pairing` and `information`.

[Agency](../../proofs/ResearchLab/Economics/Agency.lean) nests a Worker, Institution and Sponsor in a Dispute. It proves `cutoff`, factors exposure into request, resistance and response (`factor`), and recovers the earlier game (`embeds`). At fixed sponsor and nonnegative response, `subset`, `better_exit` and `more_funds` order exposures when one worker constraint moves. The `aggregate` theorem lifts a pointwise inequality to common nonnegative weights using [the finite risk result](../../proofs/ResearchLab/Information.lean). [Studies.Agency](../../proofs/Studies/Agency.lean) checks `reversal` and `deterrence`. The proofs do not certify the Python interpreter, the production assumptions or the historical premises.

## How this could fail

The [Afghan studies](afghanchoices.md) measure earnings, stated support and reported motives. [US investigators](afghandoctrine.md) also describe risks in declining to cooperate. In [Helmand](helmand.md) even abstention could be dangerous. Those facts motivate changing the safe branch. They do not identify the worker payoff parameters.

Before any change, record pending claims, genuine job offers, liquid resources, time until the next paycheck, verified backup orders and who sees each fact. Then record requests, withdrawals, employer substitutions, decisions by authorities, injuries and the eventual terms. Compare comparable changes to a safe exit separately from changes in resources available during a dispute. A union fund could affect both. Incidents alone cannot distinguish intimidation, deterrence and ordinary agreement. Transfers from labor disputes to insurgency evidence or government collapse require independent evidence on the actors, actions and payoffs.

The [lab's previous queue forecast](../constraint-tests/composition.md) failed its primary comparison. The [larger forecast test](../../frontier/questions.md#worlds-ensemble) remains open. These counterexamples are useful for rejecting invalid combinations before a forecast is fitted.

## Replay

Run `just verify-outside` for the [published results](outside.json) and [tests](test_outside.py). The tests exercise 1,152 physical configurations, 1,500 old-game cases, 1,728 comparisons with terminal payoffs, 360 worker embeddings and 13 couplings. They include malformed inputs and exact ties. Inspect the [dependency graph](../../frontier/lineage/outside.json).

```sh
export PYTHONPATH=.
p=research/leverage/outside.py
uv run --locked --offline python "$p" --case retry
uv run --locked --offline python "$p" --case population
uv run --locked --offline python "$p" --scenario research/leverage/outside-example.json
(cd proofs && lake build Studies.Agency Studies.OutsideOptions && lake env lean CheckAgency.lean && lake env lean CheckOutside.lean)
```

To build a population, use `population` on solved cases with positive integer counts. For a new dispute copy the example. The optional top-level `worker` takes `success`, `harm`, `safe`, `funds` and `need`. For a refit replace the state's `shift` with `"factory": {"plan":"refit","days":90,"post_days_per_lot":2000,"prior":0,"eligible":4}`. Use exact integers or fraction strings. State weights must sum to one. No individual-level data are required.

Local abstract search across all years, newest five, PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, found zero results for `"outside option" "strike" "replacement"`, `"bargaining" "replacement workers"` and `"outside options" "labor" "risk"`. Of 16 hits for `"compositional game theory"`, [Composing games into complex institutions](https://pubmed.ncbi.nlm.nih.gov/36952434/) and its [preprint](https://arxiv.org/abs/2108.05318) give useful context for nesting decisions. [Obstructions to Compositionality](https://arxiv.org/abs/2307.14461) discusses limitations of composition. These are background readings. All numerical choices here are explicit scenarios.

[Release outside-v1](../../releases/outside-v1.json) pins the code and inputs. Run `just replay outside-v1 outside` and `just replay outside-v1 knowledge`. Check the theorems with `just replay outside-v1 cached-outside proofs/.lake/packages`.
