# A buck–boost board that passes the ripple test can miss its next switching cycle

*Research Lab · 29 December 2026 · Methods paper 3 · Version 1.0*

## Abstract

Can an optimizer choose a complete assembly and show that no permitted alternative uses fewer output capacitors or moves a ground via less? On a derivative of Texas Instruments’ TIDA-050053 inverting supply we compare 64 assembly choices and continuously variable via position. A faster clock and two capacitors satisfy a 100 mV capacitive ripple budget under the assumed effective capacitance. Keeping the original 12 µH inductor permits **2.9056 A at the current valley**, above a 2.9 A controller limit in the test envelope. A 6.8 µH alternative passes the combined screen. Lean proves the capacitor count and the shortest via move jointly, including a universal operating bound. We generated an editable schematic and layout and matched all 86 pad connections. The two-capacitor result fails at 3.9 µF effective per device. No board has been built or qualified.

## What we optimized

Our [first converter study](proof-bench.md#the-design-decision) derived a ripple threshold for an ideal −12 V output. Our [layout study](pad-loop.md#two-returns-on-one-board) distinguished system ground from the controller reference and tested a local copper change. This experiment asks whether a component and routing choice can satisfy several constraints at once. The two earlier papers and this one share manufacturer data.

We start with the [TI reference design](https://www.ti.com/tool/TIDA-050053), a synchronous buck controller used in an inverting buck–boost topology. We keep both copper layers, outline, locations of the terminals and components, regulator, support circuits, 17 nets and the number of vias. We allow a reroute of two traces and a single ground via. KiCad regenerates the pours. Placement optimization over all possible board designs is outside the search.

| Decision | Permitted alternatives | Selected for the drawing |
|---|---|---|
| Feedback R3 | 53.6 or 143 kΩ | 143 kΩ |
| RT setting | JP1 open or bridged to controller reference via R6 | Bridged, 1.2 MHz nominal |
| L1 | 744770112 or 7447709006 | 6.8 µH, 7447709006 |
| C2, C3, C4 | Each omitted or populated independently | C2 and C3 fitted, C4 omitted |
| Ground via near L1 | Any center outside an open square of side 524 mil | 63 mil toward decreasing native y |

For each of 2 × 2 × 2 × 8 assemblies we require a nominal divider check, a continuous electrical screen and a via exclusion. We minimize two costs simultaneously, the count of bulk output capacitors and the squared displacement of the original via. All admitted outcomes have at least two such capacitors and at least 63 mil displacement. The same candidate attains both lower bounds. Three placements of two capacitors tie electrically because our screen ignores location-dependent parasitics. We retained C2 and C3, the two closest to the inductor in the native row. This tie-break has no proven noise advantage.

## Reconciling the hardware

The [guide, revision A, pp. 4 and 8](https://www.ti.com/lit/ug/tidue82a/tidue82a.pdf#page=4) and [parts list, pp. 1–2](https://www.ti.com/lit/df/tidm956/tidm956.pdf#page=1) differ. We handled the mismatches before accepting a candidate.

- The CAD and BOM have R3 = 53.6 kΩ. It would set about −5.01 V with the other resistors present. The revised guide uses 143 kΩ, implying about −12.02 V. The physical revision in the old measurement is unknown.
- CAD metadata describe C11 as 10 pF. Both the guide and BOM show 47 pF. We chose 47 pF. A changed inductor and capacitor bank require a fresh loop measurement.
- The parts list prints a 6.65 by 6.45 mm package description for L1. The native pattern is WE-PD_1280. The two copper lands are 5.4 by 2.9 mm with 7 mm between them. Both [original](https://www.we-online.com/components/products/datasheet/744770112.pdf#page=1) and [replacement](https://www.we-online.com/components/products/datasheet/7447709006.pdf#page=1) drawings show this land pattern. The replacement has a 12 ± 0.5 mm square body and 10 mm maximum height versus 8 mm maximum originally. The inherited 3D body was removed. Check the enclosure independently.
- U1 pin 4 is −Vo. JP1 closes RT to **that local reference** through R6. Connecting −Vo directly to system ground would short the output. The drawing shows the two header pins and the assembly instruction specifies the shunt. C6 stays unpopulated.

The sheet retains the enable circuit, soft start, feedback and feed-forward network, input decoupling, bootstrap, output, clock, connectors and test points. The [layout builder](converter_layout.py) imports the original component values with overrides. The [schematic builder](converter_drawing.py) independently specifies the numbered pin connections. The footprint labels and supplier codes in the assembly export need purchasing review. The design is a research derivative with no claim to TI approval.

## Continuous operating envelope

Let u be input volts, v positive output magnitude, i output amperes, L effective µH, f MHz, C effective µF and g the fraction of the cycle delivering inductor current. The mean inductor current is m and the half swing is b g. We impose

**(1 − g)u = gv,     gm = i,     2bLf = v.**

These are ideal frozen-cycle balances in continuous conduction. Assume linear ramps, fixed voltage for the slope calculation and no switch losses. Let t range from 0 to 1 during delivery. The excursion above the trough times fC is

**Q(t) = i(1 − g)t + bg²t(1 − t).**

We use the [continuous charge lemma](../../proofs/ResearchLab/Ramp.lean) because the maximum may occur between switch edges. During the rest of the ideal cycle the capacitor discharges monotonically. Divide Q by fC to obtain volts. This approach presumes the controller actually achieves the required duty and timing.

| Quantity | Range or screen | Status |
|---|---|---|
| Input, load | 8–16 V and 0.4–1.2 A | TI range with lab lower load bound |
| Output magnitude | 11.4–12.6 V | Lab envelope of ±5% for a static check |
| Reference, resistors | 784–816 mV and ±1% | [TPS62933 specifications, p. 6](https://www.ti.com/lit/ds/symlink/tps62933.pdf#page=6) and parts list |
| Clock, JP1 open | 0.423–0.583 MHz | Center limits of 450–550 kHz multiplied by 0.94 and 1.06 |
| Clock, JP1 bridged | 0.940–1.431 MHz | Center limits of 1,000–1,350 kHz with the same factors |
| Effective inductance | 80–120% of the selected nominal | Stress assumption under load |
| Effective bulk capacitance | At least 4.1 µF each, zero credit for C5 | Stress assumption under bias |
| Capacitive ripple | ≤100 mV of 120 mV | Lab reserves 20 mV for all other contributions |
| Current | Valley above zero and below 2.9 A, peak ≤3.6 A | Minimum low-side limit and lab margin below 4.2 A high-side minimum |
| Timing and voltage | On ≥70 ns, off ≥140 ns, u + v ≤30 V | Electrical screens from [pp. 5–7](https://www.ti.com/lit/ds/symlink/tps62933.pdf#page=5) |

The [frequency spread, pp. 23–24](https://www.ti.com/lit/ds/symlink/tps62933.pdf#page=23) is typically ±6%. Treating it and the timing numbers as a design envelope is an assumption. Frequency foldback, thermal limits, startup and transients are outside it. The 6.8 µH tolerance is quoted at 1 kHz, far below the switching frequency. The earlier [typical 12 V bias reading](proof-bench.md#a-check-on-a-real-board) was about 5.23 µF on a nominal 22 µF part. Neither that reading nor our 4.1 µF stress value guarantees performance on a production lot.

For divider error we use v = ref × [1 + (R3 + R2)/R4] + error. The sum of R3 and R2 is nominally 143.0499 kΩ and R4 is 10.2 kΩ. The error allowance of ±22 mV would cover an assumed ±0.15 µA times the largest upper resistance with no additional tap load. `divider` proves inclusion in the wider output band. The computed endpoint values are 11.5395 and 12.5132 V. This checks a static feedback relationship, with loop regulation assumed.

## The rejected design

At 8 V in, a 12.5 V output magnitude, 1.2 A load, 12 µH and 1.2 MHz, g = 16/41 and mean current is 3.075 A. The valley is **2.90562 A**. The [low-side protection description, pp. 24–25](https://www.ti.com/lit/ds/symlink/tps62933.pdf#page=24) explains that the controller can extend conduction if the current does not fall below its limit by the next cycle. The specified minimum is 2.9 A, with 3.8 A typical. This counterexample eliminates the fixed-clock guarantee over the full parameter box. It cannot establish failure of an individual TI unit. It combines permissible extremes without estimating their joint occurrence.

Higher frequency cuts ripple and also reduces the current swing around a fixed mean. A smaller swing raises the valley. No choice of bank size changes that valley in this model. The alternative 6.8 µH part brings the valley down, at the cost of bringing light load closer to zero current.

## Optimality and reversal

The [Lean application](../../proofs/Studies/Converter.lean) proves `enough` for every operating point of the fast, smaller-inductor candidate and any bank with at least two devices. The central bound follows from vg² = ug(1 − g) ≤ 4 and Lf ≥ 5.1. Thus bg² ≤ 20/51 < 0.4, sufficient to keep the valley positive even at the lowest modeled load. Separately, vg ≥ 4.7 and Lf ≤ 11.7 keep the upper valley below the low-side screen. The peak, timing and voltage inequalities apply over the same continuous domain.

The worst charge numerator is 378/515, attained at u = 8, v = 12.6, i = 1.2 and t = 1. The upper bound also covers interior peaks. The necessity proof inserts this attainable point into the operating conditions. The [results](converter-results.json) show the consequences of changing the clock or the lower capacitance assumption.

| Clock | Bulk parts | Effective µF each | Worst capacitive swing | Fits 100 mV |
|---|---:|---:|---:|---|
| Slow | 3 | 4.1 | 141.07 mV | No |
| Fast | 1 | 4.1 | 190.45 mV | No |
| Fast | 2 | 4.1 | 95.22 mV | Yes |
| Fast | 3 | 4.1 | 63.48 mV | Yes |
| Fast | 2 | 3.9 | 100.11 mV | No |

At the minimum fast frequency the exact two-part cutoff is **3.904152 µF per part** rounded. Three capacitors are the appropriate comparison build if the two-part minimum cannot be established. The 20 mV reserve is a budget. A guarantee for the sum requires an actual bound on the other waveform contributions.

## Shortest via move

We interpreted the inductor drawing's request to keep vias clear of its body as a conservative square exclusion. The maximum replacement half-width is 6.25 mm. Adding the 0.3302 mm via radius and a lab margin of 0.0746 mm gives a center exclusion half-width of 6.6548 mm, or 262 mil. This leaves very little placement margin. Recheck tolerance and magnetic effects before using it.

In native coordinates relative to L1, the GND via starts at (159, −199) mil. The nearest horizontal boundary is 63 mil away, versus 103 mil to the nearer vertical boundary. Lean proves that every admissible via center has squared displacement at least 63² and equality forces (159, −262). The layout moves that via **1.6002 mm** and reroutes its two connecting segments. Rounding the exclusion up or adding a placement tolerance changes the optimum. This test addresses vias only. No field or trace-sensitivity guarantee follows.

The final [theorem](../../proofs/Studies/Converter.lean) combines the independent lower bounds. Here the three true bits mean revised divider, faster clock and 6.8 µH. The screen uses the ideal electrical family and the via constraint. KiCad checks the existence of a routed realization separately.

```lean
theorem optimal :
    Screen true true true 2 159 (-262) ∧
    ∀ rev fast small k x y, Screen rev fast small k x y →
      rev = true ∧ fast = true ∧ small = true ∧ 2 ≤ k ∧ 63^2 ≤ cost x y
```

## CAD and independent checks

The saved KiCad 10.0.9 rebuild imported 49 footprint records including two non-electrical marks. In the uncorrected conversion a refill left 10 open connections and 53 other errors. An earlier import gave 52 other errors. These were conversion results. They do not show that TI’s physical board had opens. The imported priority of the broad system ground displaced part of the chip return. We lowered the background pour priorities, restored 7 mil general and 8.5 mil pour clearance from the native rules, corrected courtyard center marks and moved the JP1 legend. We removed the inherited compliance marks and off-board plot labels. Refill changes copper geometry, so the earlier field results do not transfer.

| Saved artifact check | Result |
|---|---|
| Original pad records, imported and edited PCB, schematic XML | All 86 pin assignments agree across 17 nets |
| Assembly | 47 numbered positions, 45 fitted, C4 and C6 omitted |
| Vias | 95 centers, one moved, none inside the new square |
| Board check with refill and schematic parity | Zero errors, zero opens, zero mismatches |
| Remaining board warnings | 65 text height and 47 footprint library |
| Schematic check | Zero errors, 47 symbol and 47 footprint library warnings |

The schematic is a labeled connection drawing with embedded passive pin symbols. ERC therefore has limited ability to detect incorrect pin roles or drive direction. The program compares numbered nets directly. The libraries supplying the original vendor footprints are unavailable for reconciliation. A clean netlist cannot detect an incorrect supplier pinout shared by the design inputs. The assembly is **not cleared for fabrication or use**.

## Scope and review

This is an exploratory design exercise created with AI assistance. No external review, fabrication, electrical measurement or thermal test has taken place. The first screen missed the low-side limit. We added that criterion and the smaller inductor after inspecting the result. We used the same screen for all 64 choices. The optimality claim is specific to the stated costs, geometry, catalog and operating assumptions. It excludes efficiency, total cost, alternative controllers, compensation changes, thermal design, EMI and reliability. It gives no assurance that the new board is better than TI's measured design.

The most discriminating measurements are effective capacitance and inductance at bias and temperature, actual switch frequency and valley current at low input and full load, then minimum current at high input and light load. The independent 32-vertex calculation gives 2.8805 A at the highest valley and 25.8 mA at the lowest. Either margin could disappear with losses. Compare two and three populated sites under the same probe conditions and check loop gain, startup, shutdown, load steps, component temperatures and EMI. A qualified engineering review is needed before energizing a prototype.

## Sources and replay

On 29 December 2026 we ran [six local abstract searches](converter-search.json) across PubMed and arXiv, returning six distinct identifiers and four empty searches. [OmniLayout](https://arxiv.org/abs/2607.03261) benchmarks geometric placement. Our objective joins one continuous geometric choice to a design-specific electrical screen. The sources of the actual parameters are the [TI project and CAD](https://www.ti.com/tool/TIDA-050053), parts list, guide, regulator data sheet and two Würth drawings cited above. [Source checks](converter-readings.json) cover three PDFs and two manually transcribed drawing extracts. Direct archive requests for both Würth PDFs returned 403. The reviewed passages and dimensions are preserved, with no claim to original PDF byte identity.

Run `just verify-converter` for the [corner calculation](converter.py) and [tests](test_converter.py), then `just verify-proofs`. The [release](../../releases/converter-v1.json) supports `just replay converter-v1 converter-data` with the private archive, including the saved KiCad reports and netlist. This checks stored evidence. For a fresh design rebuild with KiCad 10.0.9 on PATH, run the following from the repository root with the private input restored and a new output directory.

```sh
python3 research/capital-worlds/converter_layout.py .local/kit-check .local/clearing/v1/layout/cad.zip
python3 research/capital-worlds/converter_drawing.py .local/kit-check
```

The second command updates the intermediate layout, links the schematic and regenerates the reports. KiCad generates new identifiers on import. Compare net assignments, component choices, via centers and errors. Review the [claim graph](../../frontier/lineage/converter.json) before transferring the result.
