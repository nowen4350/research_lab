# The losing bid that set every winner’s bill

*Research Lab · 29 December 2026 · Methods paper 4 · Version 1.0*

## Abstract

Six laboratories compete for seven consecutive slots on a shared earthquake simulator. In this worked example one losing bidder raises its offer from 1 to 9. The schedule stays fixed, the accepted bids still total 30, and the operator’s receipts rise from **3 to 27**. We prove the effect for chains of any even length. For arbitrary bids on a path, Lean checks an executable rule for the schedule, every invoice and the incentive to bid truthfully. On eight constructed 128-bid auctions, the median time per settlement was 7.77 µs in compiled Lean, 1,687 µs for a single linear program and 0.48 µs for a direct C implementation. The example shows when a proof can replace repeated optimization. A single additional conflict can invalidate the schedule.

## Seven slots on one shake table

A shake table moves a physical specimen to mimic an earthquake. A team that has installed a test rig may need the next slot as well. Suppose each lab needs its stated pair together, or neither. Every lab sends one sealed bid in whole credits. Everyone knows the requests, conflicts and pricing rule before bidding. No bidder sees another’s report before committing. The operator sees the bids, awards nonoverlapping requests with the largest sum, then sends the bills.

| Lab | Slots | Bid | Wins | Bill at F = 1 | Bill at F = 9 |
|---|---|---:|---|---:|---:|
| A | 1–2 | 10 | Yes | 1 | 9 |
| B | 2–3 | 10 | No | 0 | 0 |
| C | 3–4 | 10 | Yes | 1 | 9 |
| D | 4–5 | 10 | No | 0 | 0 |
| E | 5–6 | 10 | Yes | 1 | 9 |
| F | 6–7 | 1 → 9 | No | 0 | 0 |

These are invented bids. The exact rule is a sealed Vickrey–Clarke–Groves auction with Clarke pivot payments. Each winner pays the value it displaced for everyone else. Losing bidders pay zero. The bids measure reported value. Receipts are transfers to the operator.

## Check the first invoice by hand

With A present, the operator books A, C and E. The other winners contribute 20. Now cross out A’s request, leaving the slots intact. The operator can shift all three bookings one slot to the right and serve B, D and F instead. Those bids total 21 or 29, depending on F. Subtract 20. **A pays 1 or 9.** F never competes directly for A’s slots.

The same calculation works for C and E. In each case B, D and F are a feasible replacement. No remaining schedule can fit three bids of 10. The [independent check](sealed.py) examined all 64 subsets in each auction. There were 21 feasible subsets and exactly one maximizer in each. The operator would miss a price change of 24 by retaining only the winners.

### Why the effect reaches any distance

Take 2m requests, m positive. All bids equal b except the last, z, with 0 ≤ z < b. Group requests into consecutive pairs. Each pair shares a slot, so total accepted value cannot exceed mb. The odd requests attain that bound. Reaching it requires choosing the penultimate request over the last, which forces the previous odd request and so on.

Without any one odd winner, taking all even requests achieves (m − 1)b + z. Any schedule avoiding the last bid and missing an odd winner can have at most m − 1 winners. The remaining winners originally contributed (m − 1)b. Every winner therefore pays z and **receipts equal mz**. The [Lean application](../../proofs/Studies/Sealed.lean) proves the complete list of winners and bills and their sum in `cascade` and `revenue`.

### What an optimal schedule leaves out

Assign a price of 10 to slots 2, 4 and 6, and zero to every other slot. Every request is covered by these prices, and the slot prices total 30. This is a matching upper bound for both auctions, even for fractional allocations. The same optimal schedule and the same valid LP dual certificate are compatible with two very different invoices. The missing information is how the best alternative changes when a winner is absent.

## Two passes instead of repeated auctions

On this path, accepting a bid removes just its immediate neighbors. The best total for a segment equals the larger of skipping its first request and taking it plus the best total after the next request. Subtract the value of skipping. What remains is the extra value of having the first request available.

**New extra value = max(0, bid − previous extra value).**

Start at zero beyond the right edge. Sweep left, saving the extra value of the suffix strictly after each bidder. Sweep right, tracking the analogous extra value to the left. The sum of those two neighboring values is the bidder’s threshold. It depends only on other reports. In the second pass, skip if the previous request won. Otherwise accept when the bid strictly exceeds the saved right value. This rule resolves ties consistently across the schedule. Bill a winner its threshold.

For F = 9 the right values saved at A through F are 9, 1, 9, 1, 9, 0. At C the left value is zero. C therefore pays 9. If everyone at a threshold could independently claim a slot, two equal overlapping requests could both win. The previous-winner flag prevents that mistake.

The [Lean library](../../proofs/ResearchLab/Economics/SlotAuction.lean) defines feasibility independently of the program. `optimal` proves the output is feasible and bounds every other feasible total. `cut` expresses the increase in optimum from including a report. `threshold` verifies the two passes at each position. Here is the invoice theorem as stated in Lean. A zero bid in the middle keeps the two neighboring requests separated.

```lean
theorem pivot (xs rs : List Nat) (b : Nat) :
    ∃ (win : Bool) (fee : Nat),
      (settle (xs ++ b :: rs))[xs.length]? = some (win, fee) ∧
      fee + value (xs ++ b :: rs) = value (xs ++ 0 :: rs) + (if win then b else 0)
```

The rule takes a linear number of arithmetic operations and linear storage. Integer width, list allocation and the recursive call stack matter in deployment. The mathematical theorem covers every finite length. The timed executable only ran up to 128 bids.

## What the game assumes

Given a fixed pair, a lab values winning at its private value and losing at zero, less any payment. There are no budgets, spillovers or side deals. Below the threshold the lab prefers losing. Above it the lab prefers winning. At equality it is indifferent. The theorem `truthful` proves that reporting the true whole-credit value is weakly best against any fixed reports by the others. It makes no prediction that bidders will actually do so.

**An incentive to coordinate.** Suppose F’s true value is 9. F can report 1 and still lose. A then saves 8. If A transfers 1 to F, both are better off, by 7 and 1 respectively. The formal `coalition` example checks the same mechanism with four bidders and reports 8 and 2. Separate ownership and the ability to make side payments matter even if the recorded schedule is perfect.

**A missing conflict.** Suppose A and C also require the same exclusive equipment reservation. Add just this conflict. The old allocation becomes infeasible. Enumeration gives optimal totals of 21 and 29. The two-pass rule still returns 30 if it never sees the constraint. A general solver can accept the extra edge. A real deployment should first check the request and exclusion records against the path assumption.

## From a real facility to a testable model

[Kim and Elgamal, slide 11](https://ucsd.designsafe-ci.org/media/filer_public/28/bb/28bb89dc-937a-4b57-a002-d617898c0414/elgamal___kim_-_large_scale_geotechnical_testing.pdf#page=11) report ten weeks on UC San Diego’s table for a tunnel project, including six weeks from placing the container base to the first test. We use the reported durations. The dates on the slide span inconsistent years. The slide supports costly setup and does not document auction use.

[Takeuchi and colleagues, pp. 6–9](https://yanchen.people.si.umich.edu/papers/NEES_2007_07_25.pdf#page=6) studied scheduling for shared earthquake engineering facilities. They describe contiguous reservations and a package auction that recomputes the best schedule without each winning bidder. Their worked example has three bidders with two possible packages each. Enumerating 27 combinations, including abstentions, reproduces their winning bids of 100 and 150 and invoices of 80 and 100. The accepted bids total 250, but the operator collects 180. These are example figures. A menu of alternatives per bidder lies outside our single-pair theorem.

## The timing test

The [protocol](sealed-protocol.md) preceded timing. Each size has eight lists. Four use uniform or alternating bids or a single lower final bid. Four draw integers from 1 to 10 with a fixed seed. Each method returns an allocation and every invoice. The primary endpoint is the median of seven batch averages in microseconds per complete 128-bid auction. Smaller is faster. The last column gives the full range at 128. These are machine timings over fixed inputs, without statistical claims about other markets.

| Method | 8 bids | 32 bids | 128 bids | 128 range |
|---|---:|---:|---:|---:|
| Two passes in C | 0.026 | 0.112 | 0.484 | 0.459–0.563 |
| Two passes in compiled Lean | 0.543 | 2.140 | 7.773 | 7.735–9.429 |
| Two passes in Python | 5.15 | 13.70 | 47.62 | 46.95–55.71 |
| One path-specific LP | 134.9 | 414.9 | 1,687 | 1,643–1,931 |
| LP with winner removals | 465.1 | 2,361 | 18,512 | 18,231–19,766 |
| Weighted MaxSAT with removals | 2,129 | 16,127 | 202,788 | 196,235–204,304 |

[Full results](sealed-results.json) include the raw batch times. At 128 bids the Lean timing range does not overlap any comparator’s range. The direct C program was about **16 times faster** than compiled Lean. The strongest LP took about **217 times as long** as compiled Lean. These differences reflect both the algorithm and the implementation.

[RC2](https://pysathq.github.io/docs/html/api/examples/rc2.html) uses a SAT solver to maximize weighted soft clauses, one per bid, with hard clauses forbidding neighbors from both winning. Plain SAT would answer feasibility alone. The ordinary HiGHS LP bounds each choice between zero and one and each adjacent sum by one. Both rerun without each winner. The LP retains the model and simplex basis. RC2 rebuilds the weighted formula and solver on each call. This costs time and is only one MaxSAT implementation.

The strongest LP gets the same path structure as Lean. It minimizes the sum of all prefix and suffix totals, requiring each to dominate both the skip and take alternatives. The recurrence attains all lower bounds simultaneously. One solve therefore supplies every total needed for backtracking and invoices. In a separate exploratory test, the solver’s own clock recorded a median **1,330 µs** per 128-bid auction for this LP. Python interface costs explain only part of the gap.

## What the timings include

One CPU on a Ryzen 7 4700U hosted the benchmark. Other lab checks were running on the machine. Inputs were resident. Timings include constructing outputs and totaling receipts. They exclude startup, data loading, compilation and proof checking. We warmed the methods, shuffled their order each round and repeated fast batches to target at least five milliseconds. The [driver](sealed_bench.py) compiles the marked Lean definitions and checks the emitted C timer boundaries.

Three checks of the core Lean file took 3.33, 3.27 and 3.27 seconds, excluding discovery and deployment. Even at the measured 128-bid advantage over the single LP, recovering just one 3.27-second check takes roughly 1,950 auctions. For occasional use, the benefit is a reusable guarantee. Running a proof search for each auction was never timed.

The first run stopped at 32 bids. A warm LP chose different tied winners. The original checksum included the number of winners, which varied even when both schedules earned 91. I changed all timing checks to sum invoices. Receipts equal welfare minus the sum of each bidder’s gain from participation, invariant across efficient tied schedules. A total alone cannot validate invoices. Outside timing we separately checked feasibility, welfare and individual gains by excluding each bidder. The receipt stores one full output per method and auction. The timed loops retain totals only.

## Relation to earlier work

Our [inventory paper](clearing.md#a-losing-bid-changes-the-outcome) showed that a losing bid could change whether common prices existed. Here the question is who pays for displacement. [Roughgarden, lecture 7, p. 2](https://theory.stanford.edu/~tim/f13/l/l7.pdf#page=2) explains VCG. [Caminati et al.](https://arxiv.org/abs/1308.1779) already formalized combinatorial auctions and extracted executable code in Isabelle.

[Kim’s path example](https://www.cs.cornell.edu/courses/cs4820/2024sp/notes/08_WIS-reading.pdf#page=1) gives the independent-set problem. [Sanghavi et al., p. 4825](https://willsky.lids.mit.edu/publ_pdfs/196_pub_IEEE.pdf#page=4) develop related message updates. [Hershberger and Suri](https://www.eecs.harvard.edu/cs286r/courses/spring02/papers/vickrey.pdf#page=1) connect Vickrey prices to removing edges. A scheduling graph with skip arcs of length zero and acceptance arcs of length minus the bid is acyclic. [Lee and Lu, Theorem 1.2](https://www.csie.ntu.edu.tw/~hil/paper/sidma14.pdf#page=2) already give a linear-time replacement-path result for such graphs. We claim neither the first verified auction nor a new asymptotic bound. The contribution here is an executable proof connecting the pricing rule to a distant losing bid, with matched settlement tests.

## Reproduction

Run `just verify-sealed` and `just verify-proofs`. The [tests](test_sealed.py) include all 5,461 lists of length zero through six with bids 0–3. They also check 25,488 individual reports for lengths one through five against truthful utility. The [replay](sealed.py) verifies the examples and timing summaries. See the [solver implementations](sealed_market.py), [native Lean driver](sealed_driver.lean.in), [C control](sealed_path.c) and [solver clock test](sealed_clock.py).

With the private archive use `just replay sealed-v1 sealed-data`. The [release](../../releases/sealed-v1.json) pins eight PDFs and two timing files. It checks [16 passages](sealed-readings.json), 144 saved schedules and 72 new solver settlements. For fresh timings on Linux use the Python environment in `verify-sealed-data` and run `sealed_bench.py` and `sealed_clock.py` from this folder’s paths, each with a new output filename. Timings vary. The [search log](sealed-search.json) records twelve local abstract queries in PubMed and arXiv. Nine returned nothing. Targeted web searches supplied the earlier work. Coverage is selective.

## Scope and review

This is an internal, AI-assisted methods paper. A second agent proposed the facility and six-bid example. We checked the cited documents and reconstructed the examples separately. There has been no external review. The [claim graph](../../frontier/lineage/sealed.json) separates the model, theorem, measurements and institutional analogy. The next useful evidence is a complete anonymized booking round including rejected alternatives, resource conflicts and common ownership. Count how often the true conflicts form paths before using the speed result to choose software.
