# Can a bottleneck turn cheap software into bargaining power?

**The strongest evidence here concerns a change of supplier, timing or control.** The historical test gives us little confidence in predicting fighting from a national mineral balance. These studies concern copper as one input into reproducible capital. They do not assume that more compute must imply conflict.

| Question | What survives the test |
|---|---|
| [Can a factory reproduce its own copper?](copper.md) | If gross metal embodied in new orders quadruples over a lifetime, even perfect recovery from the retiring cohort supplies at most a quarter. China needs feed beyond current domestic mines. In a separate 180-day US stress, title and delivery dates matter as much as tonnage. |
| [Who can supply the US?](cargo.md) | A reported 45% subsidiary interest hides an explicit control declaration. A new route moves copper from those plants. Another venture demonstrates how a minority partner can secure metal for sale. Monthly flow bounds tighten or disappear as firms enter the pool. |
| [Does copper pressure predict fighting?](risk.md) | A time-only gain reverses across held-out regions. Even choosing a common blend after seeing all 1,792 outcomes cannot beat context on log loss. Neither this finding nor the material scenarios estimate a probability of war. |
| [What happens when a source is wrong?](correction.md) | Two Congos were merged in an upstream country code. The corrected panel changes which reserve decisions pay off. Both original releases and frozen prediction sets remain replayable. |

The [fleet](../capital-worlds/fleets.md), [capital replacement](../productive-capacity/autonomy.md) and [payments](../capital-worlds/payments.md) studies treat installed equipment, software creation and capture of income separately. Repeat the chain with incremental AI orders, actual substitution decisions and contract rights. Keep concessions and threats visible even when armed conflict never occurs.

## Checks

From the repository root on the computation host, start with Git only.

```sh
just verify-pressure
just knowledge why claim:cargo-range
just knowledge impact research/continuity/files.json#/documents/books2024.csv --kind claim
```

The first command rebuilds four summaries and runs 18 tests. With the same pinned packages and 169 private inputs, run

```sh
just verify-pressure-data .local
just verify-proofs
```

The data check uses 20 [risk files](risk-evidence.json) under `.local/material-risk/work`, 85 [reused inputs](../continuity/files.json) under `.local/continuity/v1`, 16 [physical sources](copper-evidence.json) under `.local/copper-chain/work` and 48 [cargo sources](cargo-evidence.json) under `.local/cu-firm/work`. They include short excerpts and transcriptions where full documents were unavailable. The check rebuilds both prediction sets, the original and revised reserve tables, and the company evidence totals. The fit isolation check edits gap and future labels. The [Lean reader](../../proofs/CheckPressure.lean) compares 28 named rows. It checks the quantitative hypotheses for the stated theorems, leaving source reliability and the choice of question open to challenge.

[Initial comparison](risk-plan.md) · [Correction limit](repair-plan.md) · [Risk lineage](../../frontier/lineage/risk.json) · [Physical lineage](../../frontier/lineage/copper.json) · [Company lineage](../../frontier/lineage/cargo.json) · [Research index](../)

[Release pressure-v1](../../releases/pressure-v1.json) pins the tested tree and its private inputs. From the [restored archive](../../releases/), use `just replay pressure-v1 pressure`, `just replay pressure-v1 pressure-data`, `just replay pressure-v1 knowledge` and `just replay pressure-v1 cached-pressure proofs/.lake/packages`.
