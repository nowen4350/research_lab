# When does cheaper design put more equipment to work?

**A fee cut buys more output only if funding is the constraint. An earlier design helps only if the buyer can use the time it saves.** In the [model](timing.md) two disruptions both cut output from ten units to seven. Moving the design forward by a week restores all three units after a lost work window and none after a late component. This is a conditional proof. The studies below look for the dates and quantities needed to apply it.

## Three comparisons

| Question | What we could check | What remains unknown |
| --- | --- | --- |
| Would a cheaper bid finish in time? | [Fayetteville](bids.md) preferred a 28-week quote for 42 transformers. It cost $7,976 more overall and $179,122 less for the ten larger units. The low bidder quoted 92–94 weeks to the last line. | Actual orders, dates of acceptance and the value of accelerating a drawing. |
| Can an annual surplus serve a flat load? | [Six TVA turbines](hours.md) appear to have a 1.17 GW average margin if allowed to reach their observed highs continuously. An extra 1 GW still falls short in 2,162 hours, including 97 of the 100 busiest. [Ideal storage](storage.md) would need 193 GWh to bridge the gaps. | Sustainable hourly capability, reserve obligations, network limits and alternatives elsewhere in the system. |
| Do official rules identify actual installations? | [Guangdong](china.md) published 33 energy approvals in the records we retrieved. Inspectors separately reported two Tencent sites operating at roughly 13 times their approved scale, measured in standard racks. | The population of applications, comparable occupancy at the decision dates and actual power at each site. |

[First grid power and commercial service](grid.md) can be months apart. Even a correct service date leaves dispatch uncertain. Johnsonville’s recorded gross energy alone exceeded a calculation with the correct service dates by about 211 GWh. That comparison survives either reading of a disputed unit in the utility’s account of test power.

## What does this say about the US and China?

A Florida address led to a [quoted plant in Yangzhou](bids.md#compare-the-same-equipment). Separately, four [equipment nameplates](factory.md) place production of qualifying liquid-filled transformers in Jefferson City, Missouri, in 2022 and 2023. Both observations can hold at once. A buyer can depend on an overseas offer for timing even when domestic manufacturers exist in a broad product category. The plates do not establish that the Missouri plant could fill the North Carolina order.

The missing comparison is how much **qualified output reaches acceptance** when engineering gets cheaper in one place or both. Measure the same configuration, deadline, test, committed queue and cost of each alternative before ranking countries. None of these studies estimates a national advantage or a probability of conflict.

## Evidence and assumptions

These are retrospective studies, dated December 24, 2026. They leave earlier forecast tests intact. Link each claim through the [knowledge graph](../../frontier/knowledge.md) to its sources, scenario assumptions or proof. Start with `just knowledge impact assumption:delivery-hours-limits` to see what changes if a plant cannot sustain its maximum. Compare with `just knowledge impact assumption:delivery-grid-million-kwh` for the disputed test energy. Changing that interpretation should leave the six-turbine calculation alone.

The [open questions](../../frontier/questions.md) track separate next tests. They require a matched acceptance calendar, delivered power at the right hour, further physical production records and planning decisions with known denominators. None has a full answer.

## Replay

Use the [pinned version](../../releases/delivery-frontier-v1.json) for these results. Run `just replay delivery-frontier-v1 delivery-frontier` from Git, `just replay delivery-frontier-v1 delivery-frontier-data` with the saved inputs and `just replay delivery-frontier-v1 delivery-grid INPUT_DIR` for the raw comparison. The [release guide](../../releases/) also lists the Lean and knowledge checks.

From the repository root with the [locked environment](../../README.md), run `just verify-delivery-frontier`. It repeats the public calculations and tests. Run `just verify-proofs` for both Lean modules and their study applications. The dates and measurements come from the study scripts and remain empirical.

| Additional check | Inputs |
| --- | --- |
| `just verify-delivery-frontier-data .local` | 98 archived files under `.local/delivery-frontier/v1` and cached packages including `cryptography==51.0.1` for the utility PDFs. |
| `just verify-delivery-grid INPUT_DIR` | The 38 [EPA and EIA originals](grid-files.json) in one directory, about 6.2 GB. Rebuild seven extracts and compare every digest. |

The archived files comprise [3 project records](timing.json), [12 procurement files](bids-files.json), [34 producer records](factory.json), [19 Chinese sources and 7 archives](china.json), [14 grid sources and 7 extracts](grid-files.json) and [2 data definitions](hours-files.json). Replays run offline. They verify bytes and calculations. A successful check cannot authenticate a dealer photograph or turn quoted times into deliveries.
