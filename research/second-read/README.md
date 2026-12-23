# Which chest X-rays deserve a second look?

[Sequential review on Collab-CXR](stream.md). Replay with the paired readings.

[A second person or another look with AI?](peer-vote.md) Compare them at equal reader time.

**If ten of fifty films can be revisited, what should trigger a review?** In a replay of 35 readers, selecting the largest differences between reader and AI gave the best probability estimates of the three practical rules. Selecting the least certain first readings gave the fewest binary errors at a 50% cutoff. The two rules selected only 72 of the same 350 reads.

[Protocol](protocol.md) · [Frozen choices](https://github.com/nowen4350/research_lab/commit/60ac85c4a01232efc7c86ea0fc0df43377c286cc) · [Costs and routing](decisions.md) · [Learning when to stop](allocation.md) · [Reader count audit](units.md) · [Prior studies](sources.md) · [Who looked twice without AI?](registry.md) · [Replay](#replay)

[Queue proof](../../proofs/Studies/SecondRead.lean). `Studies.SecondRead.displaced_review` assumes a strictly helpful review in isolation. It compares its net gain with the future loss from spending the slot, in the same units. This is a symbolic result. The observed rereads do not estimate the future loss. Check with `just verify-proofs`.

## Try it without downloading anything

```bash
python3 research/second-read/capacity.py
```

This checks a [two-stage queue](decisions.md#when-the-bottleneck-moves). Its rates come from a separate study. The following comparison uses [Collab-CXR](https://www.nature.com/articles/s41597-025-05054-0), Design 3. Each radiologist read 50 chest films unaided, then the same 50 with AI available. Clinical history availability stayed fixed for each pair. We retained all 1,750 pairs from 322 distinct films. The recorded finding is **airspace opacity**. We scored a single probability on each film against the US expert panel's mean probability. These are repeated judgments about images. Patient outcomes were unavailable.

## Ten rereads per reader

Choose ten per reader after their first batch. Replace only those first probabilities with the recorded second ones. **Disagreement** uses the largest absolute gap between the human and AI estimates, even on the same side of the cutoff. **Uncertainty** uses proximity to 0.5 as a proxy for uncertainty. **Uniform** is the exact expected score of choosing ten at random. The endpoint is squared probability error, summed per 1,000 initial reads. Smaller is better.

| Choice | Second looks | Active hours, all readers | Error per 1,000 | Panel positives missed | Extra positive calls |
| --- | ---: | ---: | ---: | ---: | ---: |
| First reads | 0 | 0 | 81.05 | 90 | 224 |
| Uniform | 350 | 11.88 | 78.84 | 86.8 | 225.6 |
| Uncertainty | 350 | 14.38 | 74.39 | 96 | 179 |
| Disagreement | 350 | 14.94 | 68.08 | 74 | 232 |
| Revisit all | 1,750 | 59.41 | 70.00 | 74 | 232 |
| AI estimate alone, benchmark | 0 | — | 61.08 | 113 | 153 |
| Hindsight, up to ten | 326 | 13.44 | 45.71 | 60 | 149 |

The [locked test](protocol.md) was disagreement against uniform. The improvement was **10.76** per 1,000, with a 95% resampling range of **2.62 to 19.97**. In 5,000 replicates we resampled readers and films separately, retaining the original selections. The difference favored disagreement for 27 of 35 readers. The gains were 8.58 without history and 12.95 with history. These checks use the same panel and fixed batches. We did not test every row for superiority.

**The cost of a miss changes the answer.** Of 1,750 first calls, 277 were positive according to the binary panel reference. At the illustrative 0.5 cutoff, disagreement fixed 61 first calls and reversed 53 correct ones. Uncertainty fixed 75 and reversed 36. Disagreement left 22 fewer misses at the cost of 53 more extra positive calls. Ignoring time, the rules tie if a miss costs **53/22 ≈ 2.41** times an extra positive. These weights are for exploring the tradeoff. At a 0.6 cutoff, uncertainty had fewer of both kinds of error. The identical totals for disagreement and revisiting all at 0.5 hide **142 different calls**.

**Can the combination do worse than either alone?** Yes, in an exploratory breakdown by each reader's fifty films. The second pass had higher squared error than both the corresponding first pass and the algorithm for 8 readers, lower than both for 11 and in between for 16. Different readers saw different films. No stable reader ranking follows from this comparison.

## Who catches a shared miss?

At 0.5 the first reader and algorithm agreed 1,384 times. They differed from the panel together on 107 of those, including **54 of the 90** missed positives. Sending only opposite binary calls to review leaves these errors invisible. A random sample of agreements allows an audit of this blind spot.

For a separate check, draw an unaided second reader from Design 1 with the same film and history availability. On a disagreement, draw a distinct third reader and use the majority vote. Average over every ordered pair. Of 1,750 first reads, 12 lacked two eligible peers. Among 1,738 eligible reads the initial 313 errors fell to an expected 221.5 after 163.0 corrections and 71.5 reversals. This would cost **1,738 second reads plus 411.7 tie-breaks**. The first two votes still shared an expected 106.7 errors. This simulated vote does not measure how a real specialist adjudicates a case.

## What would make the answer more useful?

A practical first question for a radiologist is which missing piece of information last changed a recommendation. Ask about the kind of decision, without any patient information. Then choose one finding, a time budget and the relative costs of the two kinds of error. [Compare the timing of help](decisions.md#what-would-distinguish-the-policies) in a teaching exercise before drawing conclusions about workflow.

The experiment was always unaided first. AI access, rereading, fatigue and recall are mixed together. Our replay assumes that skipping other rereads would leave the selected answers and times unchanged. Clinical benefit, faster follow-up and effects on workloads elsewhere require their own evidence.

## Replay

From the repository root with the locked Python environment, run `just verify-reads` if the table is already installed. Otherwise fetch the [public OSF table](https://doi.org/10.17605/OSF.IO/Z7APQ) once. This uses 36.2 MB in `.local/second-read/`. The study uses neither images nor patient histories, only the indicator of availability and tabular assessments.

```bash
uv run --locked python research/second-read/selection.py --download --check
just verify-reads
```

[The lock](lock.json) pins the compressed input, protocol and choices. [The main replay](cxr_replay.py) verifies the choices before opening outcomes and checks [the aggregate results](results.json). [Exploratory checks](workload.py) cover time limits, cutoffs, votes and clinical history in [a separate file](checks.json). [The audit](reader_units.py) checks reader and session counts, then repeats a different paper's regression. Run `uv run --locked python -m pytest -q research/second-read` for small generated and synthetic checks.

Derived from [Collab-CXR, Moehring and colleagues](https://osf.io/z7apq/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We selected the indicated designs and outcomes, simulated policies and computed aggregates. Individual records, choices and identifiers stay out of Git.
