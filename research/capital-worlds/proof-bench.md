# Can a proof replace a converter simulation?

**Yes for one design decision.** In an ideal inverting buck–boost converter delivering −12 V, we can decide whether every modeled operating point stays within 120 mV of peak-to-peak capacitive ripple. Lean proves the exact cutoff. The difficult input turns out to be the value of the capacitor already on the schematic.

At 500 kHz the cutoff is **12 µF effective**. A 22 µF nameplate looks sufficient. The specified part's typical curve gives about **5.2 µF** at 12 V. The reference board uses three of them. Accounting for bias moves the predicted swing from 18 to 76 mV. I read about 78 mV from the manufacturer's scope image. The timing shortcut discussed below cannot explain this large difference at full load.

[Results](buck-results.json) · [Evidence and search log](buck-inputs.json) · [Lean application](../../proofs/Studies/BuckBoost.lean) · [Replay](#replay) · [Dependencies](../../frontier/lineage/proof-bench.json)

## A check on a real board

**Revision caveat.** A [later layout audit](pad-loop.md#which-voltage-was-tested) found 53.6 kΩ for R3 in the native file, standalone schematic and parts list versus 143 kΩ in the revised guide. Those values imply roughly −5 V and −12 V respectively. Switch timing favors the latter in the stated input range. The fitted resistor and DC output were not independently observed. Treat the bias comparison below as conditional on the revised −12 V circuit.

Texas Instruments' [TIDA-050053, Table 1-1 and Fig. 2-3](https://www.ti.com/lit/ug/tidue82a/tidue82a.pdf#page=4) specifies 8–16 V in, −12 V out, up to 1.2 A and 1% ripple. I interpret that last figure as 120 mV peak-to-peak. The inductor is 12 µH. The [parts list, variant 001](https://www.ti.com/lit/df/tidm956/tidm956.pdf#page=1) identifies C2–C4 as TDK C3216X5R1V226M160AC, 22 µF each, and C5 as 0.1 µF. I leave C5 nominal in both comparisons.

The [TDK sheet, p. 2](https://taoic.oss-cn-hangzhou.aliyuncs.com/7848/product/XTLDZ_1646306832000.pdf#page=2) shows how much less charge this ceramic stores for a small further voltage change once it has 12 V across it. Reading the curve at 12 V gives 5.23 µF per part. This is a typical reference, with no guaranteed floor for this board, temperature, lot or switching waveform.

[TI Fig. 3-5](https://www.ti.com/lit/ug/tidue82a/tidue82a.pdf#page=6) specifies 1.2 A and shows about half the period high. The caption leaves input voltage unspecified. For comparison I used the table's nominal 12 V input and rounded the displayed frequency to 500 kHz. I saw the image before comparing models. This is a retrospective check with one screenshot. No prototype was built.

| Comparison at 1.2 A | Bank | Calculated swing | Trace median minus calculation |
|---|---:|---:|---:|
| Parts list | 66.1 µF | 18.15 mV | 60.34 mV |
| Same parts under bias | 15.78 µF | 76.04 mV | 2.46 mV |
| Digitized trace, nine cycles | — | 78.49 mV measured from image | — |

There is a second way to check the explanation. During the high switch interval the bank supplies the load. If the load and ESR drop are constant there, the interior slope gives C ≈ I Δt / |ΔV|. Using the middle 60% of those intervals gives 16.36 µF on the time grid or 17.22 µF using the frequency readout. This uses the same image. It avoids relying on the switching spikes to infer capacitance. Agreement supports bias as a substantial explanation. Other currents and measurement effects remain possible. The 2.46 mV difference does **not** estimate a noise floor.

## The design decision

Use an ideal two-interval periodic model, positive inductor current, constant input and load, exact regulation of the mean output magnitude, linear ramps, negligible drops and constant effective L and C over a cycle. Hold the output voltage fixed when calculating the inductor slopes. Evaluate the resulting capacitor excursion afterward. This is a small-ripple approximation to the coupled system.

The study sets load to **0.4–1.2 A** and L f ≥ 5, with L in µH and frequency f in MHz. The lower load bound and inductance condition are my choices. The input spans 8–16 V. For any fixed positive f and C satisfying those model conditions, [`Studies.BuckBoost.minimum_bank`](../../proofs/Studies/BuckBoost.lean) gives both directions.

> Capacitive ripple is at most 120 mV everywhere in this range if and only if f C ≥ 6.

The worst point is attainable at 8 V and 1.2 A. At 500 kHz the bank needs 12 µF. At an illustrative 450 kHz it needs 13.33… µF. The 12 µH nominal part satisfies the product condition at either frequency. Actual inductance under current must be checked. [`envelope` and `corners`](../../proofs/Studies/BuckBoost.lean) also bound inductor current between 1/70 A and 3.48 A across the family. The extremes occur at different inputs and loads with L f = 5. The lower end leaves only 14 mA before a change in conduction regime. A chip's output rating in buck service cannot be substituted for its switching current limit.

What if the board needs some of the 120 mV for other effects? If their combined voltage difference between any two instants is bounded by E mV, [`span_sum`](../../proofs/ResearchLab/Ramp.lean) makes it sufficient to leave them E. This sum allows the peaks to align. It needs no statistical independence. Once the extra term enters, the rule can be conservative.

| At 450 kHz | Required bank | Number of 22 µF parts by label | By typical curve at 12 V |
|---|---:|---:|---:|
| Purely capacitive | 13.33… µF | 1 | 3 |
| Reserve 40 mV | 20 µF | 1 | 4 |

Counts include a separate 0.1 µF bypass and round up. The 40 mV allowance is a stress test. With three parts the typical curve gives 101.38 mV of worst modeled ripple at 450 kHz, leaving 18.62 mV. The table tests only this one criterion. A change in the bank could change loop stability, startup and the operating mode. It would require fresh qualification.

## The peak between switch edges

[TI SLVA721A, pp. 3–5](https://www.ti.com/lit/an/slva721a/slva721a.pdf#page=5) gives the balances, current ripple and an estimate of the output swing. Set losses and ESR to zero. Let u be input voltage in volts, g the fraction of a period delivering inductor current to the output, i the load in amperes and m mean inductor current. Then

- (1 − g) u = 12 g, so g runs from 2/5 to 4/7.
- g m = i. The peak and valley are m ± b g with b = 6 / (L f).
- Write B = i (1 − g), X = b g². For progress s from 0 to 1 through the delivery interval, the rise in capacitor voltage magnitude above the trough is **[B s + X s (1 − s)] / (f C)** volts.

The last expression integrates a straight current ramp minus load. The bracket has units of amperes, or charge times frequency. It is nonnegative. During the rest of the cycle the capacitor discharges monotonically back to the trough. The proof takes the ramp and conservation equations as premises. It does not derive a switched ODE from a layout.

Reading only at the end gives B / (f C). If X ≤ B, the inductor supplies at least the load until the end and this is the true maximum. If X > B, the inductor can still carry positive current after it stops fully supplying the load. The capacitor starts discharging early. Completing the square gives the maximum at s = (B + X) / (2 X).

**A false pass.** Consider a hypothetical **3 µF** bank, 16 V input, 0.4 A, 12 µH and 500 kHz. The valley is 0.129 A. The endpoint gives 114.29 mV, below 120. Peak-to-peak ripple is **126.56 mV**, reached 61/80 of the way through delivery. [`false_pass`](../../proofs/Studies/BuckBoost.lean) checks this exact point. The 3 µF example is distinct from TI's parts. It tests one operating point and would also fail the full-range cutoff.

**Why the global cutoff survives.** The whole box gives B ≤ 0.72 A and X ≤ 96/245 A. For any s in [0,1], the bracket is at most 0.72 s + 0.72 (1 − s) = 0.72. At low input and full load it equals 0.72 at the end. Divide by 0.12 V for the product cutoff. An approximation can get the worst-case design decision right while misclassifying an individual operating point.

The [shared proofs](../../proofs/ResearchLab/Ramp.lean) map the voltage interval (`fraction_bounds`), reduce the peak-current test to two endpoints (`peak_limit`), translate current balance (`from_balance`), bound the charge (`charge_bounds`) and locate both maxima (`end_peak`, `early_peak`). The [axiom check](../../proofs/CheckBuckBoost.lean) lists the results. The proof ranges over real values. The [independent arithmetic tests](test_buck_boost.py) integrate the positive current as a trapezoid or triangle in 486 cases.

## An independent comparison

[Lucanu et al., 2025, Eqs. 37–46](https://mdpi-res.com/d_attachment/electronics/electronics-14-02406/article_deploy/electronics-14-02406.pdf#page=9) already derive the early peak near the boundary between continuous and discontinuous conduction. Substituting K = 2 L f / R = i / b into their Eq. 39 gives the same interior maximum for R = 12 / i. Our contribution here is the checked decision over a continuous family, a failing example and the link to a part and trace.

We can also reuse the same ramp after current reaches zero and stays there for part of the cycle. Now h denotes just the delivery interval as a fraction of the period. Zero valley gives b h² = i, so X = i and B = i (1 − h). [`zero_valley`](../../proofs/Studies/BuckBoost.lean) gives the maximum i (1 − h/2)². At fixed output and load, h = √(2 L f / R). The expression loses its dependence on duty **if input changes to maintain that output**.

Using their [Table 5 and adjacent prose](https://mdpi-res.com/d_attachment/electronics/electronics-14-02406/article_deploy/electronics-14-02406.pdf#page=13), take 10 V output, 5 Ω, 2 µH, 370 µF and 100 kHz. Table 5's row says Buck despite the caption and prose naming both other topologies. Check against the buck–boost results in [Table 7](https://mdpi-res.com/d_attachment/electronics/electronics-14-02406/article_deploy/electronics-14-02406.pdf#page=16). For duty 30, 40, 50 and 60%, h ≈ 0.283 leaves a zero-current interval in all four cases. The calculation gives 39.846 mV throughout. The paper reports 40, 40, 40 and 41 mV measured. These measurements test a different regime and do not directly test the 3 µF example.

## What an automated search can use

An AI can propose a bank, look up a bias curve and run one inequality per candidate. Lean checks the reusable reasoning. A candidate can fail with an explicit witness or lack the evidence needed to enter the model. A typical curve alone leaves the latter problem unresolved. The [previous RF and robotics study](overnight.md) asked what a measurement buys. Here one part lookup changes the number of components the search would accept.

- [Zhang and Pong, November 2026](https://arxiv.org/pdf/2611.31159#page=1) formalize an ideal RC filter in Lean. [Marom and Buehler](https://arxiv.org/pdf/2611.41809#page=1) describe a materials search using Lean checks before finite-element tests.
- [Braun, December 2026](https://arxiv.org/pdf/2612.08936#page=1) uses proof checking as feedback for search and training. The machine can score logical validity directly. Physical adequacy needs an external test.
- [Doll and Shames](https://arxiv.org/pdf/2607.19727#page=1) formalize stability and small-gain results. For robotics, a counterpart would certify a region a controller stays inside given bounded sensor and actuator errors. A new payload, slip or delay can invalidate those bounds. These are preprints. No controller or robot was certified here.

**What to measure next.** Establish the minimum small-signal capacitance at 12 V across lots, temperature and operating frequency. At 8 V and 1.2 A measure the switching period, inductor current and ripple across the output bank together. Look for a change of mode at 16 V and 0.4 A. The [TPS62933 data sheet, pp. 18–20](https://www.ti.com/lit/ds/symlink/tps62933.pdf#page=18) allows light-load pulse frequency modulation. Verify the actual mode before scoring a cycle. Compare two probe arrangements at matched bandwidth following [TI's measurement note](https://www.ti.com/lit/ta/ssztb25/ssztb25.pdf#page=2). If measured capacitance stays near 66 µF while the central discharge slope persists, revisit the current paths and probe model.

Switching ripple is a repeating waveform. A background-noise claim would also need a frequency band, measurement point, source spectra, coupling paths and bounds on correlations or joint excursions. Trace geometry can constrain some of those quantities. This proof covers no PCB layout, EMI, stochastic noise, transient regulation or startup.

## Reading the figures

The [script](buck_boost.py) reads both embedded images from the hashed PDFs. These are exploratory readings. Thresholds and exclusions were chosen after inspecting the figures.

1. TDK p. 2, object I13, 550 × 290. Map columns 50–540 to 0–35 V and rows 10–230 to 25–0 µF. The center of the red curve at column 218 is row 184. Moving one column either way and allowing another pixel vertically gives 5.11–5.45 µF. Counts in the table survive this reading variation. Manufacturing variation is a separate uncertainty.
2. TI p. 6, object I2, 1000 × 676. Use the 50 mV/div and 2 µs/div legends. Ten divisions span about 637 pixels vertically and 978 horizontally. Starting at column 110 avoids the channel label. Use the median colored pixel in each column. Bound nine cycles by ten rising magenta switch edges. The cyan centerline span ranges from 75.75 to 82.42 mV at color contrast 45. Median spans at thresholds 25, 45, 65 and 95 range from 77.32 to 80.46 mV.
3. The time grid implies 518.4 kHz over this window while the display reads 498.907 kHz. We retain both. Combining either clock, the four masks and trimming 10%, 20% or 30% at each end of the high interval gives median slope estimates of 15.53–19.89 µF. These ranges describe extraction choices. Nine cycles of one display do not establish a population interval or the instrument's true peak readings.

## Replay

The [frozen release](../../releases/proof-bench-v1.json) pins the tested source tree and 11 input hashes. Run `just replay proof-bench-v1 proof-bench` for the frozen arithmetic or `just replay proof-bench-v1 proof-bench-data` to repeat the extraction from the content archive.

Run `just verify-proof-bench` first. It uses the [committed readings](buck-results.json) and exercises the two charge regimes and the parts decision. Run `just verify-proofs` for the separate Lean build. To re-extract the figures, provision Pillow 13.0.0 in the uv cache and the eleven PDFs in `.local/proof-bench/v1/`, then run `just verify-proof-bench-data .local`. All three checks run offline with warm tool caches.

The [input ledger](buck-inputs.json) records digests, locators, axis readings, 17 local search queries, snapshots, hit counts and screened identifiers. The search covered titles and abstracts in PubMed and arXiv, all years, newest four titles at most per query. The returned converter paper concerns a positive-output topology. Web searches supplied the missing power-electronics article and manufacturer documents. The TDK archive uses a mirrored Chinese sheet because direct retrieval failed. Compare the [manufacturer's characterization sheet](https://product.tdk.com/en/system/files/dam/doc/product/capacitor/ceramic/mlcc/charasheet/c3216x5r1v226m160ac.pdf).
