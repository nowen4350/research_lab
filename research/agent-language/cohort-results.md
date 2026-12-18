# A correct bound can still fail a reading test

**The frozen checker missed the coverage target.** It made 240 correct decisions, no false acceptances and no false contradictions across 480 statements. Of its 240 abstentions, 200 were appropriate because the claims lacked evidence. The remaining 40 were decidable. Those 40 all expressed impossibility with a noun phrase.

This tests controlled English and arithmetic on public aggregate tables. An agent generated the variations and developed the checker. The wording is synthetic and the tables are real. There were no independent readers and there is no evidence about actual participant identities.

## What was held out?

The [plan](cohort-protocol.md) preceded the [parser and source reader](https://github.com/nowen4350/research_lab/commit/0ff6a66be031dd34f9526d5add95a411cad4e600). We froze those before bringing in the trial tables and writing alternate sentences. The [decision hashes](cohort-lock.json) were [committed before scoring](https://github.com/nowen4350/research_lab/commit/172254d). The [development cases](cohorts.md) and three unrelated registry examples are outside this evaluation.

The [saved search](../evidence-frontier/) of December 16, 2026 had 355 randomized biliary registrations. Of these, 45 listed posted results. We requested only identifiers, update dates and aggregate baseline characteristics from the [ClinicalTrials.gov API](https://clinicaltrials.gov/data-api/api) as stamped December 17. All update dates matched. The review excluded two tables with different categories, one with unusable counts, one with a different measurement type or unit and one without a unique total group. The remaining 40 formed **20 pairs without reuse**.

The baseline tables give counts by recorded sex. For this mathematical check only, assume that each participant is counted once within a cohort and classified consistently across reports. This same argument can use primary site. Real cohorts can classify people differently. No linkage records were used.

## What did changing the phrasing cost?

Each pair has 12 meanings per wording, seven decidable and five unresolved. Each row below therefore has 240 statements. The target was to decide at least 80% of the 140 decidable statements **in each wording** without any false acceptance, false contradiction or unwarranted conclusion about actual sharing.

| Rule | Wording | Decided of 140 | Correct decisions | False acceptances | False contradictions | Abstentions of 240 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Check categories | Direct | 140 (100%) | 140 | 0 | 0 | 100 |
| Check categories | Changed | 100 (71.4%) | 100 | 0 | 0 | 140 |
| Use smaller total | Direct | 140 (100%) | 134 | 3 | 3 | 100 |
| Use smaller total | Changed | 100 (71.4%) | 97 | 3 | 0 | 140 |
| Always abstain | Either, separately | 0 | 0 | 0 | 0 | 240 |

All three rules left every unresolved item unanswered. Those included 80 assertions or denials of actual sharing across both wordings. The [full counts](cohort-scores.json) separate errors by meaning and affected pairs. The [scorer](cohort_scores.py) checks whether an integer allocation between two categories can fit each proposed boundary.

**Where the second count matters.** Imagine two cohorts of ten with counts (1, 9) and (9, 1). Totals allow ten shared people. The categories permit at most two under consistent classification. In three of the 20 real pairs, one cohort had the larger count in one category and the smaller count in the other. Only those three had a tighter bound. This accounts for the six false acceptances of the simpler rule across the two wordings.

**Where the parser failed.** Each pair had two changed sentences stating that an overlap was impossible, one at the maximum and one just above. Both fell outside the grammar. This caused 20 missed supported claims and 20 missed contradictions. All 20 pairs were affected. These repetitions are dependent. The 480 statements cannot be treated as 480 independent tests of general language skill.

## After reading the errors

The [new form](wording.py) converts a complete, scoped statement about an impossible overlap into the equivalent *could not share* sentence. It displays the conversion in `checked_as`. Try it with an example from the development papers.

```bash
python3 research/agent-language cohort \
  'By primary site alone, an overlap of exactly 53 people between the analysis cohorts from PMID 42583118 and PMID 39532185 is impossible.'
```

Rechecking **the same items** changed 40 decisions and recovered all 40. The original score remains in the results. This is a repair check. To measure generalization, ask independent readers for new phrasings on other sources, hold out related reports together and freeze the checker again. In particular, test whether the intended meaning of a negation survives the conversion.

**Which decisions deserve a second look?** The [routing replay](escalation.md) separates a wording failure from a confident error in the arithmetic. Reviewing every abstention leaves all nine errors made by the totals rule in place.

## Replay

Run `just verify-cohorts` with the private `baseline.json.gz` and `predictions.json` installed. It checks the original source, parser, reader, generator and decisions against the committed hashes before computing either score. The [small synthetic tests](test_cohort_scores.py) need no private files.

With the original registry snapshot, the following commands show how the cache was made. The first contacts ClinicalTrials.gov. Use a new private directory. An updated API response will not reproduce the sealed run. A refresh requires its own protocol, digest and grading decision.

```bash
run=.local/agent-language/new-cohorts
python3 research/agent-language/trial_tables.py "$run" \
  --fetch .local/evidence-frontier/registry/snapshot.json
python3 research/agent-language/cohort_challenge.py "$run"
just verify-cohorts "$run"
```
