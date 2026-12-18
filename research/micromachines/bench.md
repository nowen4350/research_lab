# A home-scale experiment and its paper trail

**Can a maker build a machine that moves by micrometres?** Yes. [OpenFlexure's printable Block Stage](https://openflexure.org/projects/blockstage/) is a bench-sized positioner. The team [demonstrated sub-100 nm resolution](https://pubmed.ncbi.nlm.nih.gov/32121708/) on its instrument. That figure describes the smallest movement it could resolve. It does not predict how accurately a new build will return to a point.

**Can a maker program a robot smaller than a millimetre?** A [2026 classroom demonstration](https://ieeexplore.ieee.org/abstract/document/11626737) used a phone, printed stage and electronics. The authors quote under $70 for the platform. They demonstrated powering and programming existing robots. The paper gives no basis for promising a retail kit, a robot source or home fabrication of the robot electronics. [MicroRoboScope](https://pubmed.ncbi.nlm.nih.gov/42491832/) is a more involved [open research prototype](https://github.com/MaxSokolich/MicroRoboScope) for controlling and observing small objects.

## The first bench question

Can a second picture detect a missed return to a mark? Use a stationary camera, an inert scale on the moving stage and a fixed reference in the same view. [Build information](https://openflexure.gitlab.io/openflexure-block-stage/index.html) · [A builder's experience with screws in printed parts](https://openflexure.discourse.group/t/block-stage-build/2546).

1. Measure apparent motion in 20 stationary image pairs. Calibrate pixels against a known distance in the target plane. Save the fixed reference's motion to estimate camera drift.
2. Choose a tolerance the camera resolves, fix a movement and a delay, then alternate approach directions over 20 returns each. Compare the first image with one after the delay. Record unreadable frames separately.
3. Measure the return error relative to the fixed reference. Report the median absolute error by direction, the worst return and how often the extra picture changes the pass/fail call. If stationary noise is comparable to the tolerance, improve the measurement first.

These counts are a proposed pilot. No hardware was built or tested here. A change of call measures instability. To decide which call was right, reserve a separate, better-calibrated reading. This makes the [earlier simulation](fork.md) testable on a desk without a biological sample.

## Follow the funding

One example links [Sokolich et al., ModMag](https://pmc.ncbi.nlm.nih.gov/articles/PMC10133746/) to three federal awards. The paper describes an external manipulation device. The article's acknowledgments and the [PubMed grants field](https://pubmed.ncbi.nlm.nih.gov/37122368/) overlap on one ID. Keeping the type of source makes that difference visible.

| Reported grant | Where found | Verified USAspending award |
| --- | --- | --- |
| P20 GM103446 | Acknowledgments and PubMed | [Delaware INBRE](https://www.usaspending.gov/award/ASST_NON_P20GM103446_075) |
| OIA2020973 | Acknowledgments | [NSF 2020973](https://www.usaspending.gov/award/ASST_NON_2020973_049) |
| R35 GM147451 | PubMed | [NIH R35GM147451](https://www.usaspending.gov/award/ASST_NON_R35GM147451_075) |

All three list the University of Delaware as recipient. The [reviewed mapping](awards.json) preserves grant text, federal award identification number (FAIN) and award key. The NSF prefix is omitted only for this verified mapping. [The checker](awards.py) looks up the publication and indexed grant IDs through Europe PMC, then compares each USAspending award key, FAIN and recipient. The two original source locators were checked manually.

An award can support multiple projects. It does not tell us how much went to one paper, which firm supplied a part or whether the award caused a discovery. For a supply-chain study, record components named in the design separately. A purchase claim would need procurement evidence tying a component to a transaction. Preserve unresolved links.

```bash
python3 research/micromachines/awards.py
# Optional read-only requests to Europe PMC and USAspending
python3 research/micromachines/awards.py --live
```

Local title and abstract searches on 18 December 2026 used PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, all years. `modmag` and `"block stage" openflexure` each returned two records across both collections. `"educational" "microrobots"` returned two versions of MicroRoboScope. `"sub mm robots"` returned zero. The classroom report came from IEEE. The warehouse's [current parser](../../data/pubmed/warehouse/records.py) omits grant IDs. This single-paper example used external records without rewriting the warehouse.
