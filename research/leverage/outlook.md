# What does one software dollar buy?

**An 8.18× improvement in benchmark passes per dollar becomes 1.13× with $10 of checking per attempt.** This is a change in the cheapest recorded option meeting a threshold. A second comparison holds the agent version, date and score fixed. Two systems pass 379 issues apiece but each solves 28 the other misses. An aggregate score need not buy the same work.

## Buy a passing change

Use the [SWE-bench Verified leaderboard](https://www.swebench.com/) at a [fixed repository revision](https://github.com/SWE-bench/swe-bench.github.io/blob/3e09d1e57cdad5ac3aa2ff55bd38786d2e08ce4e/data/leaderboards.json). Use all 500 issues. Charge reported costs on **every** issue, then divide by issue passes. Choose the lowest ratio among qualifying runs dated on or before the cutoff. These retrospective dates are the table's dates, not proven procurement dates. [The maintainers' evaluation](https://www.swebench.com/post-250808-gpt5.html) illustrates the choice of model and settings. No price for humans, delay, equipment, CI or downstream repair is imputed to the initial comparison.

| Minimum pass rate | Jul 2025 | Aug 2025 | Sep 2025 | Dec 2025 | Feb 2026 |
|---|---:|---:|---:|---:|---:|
| 50% | $0.538 | $0.059 | $0.059 | $0.047 | $0.047 |
| 60% | — | $0.431 | $0.431 | $0.047 | $0.047 |
| 70% | — | — | $0.791 | $0.620 | $0.097 |
| 75% | — | — | — | — | $0.097 |

Dollars per success at each month-end. A dash means no qualifying observation. Of 180 rows, 44 use mini-SWE-agent and report a positive cost. Six lack complete details and four more fail consistency checks. The remaining 34 runs share exactly the same 500 issue IDs. Keep the agent family fixed but allow changes in version, model, reasoning budget, prices and other conditions. The newest run in the source is February 2026. Later performance is unobserved here. The table is an expanding menu, so prices can only fall or stay flat by construction. Do not annualize or infer a single model's learning rate. New entries were selected for reporting and the benchmark is public.

At 70%, September's Claude 4.5 Sonnet passed 353 for $279.17. By February MiniMax M2.5 passed 379 for $36.64. That is **87.8% less per pass**. At 50%, December's DeepSeek V3.2 Reasoner stays cheapest in February. Different requirements imply different rates of improvement.

For each run let C be its full reported spend, K the added cost per attempt and S passes. Re-select the cheapest qualifying run on `(C + 500 K) / S`. The September-to-February factor in passes per dollar is **8.179, 1.559, 1.125 or 1.084** at K of $0, $1, $10 or $60 respectively. At a common $60/hour, $10 buys ten minutes. If checking also gets automated, track its actual cost and false accepts. A system with infrequent damaging errors may require different review.

## Do the same jobs pass?

MiniMax M2.5 and Gemini 3 Flash, both high effort, mini-SWE-agent 2.0.0, 17 February 2026. Their respective spend was $36.64 and $177.98. Two Gemini rows report zero cost and remain in the denominator. The 70% winners above have no zero-cost rows.

| 500 matched issues | Flash pass | Flash fail |
|---|---:|---:|
| MiniMax pass | 351 | 28 |
| MiniMax fail | 28 | 93 |

At identical value per success, the buyer saves about $141 with MiniMax. If the 28 Flash-only fixes are collectively worth more than the 28 MiniMax-only fixes by over $141, Flash wins. One assignment of an extra $6 to each Flash-only fix adds $168. The buyer must know which issues matter **before** committing and cannot route on future outcomes. This is a sensitivity test. Selection after seeing a public leaderboard, possible training exposure, and missing or inconsistent spending reports limit transfer to unseen jobs.

## Check against measured labor

The [Google trial reconstruction](../production-graph/taskinputs.md#count-every-attempt) counts 96 starters, charges nonpassing work and assumes the printed overall mean covers all starters. Under the explicit scenario of $60 per workspace hour and equal downstream acceptance, a pass saves $11.61–24.72 in time. With no incremental fee, passes per dollar rise by **11.4–25.9%**. With $20 per AI-assisted pass the result could go either way. At $25 the improvement disappears. These are accounting bounds, not confidence intervals. In the [METR comparison](../production-graph/taskinputs.md#counterexample-in-active-minutes), author minutes per standardized unit instead rise by 3.6%. Its denominator and task selection differ. Do not combine the samples.

Even with no fee, a 20% expansion in Google-like work takes spending to **95.3–107.7%** of the original. A rebound in volume is possible on either side of a fall in aggregate spending. For a market forecast, lock a fresh basket of unseen tasks, protections against changing tests, delivery deadlines, repair window, prices and reviewers before running each vintage. Measure total buyer cost per change that remains accepted. These comparisons alone cannot identify a price index for all software or the probability of replacing a worker.

## Replay

`just verify-outlook` uses [aggregate run results](outlook.json) and the [prior time calculations](../production-graph/taskinputs.json). `just verify-outlook-data .local` additionally reads [one pinned file](outlook-files.json) at `.local/outlook/v1/swe.json` to check the full 17,000 issue outcomes and costs, task identity and overlap. [Code](outlook.py) and [tests](test_outlook.py) cover 1,212 combinations of cutoff, floor and fee. The script tests costs and reported success counts for agreement with details. A failed check excludes the run. No issue labels or task text are distributed here.

27 December 2026, `lab-papers --json search '"SWE-bench" "cost"' --scope abstract --source both --order newest --limit 5`, no year filter, PubMed `full-pubmed26n1767-e21942ab6af869c6`, arXiv `reading-04566c8439fd6f69`. Of 170 hits the five newest (arXiv 2612.14381, 2612.13150, 2612.11747, 2612.10360, 2612.09311) did not supply this matched table. The pair of Google and METR studies comes from the earlier lab search. Floors, dates, fees and the equal-score example were chosen after inspecting the source. This is exploratory.

[Release race-v1](../../releases/race-v1.json) pins the code and inputs. Run `just replay race-v1 outlook`, `just replay race-v1 outlook-data` and `just replay race-v1 knowledge`.
