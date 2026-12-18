# What was randomized?

**A high-risk group is a place to ask a question.** It takes another comparison to tell whether acting on a warning helps. In a [51-person study](https://pmc.ncbi.nlm.nih.gov/articles/PMC13801766/) of resected biliary tract cancers, recurrence was recorded in 18 of 20 people with a postoperative positive result and 7 of 31 without one. These groups differed in marker status. The study did not assign two responses to the same warning. Restricting the analysis to a three-month landmark helps address timing bias but still leaves the choice of response untested.

An exploratory screen of 51 papers and a separate search starting at 355 randomized registrations found **no direct comparison in the records read** of adopting an early response policy after cholangiocarcinoma surgery versus usual surveillance. Three of the 51 lacked abstracts. This is a first pass by an agent. The [independent review](policy-form.md) remains open. This is research on the design of evidence, with no recommendation about care.

## The comparison we would want

Start the clock at the same postoperative point, when neither group has a known recurrence. Assign comparable groups to a predefined response to a new circulating tumor DNA (ctDNA) signal or to usual follow-up. Follow everyone from assignment, even after a missed test, failed test or persistently negative result. Keep surveillance and outcome ascertainment comparable. At a fixed horizon compare survival, quality of life, extra investigations and treatment harms. Record what happened after a warning without later confirmation. Separate a short follow-up from a confirmed false alarm.

Three narrower questions can each help without answering that one.

| Question | What evidence would answer it? | Example |
| --- | --- | --- |
| Does the marker predict a later event? | Follow people with different results and measure recurrence from a common time. | [Guo et al.](https://pubmed.ncbi.nlm.nih.gov/43053293/) studied 48 people with resected cholangiocarcinoma. The [34-day median](cohorts.md#what-does-an-earlier-warning-mean) pertains to a selected group with a positive result followed by relapse. |
| Does a particular action help once the test is positive? | Assign eligible people with a new positive result to different actions. | [IMvigor011](https://pubmed.ncbi.nlm.nih.gov/41124204/) randomized 250 eligible positive participants out of 761 enrolled after bladder cancer surgery. Its survival comparison applies to that randomized population. |
| Does a strategy change management across the whole eligible population? | Assign the management strategy before restricting to positive results. | [DYNAMIC](https://pubmed.ncbi.nlm.nih.gov/35657320/) compared marker-guided and standard adjuvant decisions in stage II colon cancer. Its [five-year follow-up](https://www.nature.com/articles/s41591-025-03579-w) reports recurrence-free survival of 88% and 87%, with a difference interval of −5.8 to +8.0 percentage points. |

**Why we need both benefits and harms.** In [IMvigor011](https://www.nejm.org/doi/full/10.1056/NEJMoa2511885), treatment improved overall survival among randomized participants (death hazard ratio 0.59, 95% CI 0.39–0.90). In [ALTAIR](https://www.nature.com/articles/s41591-026-04428-0), 243 people with colorectal cancer were randomized after a positive test without radiographic evidence of disease. The study missed its primary disease-free survival endpoint (hazard ratio 0.79, 95% CI 0.60–1.05) and reported grade 3 or higher hematologic adverse events in 73.0% versus 3.3%. These trials ask different questions about different interventions. We can borrow design ideas. Their effects cannot be transferred directly to bile duct cancer.

**Follow the citations.** [Guo, reference 19](https://pmc.ncbi.nlm.nih.gov/articles/PMC13795885/), points to DYNAMIC. [Malla, reference 22](https://pmc.ncbi.nlm.nih.gov/articles/PMC13459594/), points to IMvigor011. The [paper graph](../../frontier/graphs/cca.paths.json) separates 13 recorded citations from five reading suggestions. After `python3 frontier init`, try `python3 frontier graph cca.paths --relation first_read`.

### Where the value of information enters

Suppose a new surveillance policy selects a fraction `p` for action. Let `B` be the average gain in a **fixed-horizon outcome** for eligible positives under the action, including its harms. Let `C` be the cost per person of offering the policy, in the same units. If eligibility is comparable, nothing else changes for anyone, and no resources are displaced, the gain per person is `p × B − C`. Even good evidence that `B` is positive leaves a break-even question.

That equation is a special case. If people with negative, unavailable or unconfirmed results change course, include those groups' gains or losses too. Avoid double counting costs. A hazard ratio is not a fixed-horizon gain. Multiplying a hazard ratio by a positive fraction, or adding days of lead time to survival, would not estimate this value. See the [marker trial designs](https://pubmed.ncbi.nlm.nih.gov/15774793/), [lead-time explanation](https://www.cancer.gov/about-cancer/screening/research/what-screening-statistics-mean) and [shared resource example](spillover.md).

## What the local searches found

[Twenty queries](policy-results.json) used the local PubMed title and abstract index `full-pubmed26n1767-e21942ab6af869c6`, all years. Two searches required `ctDNA`, `recurrence` and either `cholangiocarcinoma` or `"biliary tract"`. Their union had 32 records. Both missed the Guo paper, which uses *relapse*. We expanded the wording after seeing that miss.

The next 18 searches combined three marker phrases, two disease terms and three endings (`recurr*`, `relaps*`, `postoperativ*`). They returned 143 rows, or 51 distinct PMIDs, retaining all 32. Seven of those searches cover the entire observed union in 103 rows. With two we could reach 39. The [exact search over subsets](policy_search.py) maximizes distinct PMIDs then minimizes rows. This measures coverage of this particular list. The best subset is retrospective and could miss new studies.

| First reading of the 51 PMIDs | Count |
| --- | ---: |
| Reviews | 19 |
| Other designs, including case reports and other clinical questions | 15 |
| Marker associations, surveillance performance or timing | 11 |
| Treatment comparisons independent of a new marker signal | 3 |
| Abstract unavailable | 3 |
| Assigned response policy or assignment after a positive test | 0 |

Five titles or abstracts used a word beginning with *randomiz* or *randomis*. Two were reviews. PubMed tagged two as randomized controlled trials. Inspecting the arms identified this crucial distinction.

| Paper and registration | What the study assigns | In the narrow registry search? |
| --- | --- | --- |
| [PURITY](https://pubmed.ncbi.nlm.nih.gov/38589856/) · [NCT06037980](https://clinicaltrials.gov/study/NCT06037980) | Treatment before surgery versus surgery first. The paper describes planned exploratory marker work. | No |
| [STAMP](https://pubmed.ncbi.nlm.nih.gov/39532185/) · [NCT03079427](https://clinicaltrials.gov/study/NCT03079427) | 101 randomized to two adjuvant regimens. The 89-person biomarker analysis relates marker status to outcomes. | No |
| [ACHIEVE](https://pmc.ncbi.nlm.nih.gov/articles/PMC12315031/) · [NCT06607276](https://clinicaltrials.gov/study/NCT06607276) | Protocol for two adjuvant regimens. The marker is exploratory. | Yes |

**Starting with the registry.** The [narrow search](contrasts.md) found eight randomized registrations among 50 on December 17, 2026. All eight also appeared among 355 randomized biliary registrations captured on December 16 by the [wider search](../evidence-frontier/). The timestamps and filters differ. These results do not establish why a particular record was missed.

For the 355, we followed registry references classified as `RESULT` or `DERIVED` and independently searched for trial IDs in local titles and abstracts. There were 190 registry pairs and 131 printed pairs with 110 in common, or [211 unique links](policy-links.json) connecting 119 registrations and 197 papers. For 236 registrations neither route supplied a paper. A recorded reference can point to a protocol or another kind of paper. Neither route proves that results were published.

Of the 197, 196 had abstracts. Three mentioned ctDNA, circulating tumor or tumour DNA, molecular or minimal residual disease or MRD. All three appear in the table above and in both directions of the links. They do not represent three independent replications of a policy. The searches share indexing sources. Other terms, unindexed studies, missing IDs, conference reports and full text could change the picture.

## Replay and review

Run `just verify-policy` with the two registry snapshots and the private paper extracts installed. It checks search results, source digests and link counts offline. The interpretation counts require the private first reading. They cannot be inferred from publication types.

To repeat on a new snapshot, use a new private directory with `registry.json` from the [narrow screen](README.md#reproduce-the-checks). Point `evidence` at the [broader run](../evidence-frontier/#build-the-full-study) holding `registry/snapshot.json` and `registry/mentions.json`. The commands below run at the repository root with the local paper index and native database on the same PubMed release. Use `--papers lab-papers` after `--collect` if using an installed launcher.

```bash
set -euo pipefail
umask 077
set -C
run=.local/early-warning
evidence=.local/evidence-frontier
scripts=research/early-warning
python3 "$scripts/policy_search.py" "$run/policy/policy-input.json" --collect
python3 "$scripts/policy_links.py" "$run" "$evidence" --ids > "$run/policy/ids.json"
python3 research/evidence-frontier/extract.py "$PUBMED_ROOT/native/full.duckdb" \
  --ids "$run/policy/ids.json" > "$run/policy/registry.jsonl.gz"
python3 "$scripts/policy_links.py" "$run" "$evidence"
```

The last comparison checks the pinned queries and source digests. A new release requires reviewing and updating the references before comparing. The private forms bind the input digest and rubric version. To prepare a fresh pair for the reference study, run the following in the repository root.

```bash
review=research/early-warning/policy_review.py
cache=.local/early-warning/policy/policy-input.json
forms=.local/early-warning/policy/new-forms
python3 "$review" "$cache" --prepare "$forms"
# After independent reading
python3 "$review" "$cache" --compare "$forms/a/review.json" "$forms/b/review.json"
```

Give each reader only the [blank guide](policy-form.md), their own form and access to the frozen sources. The 51 reports and three separately selected design examples appear in different orders. Names, notes and labels stay private. The program checks separate reader codes and attestations. It cannot verify independence. Review all potential comparisons and any disagreement in the underlying sources. Do not close the question on this first pass.
