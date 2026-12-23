# What has already been tried?

[Our replay](README.md) · [How the decision changes](decisions.md) · [Paper links](../../frontier/graphs/reads.routing.json)

| Question | Empirical starting point | What remains open |
| --- | --- | --- |
| Who gets the film first? | A [teleradiology study](https://pubmed.ncbi.nlm.nih.gov/26521122/) used subspecialty matching and integer programming. It replayed 6,225 manually assigned examinations and reported shorter total response time. | Faster assignment cannot show which reader would make the best decision. Compare eligible staff at the same deadlines. |
| Can a colleague catch a rare miss? | [CO-OPS](https://pubmed.ncbi.nlm.nih.gov/29634439/) examined 805,206 women in English breast screening. Second readers alone identified 627 of 7,055 detected cancers. Arbitration brought recall to 4.08% versus 4.76% for first readers. [The programme describes how it works](https://www.gov.uk/government/publications/breast-screening-guidance-for-image-reading/breast-screening-guidance-for-image-reading). | Mammography has a specific population and recall decision. The figures do not transfer directly to routine chest films. |
| Does hiding a suggestion help? | A [mammography study](https://pubmed.ncbi.nlm.nih.gov/34117912/) found that second readers who saw a recall decision were more likely to agree. Centre differences could confound the association. In [19 veterinary radiologists](https://arxiv.org/abs/2205.09696), committing first reduced agreement with correct and incorrect AI suggestions. | A separate [six-reader lung CT comparison](https://pubmed.ncbi.nlm.nih.gov/23480965/) found shorter reading time with concurrent prompts and no statistically significant detection difference. Randomize timing for the actual task. |
| Can the AI quietly compare a signed report with the image? | In the [Dutch chest film study](https://link.springer.com/article/10.1007/s00330-024-10676-w), 5,289 discrepancies led to 47 referrals and 35 locally confirmed relevant misses. Cases were adults with posteroanterior views. | Review was retrospective and the vendor's reviewer saw the report and AI marks. The 35 cannot estimate all misses or patient benefit. |
| Does priority improve the full pathway? | [LungIMPACT](https://pubmed.ncbi.nlm.nih.gov/41876649/) randomized priority by day, with AI in both arms. In 93,326 primary-care chest X-rays analyzed, median time to CT was 53 days in each arm. Time to lung cancer diagnosis also did not differ significantly. | A priority flag can leave a later bottleneck untouched. Measure time to the action and effects elsewhere. |
| Where might PubMed fit? | Among 78 [on-call trainees surveyed](https://pubmed.ncbi.nlm.nih.gov/33992883/), 75.6% gave easy, fast access as the reason for their first-choice resource. | Ask a practicing reader which recommendations need evidence. A focused lookup after a provisional judgment might be useful. The survey cannot establish that it helps. |

For **choosing what to learn during a visit**, [DECIDE-Lab](https://www.mdpi.com/2075-4418/16/15/2356) works through serial test selection with value of information and partially observable decision processes. The examples illustrate a framework. For **which reader to involve**, [Heterogeneity and predictors](https://www.nature.com/articles/s41591-024-02850-w) cautions against inferring AI benefit from experience or subspecialty alone. [A recent preprint](https://arxiv.org/abs/2609.26384) compares deferring to a human with and without guidance. Our [reader audit](units.md) uses the [Collab-CXR release](https://osf.io/z7apq/) and the [Nour and Noor analysis](https://www.nature.com/articles/s41598-026-67997-7). Overlapping datasets cannot count as independent replication.

## A direct comparison of reveal order

The UK [eye-tracking study NCT07675694](https://clinicaltrials.gov/study/NCT07675694) randomizes the order of two sessions at least four weeks apart. In one, healthcare professionals record an interpretation before seeing the AI output. In the other they see the output before the film. Both conditions eventually include AI. The [registry record](https://clinicaltrials.gov/api/v2/studies/NCT07675694) last updated 6 July 2026 had no posted results when checked on 18 December. There is no listed arm with two unaided readings.

A targeted follow-up in the same PubMed snapshot found no title or abstract matching `"second read" "without AI" "chest radiograph*"` or `"second look" radiologist* "AI" "unaided"`. The query `"sequential" "AI" "radiograph*" "unaided"` found one [pelvic film study](https://pubmed.ncbi.nlm.nih.gov/40804461/) with ordered levels of help. These narrow searches cannot rule out a trial with the needed control.

## Search trail

Selective search on 18 December 2026. Local PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`. Titles and abstracts, all years, newest first. The hit counts below cover the queries, including irrelevant matches. Example commands from the installed library follow.

```bash
lab-papers search '"double reading" "chest radiograph*"' --source pubmed --scope abstract --limit 55
lab-papers search '"collab cxr"' --source both --scope abstract --limit 15
lab-papers show pmid:40319039
```

| Query | Source | Hits |
| --- | --- | ---: |
| `radiologist* "assignment" "subspecialty"` | PubMed | 4 |
| `"double reading" "chest radiograph*"` | PubMed | 7 |
| `"CO OPS" "double reading"` | PubMed | 2 |
| `"concurrent" "second reader" "computer aided"` | PubMed | 7 |
| `"radiologist*" "heterogeneity" "AI assistance"` | PubMed | 5 |
| `radiolog* "information seeking"` | PubMed | 12 |
| `lungimpact` | PubMed | 2 |
| `"human AI" "chest" "AI assistance"` | Both | 6 |
| `"collab cxr"` | Both | 3 |
| `"Who Goes First" imaging` | Both | 1 |
| `"decide lab"` | Both | 1 |

We verified material claims against abstracts, articles, the data dictionary and source code. The local Collab-CXR query missed the 2026 Scientific Reports article. Its abstract and analysis code were found on the web. No formal sensitivity estimate for this search is available.

## Looking for an unaided repeat

On 22 December 2026, [a broader abstract screen](timing.sql) in the same local PubMed snapshot matched 103 records describing imaging, assistance and repeat observations with a possible comparison. A second text filter prioritized five abstracts mentioning controls or repeated forms of assistance. None of those five descriptions established the required comparison. The other 98 were not individually adjudicated.

- [PMID 29853222](https://pubmed.ncbi.nlm.nih.gov/29853222/) reverses the order of assisted and unaided interpretation after a month. Each sequence still contains an assisted reading.
- [PMID 15195010](https://pubmed.ncbi.nlm.nih.gov/15195010/) uses one conventional reading and two different aids. [PMID 22447377](https://pubmed.ncbi.nlm.nih.gov/22447377/) examines feedback and assistance.
- [PMID 42520630](https://pubmed.ncbi.nlm.nih.gov/42520630/) concerns selection into a third reading. [PMID 36292124](https://pubmed.ncbi.nlm.nih.gov/36292124/) discusses screening controls.

Replay with `data/pubmed/sql < research/second-read/timing.sql` against the full native snapshot. Abstracts can omit the comparison, and a literal search for “second look” also retrieves a product name. [Registry and protocol searches](registry.md) found two planned studies with the control, one of them on chest films. We found no published results for the two control groups.
