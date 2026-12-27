# Which part of the cost of a firm disappears?

**Making the first copy affordable to a small firm can reduce concentration. Making a whole organization more effective at every branch can raise it.** A paper using US Census data finds both signs in its model, even at the same increase in software's share of investment. We use its published counterfactuals to ask what we can learn from aggregate statistics.

[Trade and purchasing power](terms.md) · [Observed service markets](hosts.md) · [Results](scope-signals.json) · [Checks](hosts.md#checks)

## Same spending signal

[Jiang and Rubinton, Census CES working paper 26-28, pp. 2 and 36–37](https://www2.census.gov/library/working-papers/2026/adrm/ces/CES-WP-26-28.pdf#page=36) examine software a firm can use at multiple establishments. In the underlying US data, firms operating more establishments are more likely to invest in custom software and spend a smaller fraction of capital expenditure on it. Both selection and scale matter. The table below reproduces the **model changes** from Table 5. It does not measure what happened after generative AI arrived.

| Change, percentage points | Lower price | Lower adoption cost | More weight on software in production | All three |
|---|---:|---:|---:|---:|
| Software share of investment | +0.9 | +0.9 | +0.9 | +2.4 |
| Firms adopting | +1.8 | +1.5 | +0.3 | +2.3 |
| Establishments held by top 1% | +1.9 | −1.0 | +1.3 | +3.9 |
| Sales held by top 1% | +2.2 | −1.6 | +2.3 | +4.9 |
| Labor share | −0.6 | 0.0 | −0.3 | −0.9 |

The authors calibrated the first three separate shocks to the same movement in investment share. The fixed-cost reduction lets firms below the previous adoption threshold compete. A fall in the price of using more of a nonrival asset can disproportionately benefit a firm that already spreads the asset over many outlets. Making the first copy free, making every execution cheaper and making an agent capable of managing more production are economically different experiments.

## A sharp range

Treat the first three columns as alternative worlds. Put probabilities P, F, B on them. We use their printed point values throughout. They are sufficient for an exact **forecast** calculation. This is a restriction on expectations. An observed country with mixed technology changes need not equal a probability-weighted average of these columns.

Even knowing the expected adoption increase is 1.5 percentage points alongside the 0.9 investment movement leaves every forecast for the top sales share from **−1.60 to +2.22 points** possible. The adverse endpoint for large firms is the fixed-cost scenario alone. The opposite endpoint puts 80% on the price experiment and 20% on software-biased production. Any mixture of these two forecasts retains both signals.

Let q = P+B, the probability that concentration increases in these three alternatives. At that expected adoption rate the weights have to be 0.8q, 1−q and 0.2q. Thus

- Every q from zero to one is possible. The direction is completely unidentified.
- The expected change in concentration is −1.6 + 3.82q. It is positive above q = 80/191, about 41.9%. A positive expected change can coexist with a fall being more probable.
- Expected labor share falls by 0.54q points. A third informative measurement could separate the forecasts. No probability has been fitted to data here.

This calculation is exact without Monte Carlo. A posterior over the three worlds can be plugged in directly. A simulation with more states would need a new test that the states actually span the relevant mechanisms.

## A diagnostic for missing mechanisms

In **tenths** of a percentage point, write A for expected adoption, L for the expected decline in labor share and S for expected top sales growth. Across all three-state beliefs,

    27 S = 168 − 40 A + 191 L
    27 P = A + 4 L − 15
     3 B = L − 6 P

A negative implied probability rejects this restricted account. If A and L are inside the triangle, a substantial residual in S rejects it too. Half a tenth of uncertainty in each printed coefficient can translate to **0.478 percentage points** in the inferred sales change. Allowing another half tenth for a separate reading of A and L widens this bound to **0.906 points**. Both are deterministic error bounds. They leave out sampling uncertainty, omitted mechanisms and errors in the original model.

Now take the simultaneous experiment. The +2.3 adoption and +2.4 software investment movements already exceed the individual maxima. Its +4.9 sales movement exceeds the sum of the three separate movements by **2.0 points**. The establishment movement exceeds their sum by 1.7. Either sign survives rounding all four entries by half a tenth. There is no sound way to extrapolate the historical price shock to free software by multiplying it by a large number.

## What to measure next

For a US and Chinese comparison, follow incumbent and entering firms separately and fix industry and initial establishment count. Look for first-time adopters, the number of sites served by each deployment, physical output per site, the cost per successful execution and the share of sales at the largest firms. A fall in the cost of starting up should first show up among firms too small to have adopted before. If existing networks instead grow faster and per-site staffing falls, test the returns to extending an installed system. Both can occur.

The [US repricing exercise](repricing.md) measures a valuation change. The [Chinese investment reconstruction](investment.md) covers a wider product class, with incomplete period detail. Neither reports this joint distribution. Repeating the same nominal accounting comparison cannot close the identification gap.

## What is proved

[ScopeSignals](../../proofs/Studies/ScopeSignals.lean) uses only nonnegative beliefs summing to one and the displayed single-shock responses. `bounds` supplies supporting lines, `sharp` constructs any sales change in the stated interval, `probability` links the sign, mean and labor signal, and `recover` gives the inverse. `interaction` checks the fourth column. `sensitivity` and `rounded` propagate fixed measurement errors. The [reader](../../proofs/CheckHostPanels.lean) checks six integer rows. The [program](scope_signals.py) reads all 20 printed cells from the archived PDF, with signs, and [tests](test_service_trade.py) compare 1,326 probability vectors. Those are checks on the argument, independent of whether the US calibration transfers abroad.
