# When the best allocation has no clearing prices

*Research Lab · 29 December 2026 · Methods paper 2 · Version 1.0*

## Abstract

One factory needs a complete kit. A repair shop can use any one of its parts. How much of their market can we solve before the delivery schedule is known? We construct a nonlinear inventory model with arbitrary finite delivery histories and time-varying storage losses. Total deliveries and integrated exposure give the **exact interval of possible final stocks**. In a two-part example the factory wins under every history, yet the existence of competitive prices depends on delivery timing. Lowering just one losing bid restores prices for every history. Lean checks the reduction, the allocation and the equilibrium conditions. On 8,192 constructed purchase decisions a compiled Lean rule took a median 15.922 ns per decision, compared with 36.738 ns for the first tested Runge–Kutta grid with correct decisions throughout. A direct formula in C took 2.894 ns. The advantage comes from solving for the decision once. We find no evidence of a general speed advantage for Lean or for AI discovery.

## The decision

Imagine a processor bidding for the last two tools needed to turn a batch into saleable stock. A repair shop wants at most one tool. The processor must commit before the delivery schedule resolves. Revenue is one unit per surviving unit of stock, with zero other costs and no outside value for unallocated tools. The planner maximizes total guaranteed value. A second question asks whether buyers choosing independently at common posted prices can implement the allocation. Here competitive market equilibrium means a price per distinct tool, nonnegative prices, zero prices for unsold tools, and each buyer getting a utility-maximizing choice. Ties may be assigned consistently.

Our [previous paper](stock-fit.md#the-decision) transferred a fitted interval into a differential equation. Here the equation supplies the payoff for a choice between firms. Uncertainty takes the form of an unknown schedule. We put no probability law on it. This lets us ask what additional observations would change the decision.

## Storage in Lean

Start empty. Add any nonnegative batch instantaneously. Between batches let x be usable stock and r a nonnegative loss rate on a normalized interval. The law is

**dx/dt = −r(t) x².**

A differentiable exposure clock a starts at zero, has derivative r and ends at d. Exposure has units of inverse stock. Thus d times stock is dimensionless. This is a constructed deterioration rule. Without a physical calibration one cannot interpret it as a measured law of storage.

For initial stock s the exact solution is x(t) = s / (1 + s a(t)). The denominator is positive. Differentiation gives the specified loss. Two nonnegative solutions with the same initial stock cannot separate because the larger one has the more negative derivative. The code below is the endpoint proof from the [reusable Lean module](../../proofs/ResearchLab/Economics/Decay.lean). Here `solution` checks the derivative and `ordered` applies the earlier [comparison lemma](../../proofs/ResearchLab/Economics/Stock.lean) in either direction.

```lean
theorem endpoint (h : Clock a r d) (hx : Flow s r x) : x 1 = keep s d := by
  have hs : 0 ≤ s := hx.start ▸ hx.level 0 (by simp)
  have hy := solution hs h
  have eq := le_antisymm (ordered h hx hy 1 (by simp)) (ordered h hy hx 1 (by simp))
  simpa only [h.finish] using eq
```

Write K(s,d) = s / (1 + ds). Lean's `Run` is an inductive definition of the world. Its three rules start an empty history, add a batch or wait through a genuine differential-equation path. The formal variables are total deliveries m, accumulated exposure D and current stock x. Every legal history has a last rule. We can therefore prove facts by induction without choosing a maximum number of steps or generating a single random clock.

## Exact range of histories

**Theorem 1.** For nonnegative m and D there is a legal history ending at x if and only if

**K(m,D) ≤ x ≤ m.**

Two identities do most of the work. Waiting twice gives K(K(s,d),e) = K(s,d + e). Delivering b after a wait gives K(s,d) + b ≥ K(s + b,d). These follow by clearing positive denominators. Moving all arrivals to the beginning minimizes stock. Delivering everything at the end maximizes it. For any intermediate x with m positive, wait empty, deliver the entire batch when e = (m − x)/(mx) units of exposure remain, then wait through e. The proposed e lies in [0,D] and attains x. If m is zero the only endpoint is zero. See `merge`, `later`, `bounds`, `choose` and `reachable` in the [proof](../../proofs/ResearchLab/Economics/Decay.lean).

This gives a compact description of the uncertainty affecting this particular terminal payoff. It would lose information for a penalty on a mid-period stockout or a buyer who can change plans after observing arrivals.

## Allocation and equilibrium

For n distinct tools the factory's kit is worth v. The repair shop can take one tool j worth wⱼ. Both can opt out. Utilities equal value less payment. Fix a best single bid W = maxⱼ wⱼ. The Boolean variable A awards the kit and Bⱼ awards tool j to the shop.

- Hard clauses forbid A and any Bⱼ together. They also forbid any two different B bits together.
- Soft clauses award weight v for A and wⱼ for Bⱼ. Fractional weights can be scaled to integers in finite rational instances.

This is weighted partial MaxSAT. Ordinary SAT asks whether a feasible assignment exists. Here we also require an upper bound on what any feasible assignment can earn. The [Lean proof](../../proofs/ResearchLab/Economics/KitMarket.lean) classifies all satisfying assignments and attains the upper bound max(v,W). There are only n + 2 feasible allocations among the 2^(n+1) bit strings, counting the idle outcome.

**Theorem 2.** When the planner chooses before the schedule, use v = K(m,D). Award the kit if v ≥ W, otherwise award a best single part. This guarantees max(v,W). The same early delivery schedule bounds every alternative from above. The [application](../../proofs/Studies/Clearing.lean) proves both directions in `solve`. Given integer m and W and exposure u/h with h positive, the verified decision reduces to

```lean
def buy (m u h best : ℕ) : Bool := decide (best * (h + u*m) ≤ m*h)
```

The operation takes the best rival as input. Finding it costs a pass over the bids. We prove the answer for this family of clauses, which lets us bypass a general solver. Arbitrary constraints between overlapping kits can destroy the reduction.

**Theorem 3.** For positive v and nonnegative bids there are just two ways prices can clear the market.

| Buyer receiving the goods | Necessary and sufficient condition | Supporting prices |
|---|---|---|
| Factory | Sum of all wᵢ ≤ v | Charge wᵢ for each tool |
| Repair shop taking j | wⱼ ≥ v and wⱼ ≥ v + wᵢ for each other i | Charge v for j and zero elsewhere |

If the factory gets everything, every tool must individually cost enough to deter the shop. If the shop gets j, every other tool is free. The price of j must deter the factory and leave the shop at least as well off as switching to any free alternative. Both opting out fails because all prices would be zero. The [market module](../../proofs/ResearchLab/Economics/KitMarket.lean) proves the equivalences in `kit_price`, `part_price` and `equilibrium`. A single price vector can implement the kit across **all** histories exactly when the sum of repair bids is at most K(m,D), by `robust_price`.

## A losing bid changes the outcome

We chose m = 6, D = 1/6 and w = (2,2) to recover the classic two-good example in [Brown's lecture notes, Example 1.1](https://cs.brown.edu/courses/csci1440/lectures/fall-2025/Competitive_Equilibrium_and_Gross_Substitutes.pdf#page=1) at the lower endpoint. The static example is established teaching material. Our experiment connects it to the exact set of attainable schedules and tests which changes restore competitive pricing.

| Exposure remaining at the single delivery | Final stock and kit value | Efficient choice | Competitive prices |
|---:|---:|---|---|
| 1/6 | 3 | Factory | None |
| 1/12 | 4 | Factory | 2 and 2 with ties |
| 0 | 6 | Factory | 2 and 2 with ties |

The table lets buyers know the schedule before bidding. Under advance commitment with worst-case valuation only the first row decides the guarantee. The factory always has the highest value. In the first row the shop needs both prices at least 2 to stay out. Paying 4 would make the factory walk away.

Now lower the shop's valuation for the second tool to 1. Its best alternative is still worth 2. The optimal allocation, its value and the physical process all stay the same. Prices of 2 and 1 now support the factory through **every** schedule. These changes are checked in `switch`, `timing` and `alternative`. A market survey collecting only the highest competing bid could settle the allocation and miss the obstacle to decentralizing it.

Allowing a separate package price changes the conclusion again. For example, a seller choosing between one package sale and one single sale can quote 3 for the pair and 2 per single in the first row. With the stipulated ties both buyers can accept the proposed outcome and the seller prefers revenue 3 to 2. This illustration assumes a restricted menu and no resale. The theorem covers linear prices only.

## Speed and independent checks

We [specified the timing comparison](clearing-protocol.md) before the measured runs. We used one CPU core of a Ryzen 7 4700U, Lean 4.33.1 and GCC 16.2.1. The grid contains m and W from 1 through 32 and u from 1 through 8 with h = 256. It contains **one exact tie** and 3,012 kit decisions. Each method had a warm-up and nine timed batches in shuffled order. The table reports nanoseconds per decision, including looping and accumulation. The [raw batch totals and errors](clearing-times.json) retain all ten methods. Ranges show variation across batches.

| Method | Median ns | Range ns | Wrong decisions / 8,192 | Maximum endpoint error |
|---|---:|---:|---:|---:|
| Direct integer comparison in C | 1.482 | 1.463–4.339 | 0 | Decision only |
| Closed form in C | 2.894 | 2.878–3.266 | 0 | 1.77 × 10⁻¹⁵ |
| Compiled Lean natural numbers | 15.922 | 15.686–18.509 | 0 | Decision only |
| RK4 in C, 1 step | 14.477 | 14.368–17.131 | 4 | 0.460 |
| RK4 in C, 2 steps | 36.738 | 36.069–42.291 | 0 | 0.00151 |
| RK4 in C, 64 steps | 2,283.029 | 2,280.353–2,312.023 | 0 | 5.79 × 10⁻⁹ |

The first tested integration grid to agree on every decision needed two steps. The first tested grid below 10⁻⁸ maximum absolute endpoint error needed 64. Comparing a bit with a high-precision endpoint would overstate the gain. The Lean rule was **2.31 times as fast** as two steps and about **10.7 times slower** than the same integer comparison in C. All methods received the worst schedule directly. No implementation had to discover it at query time.

Three fresh checks of the three Lean files with dependencies built took 16.43, 15.80 and 15.12 seconds in total per pass. We summed separate `lake env lean` invocations, including startup and imports. These timings exclude discovery, earlier failed proofs, compilation for deployment and package installation. On a few thousand queries alone, the saving against integration cannot pay for even one check. The independent value is the guarantee over the entire family.

The first native timer was invalid. Generated C placed both clock reads before the pure computation. We stopped it, introduced observable reads and writes around the work and added a generated-code check. The Lean timing includes that fixed batch overhead. An initial standalone build also needed the natural number notation from the proof file. Both corrections are visible against the [original driver](https://github.com/nowen4350/research_lab/blob/f93d0a4/research/trade-stop/clearing_bench.lean.in). Native compilers, the benchmark driver and floating-point arithmetic remain outside the proof.

As separate checks, 729 finite schedules reproduced the bounds and inverse construction. We checked price responses in 420 small markets and cross-checked the weighted optimum against PySAT RC2 in 440 markets with 1–9, 32 or 96 rival options. For each size we used 40 deterministic parameter settings. The default run was stopped before completion. Enabling detection of mutually exclusive literals completed the same test. This is an agreement check. We have no matched speed comparison with MaxSAT. [Berg and colleagues](https://www.bartbogaerts.eu/articles/2023/006-CADE-RC2/CertifiedCoreGuidedMaxSAT.pdf#page=1) show how to certify general solver results through proof logging.

## Relation to other work

[Immler](https://link.springer.com/article/10.1007/s10817-017-9448-y) formalized rigorous numerical integration for a much harder system. [LLM2Cert, Table 2](https://arxiv.org/pdf/2610.30524#page=8) reports 81 of 105 dynamical-system tasks verified using combined backends. Our outcome is a single constructed allocation and price system tied to a solvable storage law. We have no estimate of how often AI will find such a reduction. On 29 December 2026 the [search record](clearing-search.json) logged 13 local PubMed and arXiv abstract queries, 23 distinct returned identifiers and six empty searches. Targeted web searches found the [four archived readings](clearing-readings.json). The review is selective.

## Reproduction

Run `just verify-clearing` from Git, then `just verify-proofs` with the pinned Lean project. The [release](../../releases/clearing-v1.json) supports `just replay clearing-v1 clearing-data` for four source PDFs, the proof timing receipt and the comparison using python-sat 1.9.dev28. The [audit](clearing.py) regenerates decisions and numerical errors. The [tests](test_clearing.py) exercise the mechanism. With the compiler toolchain on PATH, run `python3 research/trade-stop/clearing_bench.py /tmp/fresh-clearing.json` with an unused output path. The [driver](clearing_bench.py) compiles [C](clearing_bench.c) and [Lean](clearing_bench.lean.in) separately. Timing measurements will vary. See the [claim graph](../../frontier/lineage/clearing.json).

## Scope and review

Internal exploratory research. AI generated the models, proofs, software and prose. No external peer review or commercial data entered the study. The exercise assumes observed preferences at fixed prices, full access to tools and zero resale. No firm supplied these preferences. For a real procurement case collect both the losing alternatives and the delivery calendar. Check if the repair shop can buy more than one item, if tools are complementary and if the marginal loss actually rises with stock. A different answer can invalidate the economic conclusion while leaving the mathematical identities intact.
