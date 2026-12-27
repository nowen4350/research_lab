# Which bottleneck would cheaper software actually remove?

**[Which skill survives a perfect score?](relearn.md)** Simulation picks the winning controller but directs scarce repair time to the wrong component. [Replay the study](relearn.md#replay).

**[Which PhDs stay valuable?](doctoral.md)** Compare graduate destinations, requirements for specific jobs and how long an earnings advantage must last. [Check the inputs and calculations](doctoral.md#replay).

**[How much office work can actually move?](desk.md)** Two screens covering a quarter of US pay agree on just 14% of total pay. [Audit the sectors and hours](desk.md#evidence-and-replay).

**[What happens to the cases people still handle?](intake.md)** A Chinese supplier reported a large jump in automatic settlement while the implied volume on other routes barely changed. Compare the US example and [audit the cost test](intake.md#replay).

**[When engineering applications become nearly free](queue_entry.md)** At least 33 of 52 rejected projects in one California competition already received full design points. Compare the timing of grid access in China, the fate of older projects and [a test of entry incentives](queue_entry.md#checks).

**[What can the next machine make?](autonomy.md)** Give the buyer instant custom software and let the AI run the business. Compare [Adobe](adobe.md), [robots on a line](robotics.md), [simulation choices on hardware](sim-choice.md) and [clinical outcomes](simulation.md). Run `just verify-autonomy` from Git, `just verify-autonomy-data .local` on the archive and `just verify-proofs` for the [ten comparisons](../../proofs/CheckAutonomy.lean).

**[Can a faster kitchen release a factory shift?](bottlenecks.md)** Compare [emergency staffing](labor180.md), [food costs and waste](food180.md) and [free software, paid execution and bargaining](scarce180.md). Run `just verify-bottlenecks` from Git. Use `just verify-bottlenecks-data .local` for the private inputs and `just verify-proofs` for [the eight comparisons](../../proofs/CheckScarceInputs.lean).

[Can the smaller line gain more?](expansion.md) A common optional investment can reverse the ranking of gains while the larger line retains its advantage in feasible output. [Studies.Expansion](../../proofs/Studies/Expansion.lean) gives the exact range of prices under equal terms.

[When should we pay for validation?](validation.md) One rule must work for every failure rate in a range. This separates a check that wins at the midpoint from one that works throughout. Run `just verify-capital` and `just verify-proofs` for [Studies.Validation](../../proofs/Studies/Validation.lean).

[Which plant gains more?](capital.md) A two-day example separates a price cut from faster delivery. [Who receives the saving?](income.md) A pricing example separates accounting from optimization. The [trade comparison](../export-entry/breadth.md) tests one proposed measure of manufacturing breadth. Run `just verify-capital` first with cached development packages, then `just verify-proofs` with Lean.

[Copper delays and software review capacity](production.md). Run `just verify-frontiers` with Git inputs. [Studies.Production.review_threshold](../../proofs/Studies/Production.lean) assumes a price of 50 per order and 400 orders demanded. [Numerical checks](test_production.py) verify the strict 200-order boundary.

The [frontier](../../frontier/questions.md) asks whether a fixed research budget can identify the next useful measurement across factories and care delivery. The first exploratory comparison holds production methods fixed. A second, harder question is whether cheaper design, documentation or coordination changes the method itself.

See [small models and their connections](worlds.md) for the software team simulation, physical supply shock, lead times, copper flows, decision value and Lean proofs.

## A zero-cost stress test

Run from the root against the [2017 BEA benchmark in production-v1](../../data/collections/production-v1.json).

```sh
just collections sql --collection production-v1 < research/productive-capacity/cost.sql
```

[SQL](cost.sql) compares six selected industries. The first column measures purchases of two commodities per dollar of industry output. The remaining columns measure a hypothetical reduction in cost per dollar of final demand. All figures are basis points (100 bp = 1%). A zero shock gives zero throughout.

| Industry | Direct purchases | 50% cut | 90% cut | 100% cut |
|---|---:|---:|---:|---:|
| Semiconductor machinery | 189.192 | 67.709 | 121.877 | 135.419 |
| Turbines and generators | unknown | 11.832 | 21.297 | 23.663 |
| Semiconductor devices | 0.623 | 3.218 | 5.793 | 6.437 |
| Electromedical equipment | 5.385 | 8.389 | 15.100 | 16.778 |
| Irradiation equipment | 4.199 | 6.913 | 12.443 | 13.825 |
| Hospitals | unknown | 14.093 | 25.368 | 28.186 |

For each software industry s (511200 publishers and 541511 custom programming), compute its value-added share v = (output − intermediate inputs) / output. For industry j and proportional cut c, the modeled reduction is **10,000 × c × Σₛ vₛ Rₛⱼ** bp. R is the industry-by-industry total requirements matrix. Each coefficient includes upstream rounds. Weighting by value added avoids counting intermediate sales repeatedly. The direct column uses the separate use table and stays unknown if either purchase is missing. Never add the two measures.

This assumes fixed quantities, sourcing, input mix and full pass-through. Even eliminating both sectors’ entire value added gives about 1.35% for machinery and 0.064% for devices. That extreme includes profits and noncoding work and excludes in-house developers elsewhere. It sets a scale for this channel only. The benchmark predates current AI adoption. It cannot predict today’s prices, capacity or patient bills.

## What might change the result?

- **Factories.** Separate design, procurement, setup, processing, inspection and rework. Per accepted unit measure materials, energy, staff time, compute, scrap and amortized equipment at actual utilization. Compare a baseline with automated design review or inspection at fixed quality and volume. A faster nonbinding step can leave throughput unchanged. Include higher verification costs and demand growth.
- **Care.** Follow referral, intake, diagnostic work, treatment, transitions and follow-up through discharge, transfer, death or end of observation. Branch on repeats and censoring. For imaging record acquisition complete, technician submission, images available, assignment, first open, draft, signature and acknowledged action. Separate software delay, queue time and hands-on work. Stratify by urgency, site, staffing and shift. Measure tail delays, corrections and unresolved cases alongside cost. No patient records were used.
- **Resources.** Translate compute demand scenarios into ranges of equipment additions and material intensity. Balance opening stock plus production, imports and recycling against use, exports and ending stock. Allow substitution and lags. Compare regional forecasts with and without exposure after prior conflict, prices, governance and reporting coverage. Co-location alone supplies no causal evidence.

## What the local literature suggests

A [controlled coding task](https://arxiv.org/abs/2302.06590) reported 55.8% faster completion with assistance. [Experienced maintainers](https://arxiv.org/abs/2507.09089) took 19% longer with AI allowed in familiar repositories. Use both directions in sensitivity checks. Neither estimate calibrates factory or hospital savings.

In a [radiology workflow study](https://bmjopenquality.bmj.com/content/11/1/e001690), mean time to first view for pelvic studies fell from 1,125 to 526 minutes across two samples after workflow changes. The signature comparison had p = 0.08. A [template study](https://pmc.ncbi.nlm.nih.gov/articles/PMC3389086/) found no significant median dictation time difference. First access, typing and clinical action need separate endpoints. Neither study isolates AI. Retrieve the abstracts locally with `python -m papers --json show` and one of `pmid:35101869`, `pmid:22270786`, `arxiv:2302.06590`, `arxiv:2507.09089`.

## How to decide what to learn next

Keep directed edges from inputs to processes to outputs with units, period, geography, source, evidence status and uncertainty. Separate documented purchases, estimated requirements and conjectured links. A [shared address](../company-evidence/correspondence.md) cannot establish supply. A [trade reversal](../domestic-output/) cannot establish closure.

Start with a simple observed baseline. Pool uncertain task times or yields hierarchically across comparable sites only if held-out calibration improves. For each posterior draw solve a constrained schedule with precedence, capacity and quality requirements. Choose a feasible action before seeing the outcome. Score a proposed measurement by expected improvement in the best decision after observing it minus acquisition and delay costs. Compare against cheapest-first at equal budget, counting abstentions. A solver with perfect hindsight supplies an optimistic bound. Freeze the evaluation before collecting outcomes.
