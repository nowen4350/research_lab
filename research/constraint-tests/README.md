# When does cheaper software change what gets delivered?

**Start by measuring the next unit a buyer could actually accept.** If it cannot be built, powered, qualified and accepted by the deadline, a cheaper license alone cannot add that unit. Who gains from the lower bill is a separate question. A region can add more units than its trading partner and still see a smaller income gain.

Seven paired investigations, December 24, 2026. Each pairs a Lean result with a check against documents, measurements or a dated holdout. The physical and accounting quantities keep their own units. There is no national score.

## Findings worth testing again

| Question | Result | The observation that could change the answer |
| --- | --- | --- |
| [Can the same model launch faster in China?](launch.md) | A national recall lists 144,208 domestic Model 3s, assumed to be distinct Shanghai builds. Worldwide output in the first five quarters of the earlier US launch was 94,268. Shifting the US clock one quarter loses the strict ordering. | Distinct plant builds, model revisions and the unused slots at each line. |
| [Who gets paid?](ownership.md) | A software license bought equity in a Chinese venture. Operating location, accounting control and receipt of profit differ. A hypothetical reassignment equal to 2.6% of GitLab's FY2026 Asia Pacific revenue can reverse a regional growth comparison. | Customer location matched to billing entity and ultimate claims on receipts. |
| [Can cheaper code raise the quote?](renewals.md) | Yes in a two-buyer model. A vendor can lose one account, raise the optimal quote and earn less contribution. Four issuers' accounts show why reported margins alone cannot identify this mechanism. | Actual renewals and a priced, validated substitute including migration. |
| [Do two apparent suppliers provide a backup?](pumps.md) | Across six vehicle recalls, a dated revision explains 3,572 entries. Two brands trace to a shared Mexican assembler. Part labels, patents and purchase lists cannot establish transferable stock. | Alternative qualifications joined to uncommitted lots and delivery times. |
| [Does a week of waiting replace storage?](power.md) | At full processor utilization it saves nothing on a repeating schedule. With 25% extra processing, ideal storage falls from 193.07 to 25.07 GWh in one scenario. | Joint unit availability, net power at the site and actual task deadlines. |
| [Do the pieces predict well together?](composition.md) | **The precommitted test failed.** A historical constant beat weekday replay on mean squared error in all five areas. The cheapest capacity choice depended on the penalty. | Another workload, concurrent metering and a price chosen before outcomes. |
| [Do public plans become operating capacity?](policy.md) | Pennsylvania lists three conflicting counts of new ports. Shanghai exceeded a production threshold early but was below it in the target year on the available series. | Signed project records, activation and meter readings, plus a common scoring date. |

## China and the United States

One company and one product narrow the comparison. They do not control for plant age, demand, learning, kits, disruption or capital spending. In the [five start-date comparisons](launch.md#change-just-the-comparison-date), worldwide output in the later window exceeds the conditional Shanghai ceiling. Attributing those units to Fremont requires a separate assumption. This says that the clock matters. Neither plant's response to cheaper software was measured.

Three mechanisms can coexist. Each calls for a different observation.

1. **More production.** A plant has unfilled slots, parts and orders. A lower bill frees the budget for more units. In the fixed-line model the gain is the smaller of those unused timely slots and additional units financed. If funding already covers the line, this channel gives zero. Compare the [factory proof](launch.md#when-does-cheaper-software-help) with the [separate fixed-date shipping test](../delivery-frontier/timing.md).
2. **More competition.** An entrant can replace a functioning system at lower total cost. Whether the saving reaches the buyer depends on migration, approval and who renews. The [quote model](renewals.md#a-solvable-market-with-one-common-quote) shows why a development cost estimate alone cannot settle this.
3. **A shift in receipts.** An imported license gets cheaper. What the buyer saves on the bill may be lost by a foreign vendor. In the [two-region example](ownership.md#join-a-deadline-to-the-distribution-of-gains) one producer gains four units against one. At one margin its region gains less income. At another it gains more. A license fee is counted on both sides of one transfer.

To distinguish them, match a product revision to a buyer, a qualified line and an acceptance date. Record four cases with the same orders and input commitments. Change only the fee, only engineering time, both or neither. Record unfinished work and receipts alongside deliveries. Freeze the forecast before obtaining later acceptance records. [Open questions](../../frontier/questions.md#worlds-capital) keep this field test separate from the worked examples.

## Evidence and review

The [daily protocol](daily-protocol.md) and [prediction lock](daily-lock.json) preceded internal scoring. The other comparisons and the [post-score analysis](composition.md#explanations-added-after-scoring) are exploratory. The cases are selected. No assumption about market response, political motives, equal factories or real power availability is adopted for forecasting.

The [local search register](search.json) records 70 abstract searches across PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, newest first, no year restriction, at most eight returns per search. There were 37 zero-hit queries. The nine retained identifiers are reading leads. They do not exhaust the literature. The [GPU cluster paper](https://arxiv.org/abs/1901.05758) identifies a relevant trace. Other leads include [industrial policy instruments](https://pubmed.ncbi.nlm.nih.gov/42386786/), [charging coverage](https://pubmed.ncbi.nlm.nih.gov/39870614/), [operator metrics](https://arxiv.org/abs/2601.10861) and [cost measurement](https://pubmed.ncbi.nlm.nih.gov/39290838/). The local abstracts could not supply the dated issuer, plant, recall and government records. Source registers in the chapters pin those separately.

The [knowledge graph](../../frontier/knowledge.md) tracks the inputs, reviewed assumptions, claims, questions and compiled proofs. Try `just knowledge why claim:venture-switch`, `just knowledge impact assumption:daily-cost --kind claim` or `just knowledge impact research/constraint-tests/pumps-files.json#/documents/honda-let`. The [coverage tests](../../frontier/test_knowledge.py) check which conclusions should be reexamined after selected corrections. Scanned pages and translated terms need human review. Recomputing a number cannot authenticate a record.

## Reproduction

The [pinned version](../../releases/constraint-tests-v1.json) replays with `just replay constraint-tests-v1 constraint-tests` from Git, `just replay constraint-tests-v1 constraint-tests-data` with saved inputs and `just replay constraint-tests-v1 constraint-originals .local` with eight original files. The [release guide](../../releases/#software-and-power) includes the Lean and graph checks.

Run from the repository root with the [locked environment](../../README.md). No check downloads evidence.

| Check | Required inputs |
| --- | --- |
| `just verify-constraint-tests` | Git, cached Python environment. Recheck the published results and 28 tests. |
| `just verify-proofs` | Pinned [Lean project](../../proofs/) and package cache. Run separately from Python. |
| `just verify-constraint-tests-data .local` | 83 saved files. Rebuild the tables and decisions and verify all dated anchors. Cache `cryptography==51.0.1` for the PDF reader. |
| `just verify-constraint-originals .local` | One [job archive](daily-files.json) under `.local/constraint-tests/originals/v1` and seven [grid originals](../delivery-frontier/grid-files.json) under `.local/delivery-frontier/originals/v1`. Rebuild the daily inputs and check eight earlier quantities from original files. |
| `just verify-knowledge` | Git and Python. Check the indexed graph and targeted dependency tests. |

The 78 inputs under `.local/constraint-tests/v1` comprise [14 launch records](launch-files.json), [29 pump records](pumps-files.json), [nine software records](renewals-files.json), [five more ownership records](ownership-files.json), [18 policy documents and a table image](policy-files.json) and [two derived daily extracts](daily-files.json). The power test reuses [three grid extracts](../delivery-frontier/grid-files.json) and [two definitions](../delivery-frontier/hours-files.json) under `.local/delivery-frontier/v1`. For the original-file check use four EIA January–June balance files (2023 through 2026), the July–December 2025 file and EPA 2025 hourly files for Alabama and Kentucky. Keep all of them private. See the [release guide](../../releases/) for replay from a pinned tree.
