# How much does a second opinion add when the evidence overlaps?

[Agent Tuning](https://github.com/adam-s/agent-tuning) suggests measuring repeated decisions before combining them. Its [amplification example](https://github.com/adam-s/agent-tuning/tree/main/applications/amplify) considers independence. Here we can test one failure mode with known answers, without running an LLM.

Use the [previously scored cross-role profiles](network.md#does-an-address-improve-matching). Each of three deterministic rules proposes a prime UEI or abstains. Count an error whenever the proposed UEI differs from the masked subrecipient UEI. Accept a vote only when two or three rules respectively propose the same nonempty ID. Review all other cases separately. This is a retrospective comparison.

| Rule | Correct | Wrong | Deferred |
| --- | ---: | ---: | ---: |
| Unique name | 532 | 163 | 19,586 |
| Name with ZIP required | 703 | 56 | 19,522 |
| Strict street and ZIP | 532 | 25 | 19,724 |
| Two votes | 667 | 44 | 19,570 |
| Three votes | 356 | 5 | 19,920 |

Only 939 of 20,281 profiles elicited any proposal. Restrict to those 939 to avoid diluting error rates with easy abstentions. If three error flags were independent with fixed marginal rates a, b and c, the expected number with at least two errors would be 939 × (ab + ac + bc − 2abc) = 15.034. We observed **44**. Two errors could select different IDs, although all 44 agreed here. Even unanimity accepted five wrong IDs.

The independence calculation is a diagnostic. All three rules use the same names, two share postal data and difficult records concentrate errors. Selecting on any vote also changes dependence. The results do not estimate LLM error rates or isolate a causal effect of shared context.

**Decision.** Compared with requiring a ZIP, majority voting prevents 12 wrong links at the cost of losing 36 correct ones. If deferral is worth zero and a correct link is worth one, majority wins this comparison only when a wrong link costs more than three. For sensitive joins seek an independent registry identifier before promotion.

**Next experiment.** Freeze prompts, case set, maximum calls and stopping criteria. Randomize a second reviewer between shared context, fresh context with the same source, and fresh context with a separate identifier source. Hide labels and score joint errors, coverage, review cost and false links per accepted decision on untouched families. Keep a final test set out of the instruction-editing loop. Stop on verified evidence or abstain at budget exhaustion.

Replay [aggregate results](votes.json) with `PYTHONPATH=. python research/company-evidence/votes.py .local/source-cache --check`. Requires the same four collections as the [network study](network.md#replay).
