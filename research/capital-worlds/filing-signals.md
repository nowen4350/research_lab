# What an exclusion request reveals

[Inputs and legal scope](filing-sources.md) · [Game and silence](filing-model.md) · [Application evidence](filing-answers.md) · [Applicant effects](filing-pooling.md) · [Missing answers](filing-margins.md) · [Rebuild](#rebuild)

**The game beat its controls on where requests appeared. It lost on which applications won.** Trade activity alone came close on the first question. Even a game that penalized proof located filings about as well. The clearest new signal came from an applicant's earlier statement about sourcing. It predicted later statements much better than it predicted the agency decision.

This is a test by analogy on US Section 301 Lists 1 and 2. I found [Chinese rules and decisions](filing-sources.md#where-the-chinese-evidence-stops) but no public historical register matching applications, refusals and timing. US requests cannot establish what Beijing knew. The unit is a US import product and its posted requests. The study gives no tariff recommendation.

## Two decisions with different denominators

1. From the pre-window schedule, predict whether each eligible ten-digit code gets **any posted request**. The held list has 413 codes and 187 positives. A silent code may have no interested market participant or an unsuccessful attempt at submission.
2. At the first posting for each normalized name and code, predict whether that document will receive a **Granted** entry. There are 737 held pairs and 220 such grants. For comparison, 1,068 of 2,772 matched documents were granted. Multiple products from one applicant can share a code. [All denominators](filing-sources.md#unit-and-calendar) include missing and repeated records.

We observe final index dispositions and posting dates. Exclusions can benefit anyone importing a product within the published scope. A ten-digit match can still include different articles. Of 503 held name–code pairs with no own grant, 335 shared a code with a winning name, 323 also with a literal [published match](filing-sources.md#what-can-be-shared). No List 2 entry in the audit covered an entire statistical number. We cannot tell which of these applicants actually benefited or how many nonapplicants did.

The [game](filing-model.md#entry-and-screening) gives potential applicants private documentation costs. Another successful filing might cover their needs. The agency is more likely to grant if hardship is substantiated. Applicants anticipate its response. We integrate over activity and a shared hidden state of substitution difficulty. The analyst learns from strictly earlier names and elapsed time. This last update does not require companies to observe or react to the queue.

## How much transfers

The [original protocol](filing-protocol.md) specified development on List 1 and transfer to the disjoint List 2 menu. The two lists can share firms and industries. The [product lock](filing-product-lock.json) predates inspection of the held requests, and the [document lock](filing-document-lock.json) predates held scoring and opening the status column. I knew a public interim total of 2,920 requests with incomplete decisions and had seen the earlier Chinese results. Neither informed the fitted parameters. Final List 1 outcomes became available after List 2 applications closed. This tests transfer across lists retrospectively.

Mean binary log loss in nats, lower is better. Approval refers to the first name–code posting. Histories are available at posting only. Full linear with histories and full linear coincide for the menu comparison.

| Prediction rule | Filing fitted | Filing held | Approval fitted | Approval held |
|:--|--:|--:|--:|--:|
| Development rate | 0.68892 | 0.68869 | 0.58986 | 0.61076 |
| China value | 0.48409 | 0.52861 | 0.58841 | 0.61116 |
| Trade activity and sector | 0.41258 | 0.46965 | 0.54390 | 0.60728 |
| Full linear | 0.40292 | 0.48162 | 0.53662 | 0.60818 |
| Full linear with timing and both histories | | | 0.53131 | 0.61596 |
| Quadratic | 0.36391 | 0.46628 | 0.52111 | 0.60940 |
| Statistical mixture with arrival update | 0.40503 | 0.48849 | 0.53072 | 0.61159 |
| Entry game with arrival update | 0.41208 | **0.46373** | 0.56920 | **0.64042** |
| Game without proof premium | 0.41671 | 0.46381 | 0.53346 | 0.60953 |
| Reversing proof premium | 0.40811 | 0.46157 | 0.55865 | 0.62336 |

**The filing comparison passes. Approval and the joint claim fail.** The [score ledger](filing-forecast.json) includes every rule, including failures. A stage required a gain of 0.01 nat over its designated control, a positive gain after deleting any four-digit heading and a win against the statistical mixture. This is a practical threshold. For uncertainty the [scorer](filing_metrics.py) resamples whole groups with replacement 3,999 times, seed 3012018. These are separate sensitivity calculations for crossed industry and name effects, without refitting.

| Game against designated control | Gain | Delete one heading | 95% heading bootstrap range | Held Brier, game / control |
|:--|--:|--:|--:|--:|
| Any posting against full linear | +0.01788 | +0.01354 to +0.02585 | −0.00690 to +0.04194 | 0.1522 / 0.1624 |
| First grant against full with histories | −0.02445 | −0.03241 to −0.02008 | −0.04526 to +0.00409 | 0.2242 / 0.2125 |

Approval loss was worse after **every** single-name deletion. The corresponding name bootstrap range for the gain was −0.04478 to −0.00419. The game predicts 40.3% granted against 29.9% observed, compared with the control's 32.3%. For filing it predicts 48.1% against 45.3%, compared with 52.2%. Its held filing AUC of 0.861 is close to activity's 0.858. A win against one overpredicting control supplies little evidence for the verification channel.

### Where the sign changes

* **Industry.** The 178 plastics codes in chapter 39 contribute the filing win. Outside them it becomes a loss of 0.00411. On 250 codes from unseen four-digit headings the game wins on filing by 0.04115. On 307 first postings in unseen headings it wins on approval by only 0.00091. The apparent approval gain of 0.02050 in entirely unseen chapters reverses to −0.05230 on the 33 remaining first postings outside plastics. Likewise, on 91 filings after the applicant had appeared on another product, +0.01863 becomes −0.00496 outside plastics. See the [subgroup checks](filing-pooling.json).
* **Activity.** No underlying importer count is observed. Within headings, the game and the activity control both rank 1,026 active–silent pairs at AUC 0.849. Simply counting customs districts reaches 0.855. The raw hardship prior gets 0.372. Keeping only single-code names still leaves a filing gain of 0.0472 over full linear, on a changed outcome. Prior to List 2 opening only five of the eventual 737 name–code pairs had that name already visible on List 1 under the same heading. Historical postings cannot enumerate potential filers.
* **Scope.** Among 376 codes with positive 2017 imports from China, the posting gain is 0.01342. Aggregating to 279 eight-digit lines gives +0.01915 assuming independent suffixes. Reassigning unmatched suffixes arbitrarily within an eligible eight-digit line leaves a gain between 0.01095 and 0.01872. Without that constraint as few as three additional adversarially located positives can push the gain below 0.01, seven below zero. The unexplained interim count difference is not evidence of where such positives belong.
* **Relief and repetition.** Excluding the 17 whole statistical numbers from development removes 1,083 documents, all granted. After refitting, approval loss is still 0.63098 versus 0.61307 with both histories. Collapsing name variants more aggressively leaves 735 pairs with losses 0.64021 versus 0.61553. On all 2,772 documents, activity refitted on every development document scores 0.63503, the game carrying forward each first forecast 0.67553 and the refitted document history control 0.67906. On any successful first posting per eligible code the game loses 0.38583 to 0.35721.
* **Number of applicants.** A good call on the first entrant can coexist with severe overstatement of the pool. The game predicts 1,326 name–code pairs against 737 observed and about 49 codes with at least ten versus 17. An exploratory Gamma–Poisson fit predicts 889 pairs but loses on occurrence. See [challenges](filing-challenges.json) for alternative links and counts.

### Giving both sides the newer activity measures

After scoring, we challenged the result with [January–April 2018 activity](filing_vintages.py). This period ends before the request windows but can reflect anticipation of tariffs. The locked comparison used 2016 and 2017 economics and April nomenclature alone. Keeping the sector vocabulary and substitution prior fixed, add the new values, cards, entry districts, district concentration and zero indicators to the 2017 activity block. Fit on the same development list throughout.

The activity logit now beats the original game on filing, **0.45366 against 0.46373**. Using only the April year-to-date activity in place of the annual flows also wins at 0.45466. Giving both sides the same extra features restores the game's lead. Here are the refitted List 2 losses.

| Same new activity data | Filing | Approval | Joint count and ordered grants per code |
|:--|--:|--:|--:|
| Activity logit with a [clustered hurdle](filing-pooling.md#an-adverse-model-of-private-difficulty) for the joint score | 0.45366 | 0.60791 | 2.35784 |
| Full logit with the corresponding hurdle | 0.46911 | 0.60775 | 2.37388 |
| Statistical mixture | 0.46036 | 0.61012 | 2.41235 |
| Common difficulty game | 0.44331 | 0.63900 | 2.46513 |
| No proof premium | 0.44655 | 0.60922 | 2.39658 |
| Reversed proof premium | 0.44470 | 0.62130 | 2.37548 |
| Independent difficulty game | 0.44590 | 0.60649 | 2.35814 |

On filing the common-state game gains 0.01035 over refreshed activity. Its AUC is 0.86941 against 0.86932. The gain is positive after deleting any heading, falls to 0.00286 outside plastics and turns negative with equal weight per two-digit chapter (−0.01491). It loses on approvals by 0.03108. Adding both histories to the updated full logit gives 0.61540. The original strategic story remains hard to distinguish from activity, a different benefit from proof, or different calibration.

Independent difficulty gains just 0.00142 on approvals over updated activity. Its narrow joint advantage with annual covariates now **reverses**, to −0.00031 nat, with a heading bootstrap range of −0.0995 to +0.1062. These are exploratory refits. For the no-premium variant, two of three starts initially missed the gradient check near a single participation cap. We [solved that equality explicitly](filing-model.md#estimation) while retaining the same objective and tolerance.

### Ranking products or assigning probabilities?

Take the 413 original filing predictions. Keep the full logit's order but give it the game's sorted probabilities. The loss becomes **0.46157**, slightly better than the game. In the reverse exchange it is 0.47915. Averaging both paths from control to game attributes 0.00015 of the 0.01788 gain to order and 0.01773 to the distribution of probabilities. With one heading removed and the swaps recomputed, the ordering contribution ranges from −0.00385 to +0.00256. For the newer activity comparison it contributes 0.00048 of 0.01035. There is no universal explanation. Against the original statistical mixture, ordering contributes +0.02640 of +0.02476.

Could the competing models learn better probabilities on List 1? The [calibration checks](filing-model.md#ordering-and-calibration) are exploratory. Training a logit correction on development predictions that leave out each of 134 headings in turn gives nearly the original full filing loss at 0.48157. It improves the corresponding approval control to 0.60161. With April activity added, the corrected full logit scores 0.46843 and 0.60109.

Finally give both games and both controls **the same five groups of development headings**. Fit each correction using predictions for omitted groups, then apply it to the original List 2 probability. The two columns per task compare scores before and after this correction.

| Model | Filing | Adjusted | Approval | Adjusted |
|:--|--:|--:|--:|--:|
| Activity | 0.46965 | 0.46926 | 0.60728 | 0.60573 |
| Full logit | 0.48162 | 0.48173 | 0.60818 | 0.60154 |
| Common difficulty | 0.46373 | 0.47524 | 0.64042 | 0.60546 |
| Independent difficulties | 0.46766 | 0.46914 | 0.60622 | 0.60324 |

The common game's adjusted approval rate is 29.5% against 29.9% observed. Most of its approval deficit disappears, at the cost of worse filing predictions under the separately learned filing correction. The private game nearly ties adjusted activity on filing and still loses to the adjusted full logit on approvals. The full logit wins this last comparison after every single heading deletion, though the 95% heading bootstrap range for the private game's gain spans −0.00553 to +0.00203. See the [order swaps](filing-challenges.json) and the [five-group comparison](filing-pooling.json). This changes our assessment of the approval loss without establishing a proof effect.

### Before any decision was available

A separate 69-day test uses only initial List 1 postings from July 11 to September 17, 2018, before the second window opened. Fix the weak-document approval probability at 0.20 and omit all grant marks. Predict any posting on the 413 List 2 codes during its first 69 days. There were 76 positives. The game scored 0.36699 against 0.36493 for full linear and 0.36015 for activity. The initial filing win does not replicate at this horizon. This exercise reconstructs the calendar from later snapshots.

A further [timing check](filing_landmarks.py) learns the filing clock on List 1 and predicts at least one **new name at that code** in the remaining interval. Use the count before the cut to update latent activity. For elapsed fraction τ and next fraction Δ the posterior is proportional to w λᵏ exp(−τλ) and the conditional event probability averages 1 − exp(−Δλ). The comparison without updating uses the prior weights. Only the first row keeps the 69-day fitting cutoff.

| Observation and next interval | Positive / 413 | No update | Update | Activity | Activity plus number already visible |
|:--|--:|--:|--:|--:|--:|
| After day 35 through day 69 | 66 | 0.3573 | 0.3672 | 0.3913 | 0.3860 |
| After day 69 through close | 86 | 0.3626 | 0.3612 | 0.3904 | 0.3807 |
| After close through final postings | 149 | 0.4642 | 0.4805 | 0.4519 | 0.4434 |

In the first row 17 of 27 already active codes received a new name. Updating helps on those codes but hurts on the 386 silent ones. After closing the update hurts particularly on active codes (0.6086 against 0.4483). A late posting may reflect a backlog. These observations cannot determine what a rival saw when deciding.

## What survives the application tests

The [application study](filing-answers.md) asked about the statement that comparable substitutes were available nowhere outside China. The calibrated game added no predictive value on the original held answers. Nonetheless, reporting no alternative was associated with approval within product codes. We locked conditional odds weights and tested them on further unread applications. They improved the allocation of statements on grants versus denials by 0.04023 nat on 225 informative List 1 first filings. The small List 2 repeat check failed. Only one of 40 readable grant–denial pairs from the same applicant and code gave different answers.

A [final locked test](filing-pooling.md) used the last 886 unattempted List 1 first filings. Among the 359 linked answers, clustering by name beat clustering by code by 0.14374 nat per observation. Historical answers also predicted future statements across lists. This could reflect consistent sourcing needs, a common specification or a reusable filing strategy. Accounting for unreadable forms can erase the gain. Among all 1,396 readable first applications, conditioning on both name and code totals leaves **no variation in positive statements attached to grants**.

In the [opposite direction](filing-margins.md), fixing the applicant and product grant totals on these 1,396 records leaves **only one allocation of decisions**. Even recovering answers from every first PDF delivered would allow just 12. Including the inaccessible forms changes that conclusion. On each list we can preserve every known answer plus all hypothetical claim-by-grant tables by applicant, product and access status, yet change the adjusted sign by switching four missing answers. These constructed comparisons expose what the raw approval gap leaves unresolved.

An [individual-difficulty extension](filing-pooling.md#an-adverse-model-of-private-difficulty) improved the already observed approval score to 0.60622. A statistical control with correlated grants nearly tied its joint score for all counts and decisions. The structural extension failed to predict the final unread statements. The data support persistence of applicant reports more convincingly than the particular story about proof.

## What would discriminate

The [same posting and grant law](filing-model.md#same-records-opposite-inferences) permits a decrease, no change or an increase in inferred hardship after silence. Its behavior under applicant-specific exclusions also depends strongly on the unseen pool of beneficiaries. Beyond the model, even treating each active code's uniform first-post grant chance as observed and allowing the silent codes any probability from zero to one gives a 12.2%–66.9% average. The corresponding high-minus-low prior contrast spans −50.3 to +59.2 percentage points. These are bounds under a hypothetical extension to unobserved codes, before any policy response.

The strongest next test needs a dated roster of **eligible importers including nonfilers**, independent evidence of usable suppliers for the exact article, submission and notice times, and actual use of exclusions won by others. Freeze a forecast of another firm's filing when an overlapping dossier first becomes visible, contrasting a comparable non-overlapping specification and variation in visibility unrelated to need. Score entry, the agency decision and use of relief separately. For China this requires original Chinese application and refusal records. A US association cannot fill that gap.

## What was known

| Design | Predictions committed before the next observation | First results |
|:--|:--|:--|
| [Menu and marks](filing-protocol.md) `19c1b0f` | `e667a66` before any List 2 requests, `6740b13` after A–E and before scoring either stage | `971cde3` |
| [Availability statements](filing-claims-protocol.md) `a8c146c` | `1a67b2c` after training answers and before retrieving held forms, including the [sign challenge](filing-claims-challenge.md) | `7a1479a` |
| [Conditional replication](filing-replication-protocol.md) `2b5f379` | `c0a2a02` before 1,935 further attempts, dispositions and earlier answers known | `166e84f`, [archive metadata](filing-replica-archives.json) `cdbafe9` |
| [Applicant pooling](filing-pool-protocol.md) `3a5069d` | `166e84f` before 886 further attempts, including probabilities for every readable subset | [first results](filing-pooling.json) `11a56f2` |

The first two pilots were outside the later answer tests. The last two protocols disclose the selected frames and previous results motivating them. The clock, selection, overlap and missing-data challenges, independent-difficulty fit on the old labels, stronger joint statistical controls and full-sample history comparisons are exploratory. After scoring came the XML and PDF audit (`2e489b9`), April refits (`be15955`), opposite-sign constructions (`c296f50`) and calibration checks (`18d7ee1`). No new attempt can turn a previously scored outcome into an unseen one.

## Rebuild

Run `just verify-filing-signals` for the public check and both test suites. With the 44 private inputs, `just verify-filing-signals-data .local` also checks grant assignments independently and rebuilds the results from the original files.

The [frozen release](../../releases/filing-signals-v1.json) runs with `just replay filing-signals-v1 filing-signals`, `just replay filing-signals-v1 filing-signals-data` and `just replay filing-signals-v1 knowledge`. Only the middle command needs the archived originals.

[Lineage](../../frontier/lineage/filing-signals.json) · [Entry point](filing_study.py) · [Numerical exercises](filing_exercise.py)

The numerical and aggregate checkpoint is `18d7ee1d360b4d248a1cefd3bce6b5cd94bf2347`. From the repository root, check the public recipes and totals first. The 24 ordinary tests need no numerical stack. Run the 49 numerical exercises separately.

```sh
export PYTHONPATH=.:research/capital-worlds OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
study=research/capital-worlds
uv run --locked --offline python "$study/filing_study.py" --check
uv run --locked --offline python -m pytest -q "$study"/test_filing_*.py
uv run --locked --offline python "$study/filing_study.py" --pins
```

Restore only the 44 files listed by `--pins` under the supplied root. Five existing Census ZIPs belong under `reallocation/v1`. Three are in the [original 33-file inventory](filing-inputs.json) and the later suffix checks use the July and December 2018 [archive pins](../reallocation/files.json). The remaining 39 files belong in `filing-signals/v1/inputs`, including four [public inspection versions](filing-notices.json) and five private bundles with aggregate receipts for [List 1](filing-forms1.json), [List 2](filing-forms2.json), [both conditional samples](filing-replica-archives.json) and the [last first filings](filing-remainder.json). They cover 4,294 primary attachment attempts. The manifest lists file-level SHA-256 values. It contains no docket rows. The replay verifies each archive and every enclosed PDF against its private receipt.

```sh
scientific_python() {
  uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python "$@"
}
scientific_python -m pytest -q "$study/filing_exercise.py"
scientific_python "$study/filing_assignment_check.py" --root .local
scientific_python "$study/filing_study.py" --root .local
```

The optional [grant assignment check](filing_assignment_check.py) needs just the two action PDFs, two workbooks and April 2018 ZIP. It independently verifies the exact counts and individual inclusion frequencies behind the missing-answer exercise. The final command recomputes five locks and checks five aggregate JSON files byte for byte. It streams original imports, refits all models and reads application fields afresh. Source hashes and unrounded predictions are part of the locks. Public results use ten significant digits. The tested x86-64 environment used Python 3.14.10, openpyxl 3.1.5, pypdf 7.4.2 and pytest 9.2.0. Different BLAS builds can change a digest. Investigate any disagreement before scoring.

The replay has no live retrieval. For a new collection only, the HTTPS URLs in the two input catalogs specify the agency and Census files. [Original sample](filing_download.py) and [replication](filing_replication.py) collectors take `--root .local --download-list 1` or `2` and `--private .local/filing-signals/v1/new`. The [last collector](filing_pool.py) takes `--root .local --download` and the same private destination. Use a new directory and keep all PDFs, retrieval failures, identifiers and manifests private. These are sequential, opt-in requests and the provider can change availability. Preserve the five sealed archives for exact replay.
