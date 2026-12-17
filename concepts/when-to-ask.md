# When is another question worth asking?

You have time to make one call about a shipment. Should you call now, check tracking, or simply wait? The answer depends on what you could do **after** the result.

The [three scenarios](../data/supply-chain/) give us a small model whose arithmetic can be checked by hand. Costs and payoffs are hypothetical.

## With one question

Without new information, waiting pays 0. Replacing and expediting both have expected utility −2.40.

- **Call the supplier.** In 20% of cases the supplier says the order is pending. Replace it for a payoff of 10. Otherwise wait. Subtract the cost of the call to get `0.20 × 10 − 1 = 1.00`.
- **Check tracking.** If the scan is current, wait. If stale, replacing and expediting each have expected utility `(10 − 4) / 2 = 3`. Subtract the tracking cost to get `0.40 × 3 − 0.50 = 0.70`.

Calling first wins.

## With two questions

A current scan ends the investigation. A stale scan tells you the call will distinguish exactly the two cases you still care about.

| Branch | Probability | Final decision | Payoff before costs |
| --- | ---: | --- | ---: |
| Current | 0.60 | Wait | 0 |
| Stale, pending | 0.20 | Replace | 10 |
| Stale, shipped | 0.20 | Expedite | 10 |

Gross expected payoff is 4. Tracking always costs 0.50 and the call is needed 40% of the time. Expected net utility is **4 − 0.50 − 0.40 = 3.10**.

Calling first also reaches the correct decision if you check tracking whenever the supplier says “shipped.” That answer occurs 80% of the time, so the net is **4 − 1 − 0.80 × 0.50 = 2.60**. Both policies reach the same final choices. The difference comes from how often they need to ask the second question.

## General rule

Let $b$ be a probability distribution over possible worlds, $a$ a final decision, and $U(a,w)$ its payoff in world $w$. The best value available by stopping is

$$S(b) = \max_a \sum_w b(w) U(a,w).$$

For an available question $q$ with cost $c_q$, average the value of the best continuation over the possible answers $y$. With $h$ questions left and history $D$, the value of asking is

$$A_h(q) = -c_q + \sum_y P(y \mid b,q) V_{h-1}(b_{q,y},D \cup \{(q,y)\}).$$

Here $b_{q,y}$ is the belief after seeing the answer. At zero remaining questions, $V_0 = S$. Otherwise choose the largest value among stopping and all feasible questions. Stop on a tie. Subtracting $S$ from the best value gives the **net value of continuing**.

[Run the exact solver](../research/value-of-information/voi.py) from the repository root.

```bash
python3 research/value-of-information supply --trace
```

The [rounding case](../research/value-of-information/cases/rounding.json) shows why one-step lookahead can fail even when it knows all the probabilities. [Evidence selection](evidence-selection.md) discusses what changes when those probabilities must be learned.
