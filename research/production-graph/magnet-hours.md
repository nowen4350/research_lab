# Which robots have a measured magnet mass per service hour?

**None of the five robot cases we checked.** One arm manual names neodymium. An EU study estimates use hours for robot vacuums. No source gives the mass of all the magnets in one robot. The [fleet results](robotics.md) are unchanged.

For this material comparison we require a magnet type, the whole robot's finished magnet mass from a measurement or manufacturer declaration, and observed operating hours through retirement for that design. The sixth record below is a single simulated motor.

| Design | Magnet chemistry | Magnet mass | Hours in the source | What is missing |
| --- | --- | --- | --- | --- |
| [Robot vacuum, EU base case](https://www.energimyndigheten.se/globalassets/energieffektivisering_/jag-ar-saljare-eller-tillverkare/dokument/produkter-med-krav/dammsugare/vacuum-cleaner-review_final-report_june2019.pdf) | Motors "may contain rare earths", p. 191 | None. Table 69, p. 190 has no magnet line | 600–624 over six years, assumed. Tables 50–51, p. 127 and p. 99 | Chemistry and mass |
| [Bosch Roxxter vacuum](https://doi.org/10.1016/j.procir.2024.02.021) | None | None, although the motors were removed | None. The motor has a 10-year warranty, p. 680 | Chemistry, mass and hours |
| [ABB IRB 120 arm](https://library.e.abb.com/public/35c8d30aebad4d13b945a1943e354ac5/3HAC035728%20PM%20IRB%20120-en.pdf) | Neodymium in brakes and motors, p. 244 | None. The robot weighs 25 kg, p. 42 | A complete overhaul may be needed at about 30,000, p. 82 | Mass and end of service |
| [Universal Robots UR5 arm](https://doi.org/10.3390/robotics10010033) | None | None. Six motors total 2.85 kg, estimated from another product family, Table A3, p. 16 | 35,000 rated reducer life, Table A2, p. 16 | Chemistry, mass and end of service |
| [Lely Vector feeding robot](https://repository.tudelft.nl/record/uuid:d80d67e7-ed1a-42e2-996a-61927b05433b) | None | None. Two motor lines total 48.54 kg, p. 98 | Designed for 10 years "working 24/7", p. 44 | Chemistry, mass and running hours |
| [Simulated joint motor](https://doi.org/10.3390/en19225389) | Sintered NdFeB, grade N42SH, Table 4, pp. 8–9 | About 60 g for one motor, from its dimensions | None | A robot, a weighed part and hours |

Page numbers count from the start of the PDF, except the Roxxter article, which uses the journal's.

## What the numbers can support

**Robot vacuum hours are modeled.** The EU study assumes 200 half-hour cycles a year, or 104 hours when counted by week. At its six-year life, each gram of finished magnet would add 1.60–1.67 mg per hour. At three and nine years, one standard deviation either way, that becomes 3.21–3.33 and 1.07–1.11 mg per hour. These are conversion factors for a future measurement. The study flags uncertainty about lifetime. Its two weights for the robot, 5,041 g on p. 190 and 4,991 g on p. 216, also differ.

**The simulated motor has a numerator.** Table 4 gives an 80 mm bore, 0.5 mm gap, 2 mm magnets, 20 mm length and 0.833 coverage. Uniform surface arcs with those dimensions occupy 8.06 cm³. At an assumed 7.4–7.6 g/cm³ they weigh 59.7–61.3 g. The authors say the dimensions still need checking and the motor was not built. Multiplying by a robot's joint count would assume every joint uses this motor.

**Several quantities are easy to confuse.**

- *Motor mass.* Two robots with the same motor mass and hours can differ 20-fold in magnet mass. A [synthetic case](test_magnet_hours.py) shows this. The 2.85 kg and 48.54 kg above therefore say little about magnets.
- *Rare-earth mass.* A finished NdFeB magnet is mostly iron. The [DOE examples](components.md#a-separate-scenario-for-full-size-robots) use a 30% rare-earth fraction. Without a grade for the design, we convert nothing.
- *Hours.* An overhaul interval, a rated gear life and a 10-year calendar are different events. The Lely figure is 87,600 calendar hours of feed being available. Its motors run for some unknown part of that.
- *Function.* An hour of vacuuming and an hour of feeding 200 cows are different services. Compare designs within a family.
- *Silence.* The UR5e manual describes its motors as [iron cores with copper wires](robotics.md#what-we-can-document). That does not make them magnet-free. We found no design documented as magnet-free.

## Near misses

- A [2026 teardown of ten stick vacuums](https://repository.tudelft.nl/record/uuid:00ad6c01-3b6d-46c8-a870-814f6438e15c) weighed the motors, averaging 209 g for the drive motor. It took magnet content from literature as "above 1%" (p. 124). These are not robots.
- [Öko-Institut slides](https://www.oeko.de/oekodoc/2055/2013-632-en.pdf#page=7) give 0.05–0.2 kg of magnet per typical servomotor and "several kg" for some industrial motors. They name no robot.
- Four papers remained inaccessible. These were a [laser weeding robot assessment](https://doi.org/10.1007/s11367-024-02295-w), a [printing cell built around an arm](https://doi.org/10.1007/s11367-022-02111-3), a [robot vacuum battery study](https://doi.org/10.1016/j.procir.2026.05.160) and a [magnet recycling review](https://doi.org/10.1002/adem.202402815).

## Next test

Match a complete magnet inventory to the run-time counter of a retired robot vacuum. Include the brush, wheel, fan and docking parts, identify each alloy and check for replacements over the recorded life. One unit gives one ratio. Several retired units of the same model are needed to estimate variation.

The text of [EU Regulation 2024/1252, Article 28](https://eur-lex.europa.eu/eli/reg/2024/1252/oj/eng) covers industrial robots and vacuum cleaners. Paragraph 4(b) specifies individual magnet weights and composition. Paragraph 5 permits motor locations in place of that information when all permanent magnets are inside electric motors. A label alone may leave mass unresolved.

## Replay

The first command needs only Git. The second matches 32 quotations and eight word counts in six pinned PDFs.

```sh
uv run --locked --offline python research/production-graph/magnet_hours.py
uv run --locked --offline python research/production-graph/magnet_hours.py --sources .local/robot-magnets/pinned
uv run --locked --offline python -m pytest -q research/production-graph/test_magnet_hours.py
```

The [record](magnet-hours.json) holds each URL, SHA-256 and page. Save the files under its source names, such as `vacuum-2019.pdf`. The Roxxter copy came from the [KU Leuven repository](https://lirias.kuleuven.be/retrieve/4bfcca95-5e88-4735-89f9-1de38cb4c111). Word counts cover extractable text and miss words inside images. The bounds assume no magnets are replaced during service.

This was an exploratory search on 22 December 2026, with no scoring. Locally we used the PubMed snapshot `full-pubmed26n1767-e21942ab6af869c6` and the arXiv snapshot `reading-04566c8439fd6f69`. Ten title searches returned nothing. Fifteen abstract searches combined robot, vacuum cleaner or servomotor terms with magnet, rare-earth, life-cycle or parts-list terms. They returned three unrelated papers. Four full-text arXiv searches finished. `"robot vacuum" "rare earth"` and `"robot" "life cycle inventory" "neodymium"` found nothing. `"industrial robot" "NdFeB"` found a motor control review and a phone disassembly system, and `"robot arm" "magnet mass"` found a quantum sensing paper. We judged those three by title. The local collection has full text for about half of its arXiv records. Web searches supplied the sources above. Absence here means we did not find a measurement.

[Study overview](README.md) · [Robot parts](components.md) · [Fleet results](robotics.md)
