# Learn when another look can change a decision

Exploratory follow-up to [the original replay](README.md). The 1,750 paired observations and the performance of both earlier policies are known. This checks whether prior cases can guide a queue, with all scores generated out of fold. It cannot isolate an AI effect from a second look, practice or fatigue.

Use the same [locked input](lock.json) and binary panel reference for airspace opacity. Give each reader up to ten rereads among fifty at a 0.5 call threshold. The algorithm can see the first probability and the AI score, without exposing it to the reader before their first call. For each reader, exclude that reader and **every film in their batch** from the training examples. An absent training example contributes no change. Never select by time spent, response or reference on the target batch.

Estimate reductions in missed positives and extra calls separately. For training cases start with four cells defined by the two initial binary calls, adding 20 observations of no change in each. Within each cell refine both probabilities to width-0.2 bins, also retaining the initial binary calls, shrinking the smaller groups toward the larger with 20 pseudo-observations. Use expected reductions times illustrative penalties of 1, 3 and 10 for a miss, with an extra positive costing one. Rank by total expected savings and break ties as in the original replay.

Compare filling ten slots to allowing empty slots when expected savings fail to exceed a per-review cost of 0, 0.05 or 0.2. Compare the original disagreement and uncertainty rankings, and no extra reads. Primary comparison is forced ten, miss weight three, free review, against both original rankings. Require positive savings against both, including the lower end of both 95% resampling ranges, to justify a prospective comparison. Record paired uncertainty by refitting under independent reader and film resampling. Use those multiplicities for training and scoring, retaining the original 50 slots per target batch to keep competition for the same ten. This describes variation for fixed batches only. Costs, thresholds and budgets are hypothetical. There are no patient outcomes.

## What changed in the replay

**The learned order missed the test for advancing.** It saved 24 more cost units than disagreement and 37 more than uncertainty. Both resampling ranges crossed zero. In 5,000 refits, the 2.5th and 97.5th percentiles were −64.74 to 91.73 and −31.28 to 103.96 respectively. Each training fold contained 1,421–1,467 reads. Resampling kept both the same readers and the same films out of each target's training set.

These changes are relative to the original first calls across 35 readers and 322 films. A negative count means more errors. Benefits below use three units per miss and one per extra positive before subtracting any cost of rereading.

| Selection | Reads | Misses avoided | Extra positives avoided | Benefit |
| --- | ---: | ---: | ---: | ---: |
| Largest disagreement | 350 | 16 | −8 | 40 |
| Closest to uncertain | 350 | −6 | 45 | 27 |
| Learned, fill every slot | 350 | 5 | 49 | 64 |
| Learned, skip nonpositive estimates | 313 | 5 | 49 | 64 |
| Learned, require more than 0.2 | 171 | 8 | 43 | 67 |

Allowing the queue to leave 37 slots empty saved 1.60 recorded active hours with the same 93 corrections and 39 reversals. Requiring benefit above 0.2 used 6.66 hours. With a review price of 0.2, its net benefit was 32.8 versus −6 for filling all slots. The counts are descriptive. In particular, active time was recorded in a study with a complete second pass. A shortened queue could change time per case.

Relearning the order at equal error prices cost seven more misses while avoiding 78 extra positives. At ten to one it avoided 22 misses while adding 11 extra positives. Estimating a single probability of a correction would hide these opposing effects. The next test needs independent readers and a separate unaided second pass. Freeze both the loss weights and the option to stop early before observing the new sample.

## Replay

With the [cached Collab-CXR input](README.md#replay), run from the repository root. The [aggregate results](allocation.json) include all nine price combinations. The resampling comparison is restricted to the primary setting. Input attribution and terms are in the parent study.

```sh
python research/second-read/reader_queue.py | diff - research/second-read/allocation.json
python -m pytest -q research/second-read/test_allocation.py
```
