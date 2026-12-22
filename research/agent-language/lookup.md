# When does looking up a row help?

**The verifier saved 22 loss units but missed its coverage target.** On 6,123 previously unused claims it answered 212 (3.46%). It needed 307 to clear 5%. The operation can be exact while the language still points to the wrong column.

[Protocol](lookup-protocol.md) · [Frozen decisions](https://github.com/nowen4350/research_lab/commit/9852db7) · [Scoring](row_scores.py) · [Results](lookup-results.json)

We used the validation list from the [pinned TabFact archive](tables.md). We excluded 78 tables without page mappings, 823 with URLs in either previous split and 10 duplicate statements, leaving 795 tables from 780 pages. Aliases may remain. Test labels are packaged with statements. The checkers received masked examples, with their decisions committed before grading. Lexical readers retained their original training data. The independent checker uses no learned scores.

## Where the gain came from

| How the checker bound the claim | Answered | Wrong | Savings against deferral |
|---|---:|---:|---:|
| Two unique names on the same row or different rows | 69 | 5 | 12.25 |
| Named integer column | 71 | 8 | 9.75 |
| Highest or lowest value | 17 | 3 | 1.25 |
| Inferred the sole integer column | 55 | 15 | −1.25 |

On these same 212 claims the first lexical reader was right 108 times, wrong 77 times and deferred 27. The second was right 94 times, wrong 49 times and deferred 69. The row checker was right 181 times. This comparison conditions on the row checker finding a binding. It does not predict performance on the other 5,911 claims.

## What it costs to abstain

| Rule | Loss at 0.10 | Loss at 0.25 | Loss at 0.50 |
|---|---:|---:|---:|
| Defer every claim | 612.30 | 1,530.75 | 3,061.50 |
| Row check | 622.10 | 1,508.75 | 2,986.50 |
| First lexical reader | 1,744.40 | 2,181.50 | 2,910.00 |
| Second lexical reader | 1,524.70 | 2,041.75 | 2,903.50 |

Errors cost one. At 0.25 per deferral, 5,000 paired resamples of whole pages gave a central 95% range of 0.00159 to 0.00565 saved per claim against always deferring. Nearly all savings came from the first collection round (21.5 units on 1,818 claims versus 0.5 on 4,305). A deferral costing less than 31/212 makes always deferring cheaper than this verifier on this sample.

The row pass took 0.43 seconds during scoring and 1.47 during the freeze, excluding archive reading. No human was timed. Human review time and the downstream consequences of wrong answers remain unmeasured. Next measure review effort separately for unbound, inferred and explicitly named fields. This heuristic cannot certify arbitrary statements.

## Replay

Use the [cached archive or download instructions](tables.md#replay). From the repository root run the following in the locked environment.

```sh
python research/agent-language/row_scores.py | diff - research/agent-language/lookup-results.json
python research/agent-language/row_lookup.py | diff - research/agent-language/lookup-lock.json
python -m pytest -q research/agent-language/test_row_lookup.py
```

The three losses in the JSON follow the column order above. Suffixes 1 and 2 identify collection rounds. The saved bootstrap entries are the 2.5th, 50th and 97.5th percentiles.
