# Can a checker tell when a claim needs review?

[Follow-up on 6,123 unseen claims](lookup.md) tests a row verifier with no learned scores.

**Neither checker earned the right to answer automatically under the stated costs.** The split queue beat reviewing only uncertain statements in both collection rounds, but a uniform sample beat both. No queue repaired the six high-confidence errors. The second pass shares most of the first reader's assumptions. Auditing with the same evidence can leave a common error untouched.

[Protocol](table-protocol.md) · [Ranking commitment](https://github.com/nowen4350/research_lab/commit/815a651) · [Aggregate results](table-results.json) · [Post-score transitions](table-abstain.json)

## A different dataset

[TabFact](https://arxiv.org/abs/1909.02164) contains human-authored claims about Wikipedia tables. We used the [source release](https://github.com/wenhuchen/Table-Fact-Checking/tree/2ab782ba42b5808076ac91fec846473aa5315a79). The published training and test lists used different tables but shared 638 exact page URLs. We discarded 792 training and 87 test tables without mappings, excluded 2,067 training tables sharing a test URL and removed six training statements repeated verbatim after case and space normalization. We retained 73,330 training claims and 12,386 test claims on 1,608 tables from 1,462 pages. Related pages, aliases and repeated wording can remain. The files bundle assignments and labels. The code passes masked claims to the predictor and verifies the decision digest before scoring.

The first pass checks missing numbers, word overlap and language cues. The second checks row-level overlap and word pairs. The training labels give probabilities for the resulting groups. None of these lexical features establishes a logical proof. The round labels are collection batches, and timing covers machine computation only.

## Equal review budgets

Loss charges one for a wrong answer and 0.25 for deferral. The first three review queues have 2,477 slots each. The oracle uses actual labels retrospectively to choose those slots.

| Policy | False support | False contradiction | Deferred | Loss |
| --- | ---: | ---: | ---: | ---: |
| First pass | 2,861 | 67 | 5,977 | 4,422.25 |
| Uncertain first | 2,898 | 89 | 5,849 | 4,449.25 |
| Uncertainty plus audit | 2,843 | 89 | 5,936 | 4,416.00 |
| Uniform sample | 2,724 | 72 | 6,173 | 4,339.25 |
| All 12,386 | 2,255 | 104 | 6,919 | 4,088.75 |
| Oracle at 2,477 | 2,139 | 66 | 6,479 | 3,824.75 |
| Always defer, added after scoring | 0 | 0 | 12,386 | 3,096.50 |

The split queue spent 1,981 slots on uncertainty and 496 auditing other answers. Its savings against uncertainty were 18.75 and 14.5 units in the two rounds. Across 5,000 paired page resamples the 95% range was 0.00179–0.00363 saved per claim. The assignments stay fixed. This comparison cannot account for a new training population. The separate hash audit found 302 errors among 640 answered claims. Just 29 first-pass scores had confidence of at least 0.75, including six mistakes. Such a small tail is weak evidence about calibration.

**Why loss fell.** With every claim rechecked, 54 wrong answers became correct and 669 became abstentions. Meanwhile 583 correct answers became abstentions and 11 became wrong. Of the initial abstentions, 167 became correct and 143 became wrong. Repricing a deferral at 0.75 switched the best tested non-oracle queue to uncertainty first. The [price sweep](table-abstain.json) holds all rankings fixed.

On the scoring replay, reading the archive took 5.61 seconds, first-pass evaluation took 0.14 seconds and checking all rows added 0.86 seconds. The initial freeze took 3.53, 0.49 and 1.13 seconds respectively. These measurements exclude fitting and vary with load. The simulation computed both predictions before applying budgets. Real savings from batched access remain unmeasured.

**Next test.** Use an independent verifier that can perform arithmetic or look up the actual row. Set a minimum answer coverage or price the downstream work of deferral before evaluating. The cost of an incorrect automatic endorsement could be quite different from that of a false contradiction. Keep the question of human review time open.

## Replay

With the private archive cached, run from the repository root in the locked environment. Elapsed times go to stderr. The [lock](table-lock.json) covers extracted member contents and decisions.

```sh
python research/agent-language/table_checks.py | diff - research/agent-language/table-lock.json
python research/agent-language/table_scores.py | diff - research/agent-language/table-results.json
python research/agent-language/table_abstain.py | diff - research/agent-language/table-abstain.json
python -m pytest -q research/agent-language/test_table_checks.py
```

If absent, fetch the pinned public archive. The reader opens selected JSON and CSV members only.

```sh
mkdir -p .local/table-audit
curl -fSL https://codeload.github.com/wenhuchen/Table-Fact-Checking/zip/2ab782ba42b5808076ac91fec846473aa5315a79 -o .local/table-audit/source.zip
```
