# A local encounter in five steps

Use [world_kernel.py](world_kernel.py) to compare supplied strategies in a finite model. From the repository root set `PYTHONPATH=.:research/capital-worlds`. The kernel uses the standard library.

## Two orders share one port

In this synthetic example, each buyer sees a request. Neither knows whether the port is closed. An open port fills two thirds of attempted orders. State counts deliveries.

```python
from dataclasses import replace
from fractions import Fraction as F
from world_kernel import Context, Kernel, conditional, point

prior = {Context(0, closed, "A"): 1 for closed in (True, False)}
orders = Kernel(
    observe=lambda c: point("request"),
    policy=lambda agent, signal: {"order": 3, None: 1},
    execute=lambda c, intent: point(None) if c.shock else {"filled": 2, None: 1},
    transition=lambda c, action: point(c.state + (action == "filled")),
    report=lambda c, action, after: point(action),
)
assert conditional(orders.events(prior), lambda e: e.after)[1] == F(1, 4)
always = replace(orders, policy=lambda agent, signal: point("order"))
assert conditional(always.events(prior), lambda e: e.after)[1] == F(1, 3)

# Pass on the joint law. B sees only its own request.
second = conditional(orders.events(prior), lambda e: Context(e.after, e.context.shock, "B"))
assert conditional(orders.events(second), lambda e: e.after)[2] == F(1, 8)
```

Redrawing the port condition independently for B would halve the probability of two deliveries to 1/16. For a response to a public announcement, carry `(e.after, e.report)` in the next state and let the next agent's `observe` select the public part.

## Information and actions

`Context(state, shock, agent)` holds local truth, a possibly shared shock and the actor. The prior can correlate all three. Each callback returns a mapping from hashable outcomes to nonnegative integer or `Fraction` weights, including raw counts. Each row is normalized separately. Empty or all-zero rows fail. `point(x)` gives certainty.

| Callback | Field in `Event` | Meaning |
| --- | --- | --- |
| `observe(context)` | `signal` | Information available before deciding |
| `policy(agent, signal)` | `intended` | Supplied strategy, including a chance of no attempt |
| `execute(context, intended)` | `executed` | Realized action, possibly different from the intention |
| `transition(context, executed)` | `after` | New true state |
| `report(context, executed, after)` | `report` | Observable record, possibly noisy or missing |

`None` as intent skips execution. A failed attempt has `intended is not None` and `executed is None`. Use an explicit label for a deliberate hold. Both transition and reporting still run. The full event includes `context` for analysis. Give policies only the information they can use, including any remembered history. Keep callbacks pure and express randomness through rows.

## Compare, count and replay

`events(prior)` streams `(event, Fraction)` pairs once. `conditional(events, key, given=predicate)` pools equal keys and normalizes the selected mass. Impossible evidence raises `ValueError`. Omitting `given` returns the marginal. To intervene, replace a callback and rerun from the same prior.

In the [private alarm test](test_world_kernel.py), selecting on intention gives 36% success among attempts and 74% otherwise. High-risk sites attempt more often. Assigning everyone to attempt gives 60% success versus 50% if nobody attempts. These are synthetic comparisons under fixed execution and outcome rules. Observed counts alone cannot justify those rules under intervention.

For large runs, draw a context with `sample(prior, rng)` or supply one from a local schedule. Call `orders.draw(context, rng)` with a seeded `random.Random`, update the affected state and reuse each shock for its actual duration. Accumulate a `Counter` by the fields of interest. `probabilities(counts)` converts a count row to exact shares. Keep the denominator and seed. Draws use integer tickets and depend on row iteration order.

Run with the lab environment from the repository root.

```sh
export PYTHONPATH=.:research/capital-worlds
python -m pytest -q research/capital-worlds/test_world_kernel.py
/usr/bin/time -f 'peak KiB %M' python research/capital-worlds/test_world_kernel.py
```

The tests compare all paths with 576 equally likely tickets. The separate timing run uses seed 20261228, 31,250 alternating shifts and 32 machines per shift. It keeps 32 damage flags and ten occupied count cells for one million transitions. Machines share an outage draw each shift. Transitions are dependent within shifts and through machine histories.

See [the physical and historical cases](world-check.md) for observed reports, supplier choices and proofs of what can be learned from marginal counts.

## Limits

The callback arguments specify all dependencies. Encode common causes explicitly, including correlated observation errors. For simultaneous decisions, freeze what each party sees before resolving actions. If announcing an intent matters physically, include the announcement in the executed outcome. Recompute strategic responses when a changed rule affects incentives.

Pool histories only when the retained state determines future information and transition laws under every policy being compared. Exact enumeration can grow exponentially. Streaming memory depends on active state, row support and distinct count keys. Keeping a key per event defeats the bound.
