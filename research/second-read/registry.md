# Who looked twice without AI?

[Study](README.md) · [Prior studies](sources.md) · [Reviewed records](registry.json)

**Two planned studies include the missing control.** One uses chest films, with five control readers and no stated random assignment. The other randomizes clinicians but uses ECG images. We found no published result for either control group as of 22 December 2026.

Compare how often the same reader changes a wrong answer to a correct one, or the reverse, on the same image. One group sees AI on the second pass. The other gets a second look unaided. Match the gap between reads and time allowed across groups.

## Designs with the control

| | [AID-CXR protocol](https://pmc.ncbi.nlm.nih.gov/articles/PMC11667380/) | [NCT07946276](https://clinicaltrials.gov/study/NCT07946276) |
| --- | --- | --- |
| Images | 500 **chest films** per session | 30 **ECG images** per clinician, a different modality |
| AI group | 30 readers, unaided and then with AI | Lock a diagnosis, view the AI report, lock a final diagnosis |
| Control | Five additional readers, one per specialty, unaided in both phases | Lock a diagnosis, review the same ECG without AI, lock a final diagnosis |
| Assignment | Control readers "selected". No random assignment stated. Film order is randomized. | 120 planned clinicians, randomized 1:1, open label |
| Gap between reads | Four weeks in the paper, two in the [registry](https://clinicaltrials.gov/study/NCT06075836) | Same session of up to 60 minutes, no washout. No matched second-look time stated. |
| Outcomes | Sensitivity, specificity, confidence and speed. The control is for learning effects, but no between-group analysis is specified. | Final accuracy is primary. Wrong-to-right and right-to-wrong changes are secondary. |
| Reference | Two thoracic radiologists, with a third for disagreements. This sets the answer key and does not revise the reader's decision. | Clinical diagnoses set before the task |
| Missing data | No rule found for incomplete readers | Only clinicians who complete both answers for all 30 cases are analyzed. Unequal dropout could bias the comparison. |
| Status | Registry says completed, no posted results | Recruiting, no posted results. The record says individual data will not be shared. |

See *Reader selection* and the reader-study description in [AID-CXR](https://bmjopen.bmj.com/content/14/12/e080554.full) (PMID 39806695), and *Arms and Interventions* and *Outcome Measures* in NCT07946276.

**The AID-CXR registry record leaves out the control group.** It describes 30 readers and two phases, the second with AI. Its actual enrollment of 33 equals those readers plus the three reference radiologists, so the five controls may not have been counted or may not have taken part. That is our inference. A [platform news item](https://raiqc.com/news/raiqc-supports-evaluation-of-lunit-insight-cxr-ai-tool-for-enhancing-clinician-chest-x-ray-interpretation/) summarizes a 2024 conference result for 30 clinicians without mentioning controls. An improvement in that report cannot be split between AI and rereading.

Even with the data, five controls are few. If reader-level changes have the same standard deviation in both groups, a normal 95% interval for the difference extends about 0.95 standard deviations each way. More films would not remove that limit from differences between readers.

## Useful near misses

| Record | Modality | What it compares | What is missing |
| --- | --- | --- | --- |
| [NCT07023471](https://clinicaltrials.gov/study/NCT07023471) | Colonoscopy | Randomizes all four combinations of AI and no AI across two passes | An expert follows a trainee with a new examination of the same patient |
| [NCT07250516](https://clinicaltrials.gov/study/NCT07250516) | Text vignettes, lay participants | Same person answers, uses a language model or a search engine, then answers again. Completed, with data available on request. | No group reconsiders without a tool |
| [NCT07970287](https://clinicaltrials.gov/study/NCT07970287) | Emergency assessment | Randomizes immediate or delayed AI | No second assessment without AI |
| [NCT07768085](https://clinicaltrials.gov/study/NCT07768085) | Liver CT | Randomizes center-days to delayed AI or usual reporting | Usual reporting does not require the first reader to look again |
| [NCT07675694](https://clinicaltrials.gov/study/NCT07675694) | Chest film | Randomizes the order of AI-first and reader-first sessions | AI appears in both |
| [NCT05117320](https://clinicaltrials.gov/study/NCT05117320), [NCT07744555](https://clinicaltrials.gov/study/NCT07744555) | Chest film | Randomized crossovers, with at least four and six weeks between sessions | Each reader sees a film once without AI |

None had results posted in the registry.

## Search

On 22 December 2026 (registry data stamped 10:00:05), seven ClinicalTrials.gov queries returned 915 hits and **812 distinct records**. A text rule looked for unaided or sham wording near a repeat in arms, interventions and descriptions. It flagged 29 records, and we read every matched passage.

| Reading of the 29 | Records |
| --- | ---: |
| Randomized unaided repeat by the same reader | 1 |
| Unaided repeat by a different reader | 1 |
| Another tool used before the second answer | 1 |
| AI given to every group after the first answer | 1 |
| No unaided repeat required in the comparison | 2 |
| One unaided and one aided pass | 17 |
| Repeat schedule unclear ([NCT07556900](https://clinicaltrials.gov/study/NCT07556900), mammography) | 1 |
| Different question | 5 |

The other 783 were not read in full. AID-CXR came from a web search because its registry text never mentions the control. **An arm-description search can therefore miss a real control**, and these counts do not estimate how rare the design is. NCT07970287 and NCT07675694 were also found outside the final rule.

Thirteen narrow title and abstract queries in local PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69` returned one record, a [breast ultrasound study](https://pubmed.ncbi.nlm.nih.gov/31210612/) whose abstract does not describe an unaided repeat. Five Europe PMC full-text queries for repeat-read wording added no eligible design from the titles returned. Other registries were not searched, and one reviewer made every classification.

## What to check next

Ask the AID-CXR authors whether the five control readers finished both phases, how they were chosen and what gap they had. If they did, request each control reader's correct and incorrect counts on both passes, with wrong-to-right and right-to-wrong changes by finding. No film or patient data is needed. If they did not, the chest film question needs a new trial that randomizes readers to an AI or unaided second look with equal time.

## Replay

```bash
just verify-repeat-control
just verify-repeat-control-data .local/second-read-control/v1
```

The first command checks the nine recorded classifications offline. The second reads the saved `registry-raw.json` and requires the same counts and identifiers. For a new snapshot, `python3 research/second-read/repeat_control.py --fetch .local/second-read-control/new` runs the live queries once. Review the flagged passages before drawing conclusions. The nine classifications always refer to the original screen and follow-up records.
