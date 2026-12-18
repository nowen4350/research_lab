# Independent reading form

**Question.** For people with cholangiocarcinoma after resection and no known recurrence, does a plan to act on a new blood marker warning improve survival or quality of life compared with usual follow-up?

Read just this guide and your blank `review.json` before you start. Use the frozen local titles, publication types and abstracts. Keep notes private. Read independently before seeing other decisions or the study summary. Some records concern other diseases. Apply the same definitions there.

Choose a private reader code. Leave `slot`, `batch` and every `ref` intact. Use `python3 -m papers --json show pmid:NUMBER` on the specified library snapshot to open a source. For each row record a `locator` such as “Abstract, Methods, arms” and a short reason in your own words. Do not copy personal details or passages. Use `unclear` if the abstract leaves a key distinction open.

## Which population?

Use `cca` when the population relevant to this comparison consists of people with cholangiocarcinoma. Use `mixed` if the report includes a broader biliary or mixed cancer population, `other` for a different disease and `unclear` when classification is uncertain. A mention in the introduction is insufficient to establish who was studied.

## What was actually compared?

Read the arms, timing and eligibility criteria. Code the primary comparison the paper describes, including a planned comparison in a protocol. Distinguish what investigators assigned from what they measured. Classify a paper that only describes other studies as secondary.

| `comparison` | How to decide |
| --- | --- |
| `strategy` | Compare marker-guided management with management independent of the marker across the eligible population, including those who never test positive. |
| `positive` | Compare predefined actions among people selected for a positive test before visible relapse. The comparison starts at eligibility for that choice. |
| `regimen` | Compare interventions irrespective of a new signal, even if a marker analysis appears alongside a randomized comparison. |
| `prognosis` | Compare outcomes or detection timing by marker status, with no assigned response to a new signal. |
| `secondary` | Review, synthesis or commentary on other reports with no new comparison. |
| `other` | The study tests another question or reports cases without a comparison. |
| `unclear` | The available abstract leaves the comparison ambiguous. |
| `missing` | The record has no abstract. Give the locator as the local record with no abstract. |

## What would let us judge benefit?

For `strategy` or `positive` complete all nine keys in `details`. For every other category leave `details` as `{}`. Give a short source-based description per key. Use “unreported” when necessary. A missing mention does not imply an event never occurred.

- `eligibility` covers disease, surgical setting, prior treatment, evidence of recurrence and who entered the comparison.
- `timing` identifies the common start, the assignment method and whether it preceded marker selection.
- `action` describes the two response plans, scheduled surveillance, changes in response and any crossover.
- `outcomes` separates reported survival and patient-reported quality of life from marker clearance, radiographic or confirmed recurrence. Distinguish observed results from planned endpoints.
- `follow_up` gives the time horizon, comparable outcome ascertainment, loss to follow-up and censoring.
- `false_alarms` records the confirmation rule, observation period and downstream investigations. Lack of confirmation at the cutoff can still mean incomplete follow-up.
- `harms` includes adverse events, procedures, anxiety and treatment burden.
- `negatives` says how persistently negative people and later missed recurrences were counted.
- `no_result` accounts for absent samples, failed tests and indeterminate results.

Set `independent` to `true` only after your own independent reading. The software compares population and comparison labels, leaving missing and unclear judgments unresolved. It flags every possible strategy or positive-only comparison for manual comparison of the nine fields. Reader agreement alone cannot establish a treatment effect.
