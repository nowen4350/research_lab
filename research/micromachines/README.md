# How much can a tiny machine tell us?

**The most useful question after “can it move?” is “what can we tell from the signal that comes back?”** A magnetic drive can obscure the very signal needed to locate a robot. A position estimate can also leave the effect of a procedure unknown.

This is a selective reading list as of 18 December 2026. The studies use different scales, controls and endpoints. The [paper graph](../../frontier/graphs/machines.navigation.json) covers six reports on bile ducts. [Read the graph offline](#check-the-paper-trail) or [try the measurement example](#when-more-frames-cannot-help) without a warehouse.

**What can one person do at home?** [Try a positioning experiment](bench.md) with a printed stage and an inert target. The same note [connects one paper to three federal awards](bench.md#follow-the-funding) without assigning a grant total to the paper.

## Three scales, three different capabilities

| Machine | Demonstrated | What remains outside the machine |
| --- | --- | --- |
| [Tumbleweed, 2026](https://www.nature.com/articles/s41565-026-02211-3) | An artificial protein motor took controlled 16-nanometer steps on a designed DNA track. | External chemical inputs set timing and direction. The track was part of the experiment. |
| [Programmable swimmer, 2025](https://pubmed.ncbi.nlm.nih.gov/41370360/) | A roughly 0.2 × 0.3 × 0.05 mm robot measured temperature, changed course and signaled its reading through movement. | [Light supplied its power and programs](https://news.engin.umich.edu/2025/12/worlds-smallest-programmable-robots-perform-tasks/). Its onboard program had about 75 nanowatts to work with. |
| [Magnetic capsule, 2025](https://pubmed.ncbi.nlm.nih.gov/41231973/) | Researchers steered a dissolvable carrier in vascular models and demonstrated tracking and navigation in large animals. | A catheter, magnetic navigation system and imaging were part of the [experimental setup](https://ethz.ch/en/news-and-events/eth-news/news/2025/11/microrobots-finding-their-way.html). |

For a device with very little space or energy, external equipment can do the sensing and computation. An onboard computer can decide locally when to act. [Cornell's December 2026 project](https://news.cornell.edu/stories/2026/12/pioneering-infinitesimal-computing-microscopic-robots) proposes languages, compilers and coordination for teams of such devices. These are research aims.

## What has reached a patient?

A [seven-person stroke safety study](https://clinicaltrials.gov/study/NCT01519076) tested externally guided iron particles. The registry marks it terminated at the sponsor's request. That is human experience with magnetic particles. It does not establish clinical benefit or demonstrate an autonomous robot.

A [mouse bladder cancer experiment](https://www.nature.com/articles/s41565-023-01577-y) tested mobile particles carrying radioactive iodine. Figure 5 illustrates why the comparison matters. Normalized tumor volume was about 0.27 in one treatment group and 2.45 in untreated animals. That gives about 89% less volume compared with controls, or about 73% below the treated group's own starting volume. These are different questions. Neither figure measures survival.

## A concrete example in the bile duct

A small sample of papers separates different questions one might otherwise group under “medical robots.”

| Question | Evidence | Boundary |
| --- | --- | --- |
| Can a robot reach the duct? | [2021, endoscopy and magnetic steering](https://pubmed.ncbi.nlm.nih.gov/34043547/) demonstrated delivery over a route of about a meter. | The endoscope and robot shared the journey. |
| Can it clean an existing stent? | [2022, magnetic swarm](https://pubmed.ncbi.nlm.nih.gov/35474246/) tested biofilms on stents collected from patients. | A human specimen does not establish a patient outcome. |
| Can a delivery module stay behind? | [2023, detachable device](https://pmc.ncbi.nlm.nih.gov/articles/PMC10848723/) demonstrated separation and retrieval of the magnetic drive in a live rabbit. | Mechanical feasibility in an animal. |
| Can several units move a tool? | [2024, TrainBot](https://pubmed.ncbi.nlm.nih.gov/38946679/) moved an electrode and opened a blocked passage in [organs removed from a pig](https://www.dkfz.de/en/news/press-releases/detail/stronger-together-miniature-robots-in-convoy-for-endoscopic-surgery). | The test measured opening a passage. |
| Can it deploy a stent? | [2025, modular stent carrier](https://pmc.ncbi.nlm.nih.gov/articles/PMC12542956/) tested deployment in artificial ducts and excised porcine tissue. | It remains unclear how long drainage would last in patients. |
| Can it be tracked while driven? | [2026, magnetic tracking](https://pubmed.ncbi.nlm.nih.gov/42777073/) used external sensors and machine learning to estimate position during actuation. The [team reported](https://www.cpr.cuhk.edu.hk/en/press/cuhk-develops-ai-driven-magnetic-tracking-technology-to-advance-clinical-use-of-miniature-medical-robots/) agreement with X-ray paths in a goat's bile duct. | Agreement on a path leaves the success of a procedure unmeasured. |

For cholangiocarcinoma, opening a duct and controlling a tumor are separate outcomes. The studies above cannot establish that these devices improve either outcome in patients. A comparison of drainage methods would need to track repeat procedures, time with adequate drainage and complications against existing care. A cancer treatment claim would require its own evidence.

## When more frames cannot help

Suppose two machines have three internal states, A, B and C. An instrument shows A clearly but reports B and C as the same signal, X. Can watching longer reveal which machine is running? This invented example connects [a question about hidden motion](../../frontier/questions.md#machines-hidden) to [the value of an observation](../value-of-information/). It is independent of the devices above.

Each row gives the next-state probabilities **in eighths**. For example, the first machine moves from A to B with probability 2/8.

| From | Machine 1 to A, B, C | Machine 2 to A, B, C |
| --- | --- | --- |
| A | 4, 2, 2 | 4, 3, 1 |
| B | 2, 4, 2 | 2, 2, 4 |
| C | 2, 2, 4 | 2, 3, 3 |

Both machines leave A with probability 1/2 per step. From either B or C the chance of returning to A is 1/4. Whatever the hidden history, the next visible observation therefore has the same distribution in both machines. With identical starting observations, every visible sequence of any length has the same probability. This is [Markov chain lumpability](https://arxiv.org/pdf/1606.05665#page=8).

Yet the internal motion differs. Both tables have column sums of eight, so a uniform start is stationary. The first table is symmetric. In the second, stationary flow from A to B exceeds the reverse flow by (3 − 2)/(3 × 8) = 1/24 per step. The same excess goes from B to C and C to A. The A/X record hides that circulation entirely.

**One different measurement has value.** At the first observed departure from A, briefly distinguish B from C. Given departure, the chance of B is 1/2 versus 3/4. With equal prior odds and one point for identifying the machine, guess machine 2 on B and machine 1 on C. Expected accuracy rises from 50% to (3/4 + 1/2)/2 = 62.5%. That check is worth at most 0.125 points before costs. More A/X observations alone are worth zero for this choice. Other models can reveal hidden processes through timing, as studied by [Piephoff and Cao](https://arxiv.org/abs/2511.10337).

**Timing reverses the interpretation.** If the machine is still at X one frame later, the probability of B is now 1/2 versus 3/8. The original rule would be right only 7/16 of the time. Reversing the guesses raises this to 9/16. A different comparison in [the exact experiment](measurement.md) finds two observations that are worth zero individually but profitable together. Run `just verify-motion` to check the results.

**Which view is worth buying?** In a [simulated fork](fork.md), waiting for the side view can help even when the branches have exactly the same height. Across 32 reserved settings the lowest-loss tracker was faster but chose the wrong branch more often. Two simple shortcuts saved 63.1% of the wait while preserving each setting's rates of wrong and unresolved decisions. A counterexample shows when the shortcuts fall short.

[When can an unseen reply be ignored?](rare.md) A simulation tests how much calibration the shortcut needs and what happens after the error distribution changes.

## Check the paper trail

```bash
python3 frontier init
python3 frontier graph machines.navigation
python3 frontier graph machines.hidden
```

The navigation graph contains three directed PubMed citations and two suggested readings. The 2025 stent article cites the 2023 delivery article (reference 36), which cites the 2021 navigation paper (reference 30). TrainBot also cites the 2021 paper (reference 27). We verified those edges in the full articles. Three of the six records lacked outgoing references in our snapshot. The [measurement graph](../../frontier/graphs/machines.hidden.json) links the theory and the statistical comparison. Suggested readings record our choices without asserting citations.

Local search used PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`. A search for `microrobot* "bile duct*"` returned three records, missing the 2026 goat study. Its abstract describes miniature robots and omits the organ. We found the organ in the authors' report and verified the article by PMID. This illustrates why a keyword result count alone is a poor measure of the frontier.

```bash
lab-papers search 'microrobot* "bile duct*"' --scope abstract --source pubmed
lab-papers search 'microrobot* biliary' --scope abstract --source pubmed
lab-papers search 'millirobot* "bile duct*"' --scope abstract --source pubmed
lab-papers show pmid:42777073
lab-papers --json overlap pmid:34043547 pmid:35474246 pmid:38100592 \
  pmid:38946679 pmid:41124263 pmid:42777073
lab-papers passage arxiv:2503.23085 --phrase temperature
lab-papers passage arxiv:2501.11553 --phrase sheep
lab-papers passage arxiv:2511.10337 --phrase first-passage
```
