# Which ground gets the switching current?

**Adding return copper can shift noise between circuits.** We extracted TI’s TIDA-050053 inverting converter layout and filled part of a gap under the switching node with an extension of the chip return. Across four 3D electrostatic models, coupling into the chip return grew **30–32%**, while coupling into system ground fell **2–4%**. The change in direct coupling to the feedback conductor was under 1%. These are computed capacitances. Actual noise voltage depends on where the current can go.

[Numbers](pad-results.json) · [Source ledger](pad-inputs.json) · [Geometry and solver](pad_field.py) · [Decision](pad_loop.py) · [Graph](../../frontier/lineage/pad-loop.json) · [Replay](#replay)

## Two returns on one board

[TI’s diagram, pp. 2–4](https://www.ti.com/lit/ug/tidue82a/tidue82a.pdf#page=2) puts the controller ground pin on the negative output, labeled −Vo. The source, inductor and output connector also use a separate system ground called GND. Confusing these returns would short the output in a physical design.

We read the [native layout](https://www.ti.com/lit/zip/TIDM959) from the [TI project](https://www.ti.com/tool/TIDA-050053). The 86 pads, 95 vias and 17 nets include two adjacent 100 nF capacitors, C9 and C13, identified in the [parts list](https://www.ti.com/lit/df/tidm956/tidm956.pdf#page=1).

| Pads | Net assignments in the CAD | Consequence |
|---|---|---|
| U1 pins 3, 4, 5, 8 | VIN, −Vo, SW, FB | Pin 4 is the local reference for the switch and feedback. |
| C13 | VIN to −Vo | Its return pad is about 1.67 mm from U1 pin 4. |
| C9 | VIN to GND | Its return pad is about 4.40 mm from pin 4 and belongs to another net. |
| L1 | SW to GND | The inductor connects the switching node to system ground. |

Distances are shortest projected pad-edge gaps using the footprint primitives. They do not measure current-path length. [TI’s application note](https://www.ti.com/lit/ta/ssztau6/ssztau6.pdf#page=2) describes why both loops in an inverting regulator carry switching current. The two capacitors have different jobs even when they have equal printed values.

## The geometry test

We used [KiCad’s description of Altium records](https://dev-docs.kicad.org/en/import-formats/altium/index.html) to interpret the native file. The reader checks the counts and record lengths, converts 1/10,000 mil units, and associates saved fill rings and holes with their parent polygons. It adds tracks, pads and vias separately. This reader targets the pinned design. It is not a general PCB importer.

We registered the [top and bottom PDF plots, pp. 3–4](https://www.ti.com/lit/pdf/TIDM958#page=3) using the centers of C7.1 and L1.2. Within a 20 mm square around the switch, all 189 selected original fill vertices have a corresponding plotted vertex within 0.01 mm. These comprise 18 switch, 10 feedback, 82 lower −Vo and 79 lower GND vertices. We compared original vertices before polygon unions since intersections create new vertices. The two exports can share design errors. Registration checks decoding, layer alignment and scale.

**Intervention.** Hold the upper copper and all component placements fixed. Extend the existing lower −Vo region over a rectangle x = 53.25–59.10 mm, y = 77.45–81.00 mm in CAD coordinates. It adds 17.65 mm² after accounting for overlap with existing copper and stays 3.03 mm from other modeled bottom nets. It intentionally changes a copper exclusion near L1. Its suitability for manufacturing and the inductor remains untested.

| Projection onto the lower layer | Published | Extended |
|---|---:|---:|
| All modeled top SW copper, 42.71 mm², over −Vo | 13.63 mm² (32%) | 31.28 mm² (73%) |
| SW fill alone, 33.76 mm², over −Vo | 11.94 mm² (35%) | 29.59 mm² (88%) |
| All modeled top SW copper over GND | 0 | 0 |

The nearest projected gap from top SW to bottom GND is just 0.216 mm. Fringing fields and nearby copper on the same layer allow nonzero coupling even with **zero** projected overlap. A parallel-plate rule based only on bottom overlap would miss those paths.

## From copper to charge

Give SW a unit voltage change and hold the other conductors at zero incremental voltage, following the [capacitance matrix definition](https://www.comsol.com/blogs/how-to-calculate-a-capacitance-matrix-in-comsol-multiphysics/). The conductors retain their separate identities. Each receives a charge proportional to its mutual capacitance to SW. At 1 V/ns, 1 pF corresponds to 1 mA of displacement current under this approximation.

| Finer mesh, 1,305,600 nodes | Published | Extended | Change |
|---|---:|---:|---:|
| Total SW capacitance | 2.072 pF | 2.501 pF | +20.7% |
| Into −Vo | 1.411 pF | 1.853 pF | +31.3% |
| Into GND | 0.447 pF | 0.436 pF | −2.5% |
| Into FB | 3.00 fF | 2.98 fF | −0.4% |

The total includes other neighbors. The tiny FB difference is sensitive to discretization and missing package geometry. It cannot establish that regulation improves.

The [model](pad_field.py) uses the CAD dielectric height of 1.41224 mm and relative permittivity 4.8, air above and below, zero-thickness equipotential surfaces, circular approximations for bores and rounded pads, and insulating outer faces. The graph uses weights ε times shared face area divided by spacing. A node straddling the dielectric interface gets two parallel half cells laterally. A conjugate-gradient solve enforces charge balance at free nodes. The solver checks a parallel-plate calibration, the maximum principle, global charge balance and the energy identity.

| Numerical comparison | Lateral pitch | Nodes per solve | Total | −Vo | GND | Tie ratio |
|---|---:|---:|---:|---:|---:|---:|
| Centered | 0.20 mm | 360,000 | +19.6% | +29.7% | −2.4% | 0.241 |
| Half-cell shift in x and y | 0.20 mm | 360,000 | +21.2% | +31.6% | −2.4% | 0.222 |
| Wider box and more air | 0.20 mm | 720,000 | +18.6% | +29.7% | −4.4% | 0.265 |
| Finer | 0.125 mm | 1,305,600 | +20.7% | +31.3% | −2.5% | 0.241 |

The ordinary window is centered at (54, 82) mm, 20 mm wide with two dielectric thicknesses of air on each side. The wider window is 24 mm with three thicknesses on each side. The dielectric spans seven intervals, ten on the finer grid. Each comparison uses the same graph before and after adding fixed-potential nodes. This is an exploratory sensitivity check. It gives no confidence interval or continuum convergence guarantee.

## When the decision reverses

As a first screen, minimize the larger of the two return disturbances at a common edge rate. Assume independent, fixed positive return impedance magnitudes and ignore phase and mutual impedance. Write G and R for coupling to system ground and the chip reference. Divide out common slew and system impedance. The score is **max(G, z R)**, with z the ratio of chip return impedance to system return impedance.

If G falls and R rises, the patch wins exactly when **z < G before / R after**. The [Lean application](../../proofs/Studies/PadLoop.lean) proves each direction in `crossover` and `reversal`. On the finer mesh the threshold is 0.241. With equal weights the patch worsens the score by 31.3%. If z = 0.1 it improves the score by 2.5%. Around z = 0.24, the numerical choices themselves can change the decision.

**What the proof buys.** For edge voltage drops a before and b after, the change in twice the stored energy is the sum of w(b − a)² plus twice the sum of w a(b − a). At a stationary solution the second term vanishes when the old fixed potentials are preserved. The [shared results](../../proofs/ResearchLab/FieldEnergy.lean) prove the identity (`difference`), a one-sided bound if the cross term is only approximately zero (`perturbation`), and monotonicity under stationarity (`clamp`). See also [Lalley, Theorem 21](https://galton.uchicago.edu/~lalley/Courses/383/networks.pdf#page=11). At one volt this makes total capacitance nondecreasing on a fixed graph. `split_example` shows how one individual branch can still lose current. The code checks the stationary cross term numerically. Lean does not certify the mesh, CAD reader or physical voltages.

**Where to test next.** At the measured switching edge frequencies, characterize the two return impedances and cross transfer, measure differential FB to U1.4, and compare output ripple and near-field scans on paired boards at the same load, switch slew and probe bandwidth. Check inductor losses and temperature as well. A [close return plane can also reduce magnetic loop area](https://www.ti.com/lit/an/snva638a/snva638a.pdf#page=6). Our electric-field model excludes that mechanism, the package, inductor material, solder mask, finite conductor resistance, ringing, transmission-line behavior and external wiring. The calculated tradeoff alone cannot justify changing the board.

## Which voltage was tested?

There is a source conflict relevant to the [earlier ripple check](proof-bench.md#a-check-on-a-real-board). TI’s [revised guide, Fig. 2-3](https://www.ti.com/lit/ug/tidue82a/tidue82a.pdf#page=4) says R3 is 143 kΩ. Its [standalone drawing, sheet 2](https://www.ti.com/lit/pdf/TIDM955#page=2), [bill of materials](https://www.ti.com/lit/df/tidm956/tidm956.pdf#page=1) and the native R3 component record say 53.6 kΩ. The standalone drawing still labels the output −12 V. With the [nominal 0.8 V reference](https://www.ti.com/lit/ds/symlink/tps62933.pdf#page=1), R4 = 10.2 kΩ, R2 = 49.9 Ω, a closed feedback path and negligible tap and FB currents, the predicted magnitude is 0.8 × [1 + (R3 + R2) / R4].

| R3 | Nominal output | Ideal duty over 8–16 V in | Input implied by the trace |
|---|---:|---:|---:|
| 53.6 kΩ | −5.01 V | 23.8–38.5% | 5.11 V |
| 143 kΩ | −12.02 V | 42.9–60.0% | 12.28 V |

The [earlier digitization](buck-results.json) gave 49.47% switch-high time. Under ideal continuous operation, duty equals output magnitude divided by input plus output magnitude. This favors the revised guide within the stated input range. It cannot identify which R3 was fitted. Confirm the board revision, resistor and simultaneous DC voltages before using the earlier agreement to validate the part model. This caveat affects the hardware comparison. It leaves the ideal −12 V theorem intact. The unit-excitation mesh uses neither resistor value.

## Replay

The [frozen release](../../releases/pad-loop-v1.json) pins the source tree and input hashes. Run `just replay pad-loop-v1 pad-loop` from Git and `just replay pad-loop-v1 pad-loop-data` with the archive.

Use `just verify-pad-loop` first for the [saved results](pad-results.json) and [tests](test_pad_loop.py). Run `just verify-proofs` for the [Lean checks](../../proofs/CheckPadLoop.lean). To rebuild from eleven private inputs under `.local/pad-loop/v1/`, warm the uv cache with olefile 0.47, Shapely 2.2.0, NumPy 2.6.0 and SciPy 1.18.1 in addition to the repository lock. Then run `just verify-pad-loop-data .local`. The optional [plot](pad_figure.py) also requires Matplotlib 3.11.2 and writes only to the private directory.

The [ledger](pad-inputs.json) records hashes, source checks and eight local searches of PubMed and arXiv. Both hits concerned different devices. TI’s Gerber link returned 403 during retrieval. We used the native PcbDoc and independent plot decoding instead. No measured interference comparison between these layouts was available.
