# When is a second person worth more than another look with AI?

[Study](README.md) · [Code](peer_vote.py) · [Aggregates](peer-vote.json) · [Prior studies](sources.md)

**The equal-time comparison is unresolved.** At 20 minutes per reader, the simulated peer vote on the least certain films left 8.7 fewer extra positives and 4.2 more misses than rereading with AI. Both uncertainty ranges include zero. If the two errors cost the same, the estimated saving is 4.5 errors across all 1,738 reads, with a 95% resampling range from 25.0 more errors to 38.4 fewer.

Charging `w` extra positives per miss makes the estimated difference in loss about `4.2w − 8.7`. The sign switches near 2.1 on these point estimates. Neither the sign nor the switch is established for new readers or films.

This is exploratory work on outcomes the study had already scored. The primary queue and budget were set before running this comparison. The last contrast below was added afterwards.

## The comparison

Start from the 1,738 first reads in [Collab-CXR](https://www.nature.com/articles/s41597-025-05054-0) with at least two eligible peers (12 of 1,750 excluded). They cover 35 readers, 322 films and one finding, airspace opacity. The first calls held 90 misses and 223 extra positives against the panel, at a 0.5 cutoff.

- **Reread.** The first reader's recorded second answer, with AI available.
- **Peer vote.** A Design 1 reader who saw the same film and history without AI. On conflict, a different third reader decides. We average over every ordered pair from 159 peers.
- **Queue.** Each reader sends their first *k* films. *Least certain* ranks by distance from 0.5. *Largest gap* ranks by distance between reader and AI. Neither uses the panel, the reread or a peer.
- **Budget.** Recorded active minutes, including tie-breaks, pooled over readers. A fractional *k* is a lottery on the next film.

## Equal time, 20 minutes per reader

| Queue and action | Films sent | Human reads | Corrected | Reversed | Misses | Extra positives |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| No second look | 0 | 0 | 0 | 0 | 90 | 223 |
| Least certain, reread | 279.0 | 279.0 | 59.9 | 31.9 | 96.0 | 189.1 |
| Least certain, peer vote | 124.4 | 203.7 | 46.6 | 14.2 | 100.2 | 180.4 |
| Largest gap, reread | 264.5 | 264.5 | 47.3 | 37.8 | 75.4 | 228.0 |
| Largest gap, peer vote | 146.0 | 211.9 | 31.2 | 12.9 | 94.4 | 200.4 |

A vote costs about 5.6 minutes per film on the least certain queue, against 2.5 for a reread. The reread therefore reaches more than twice as many films.

**Different queues, added after scoring.** Compare a peer vote on uncertain films with a reread of the largest gaps. The vote has 47.6 fewer extra positives (95% range 17.3 to 81.9) and 24.8 more misses (5.0 to 49.2). They tie at 1.9 extra positives per miss. This changes both the routing rule and the reader. The vote on uncertain films stops beating no second look at 4.2.

**Handling time.** With equal error costs we added handling time in steps of 0.1 minutes per outside read. The first step where the vote lost its estimated lead was 0.6 minutes on the least certain queue and 4.9 on the largest-gap queue.

## Same films, ignoring time

| First call / AI call | Reads | First: misses, extra | Reread: misses, extra | Peer vote: misses, extra | Minutes, reread / vote |
| --- | ---: | ---: | ---: | ---: | ---: |
| Negative / negative | 1,195 | 54, 0 | 45, 67 | 49.0, 11.1 | 2,166 / 3,248 |
| Negative / positive | 133 | 36, 0 | 12, 40 | 28.8, 9.6 | 450 / 658 |
| Positive / negative | 229 | 0, 170 | 10, 79 | 21.7, 44.2 | 472 / 1,272 |
| Positive / positive | 181 | 0, 53 | 7, 46 | 29.0, 28.1 | 458 / 1,076 |
| All | 1,738 | 90, 223 | 74, 232 | 128.5, 93.0 | 3,546 / 6,254 |

- **Reader positive, AI negative.** The vote made 125.8 corrections and 21.7 reversals. The reread made 91 and 10 in about a third of the time.
- **Reader negative, AI positive** favors the reread when misses matter. It recovered 24 of 36 misses. The vote recovered 7.2, because peers often missed the same films.
- **Both negative** hides 54 of the 90 misses. Neither action recovers many.

## How firm is this?

Ranges come from 1,000 draws that reweight first readers, films and peers separately, with queues and budgets fixed. They do not cover the choice of queue or variation in the panel.

| Peer vote minus reread, least certain queue | Extra positives | Misses | Tie at |
| --- | ---: | ---: | ---: |
| 20 minutes | −8.7 (−41.2 to 19.3) | +4.2 (−13.7 to 20.2) | 2.1 |
| 10 minutes | −1.1 | −2.3 | vote ahead on both |
| 40 minutes | −24.0 | +14.1 | 1.7 |
| Ten human reads each, time ignored | −24.6 | +8.5 | 2.9 |
| Each read capped at 10 minutes | −10.0 | +4.5 | 2.2 |
| Cutoff 0.4 | −11.8 | +5.6 | 2.1 |
| Cutoff 0.6 | −14.6 | +14.9 | 1.0 |

With equal error costs, the vote did better for 22 readers and the reread for 13. Dropping any one reader kept the vote ahead by 2.1 to 8.8 errors.

## What it cannot show

- The reread mixes AI access, a repeat look, order and recall. Nobody reread without AI, so none of this is an AI effect.
- Peers came from another experiment and never discussed a case. A real arbitrator would see both opinions. Two peer times were missing and take the cohort mean.
- The reference is a panel's reading of the image. A vote among similar readers may share its habits. No patient outcome is measured.
- Error costs are illustrative. Queue lengths were fitted to this sample's average times.

Majority votes improved both sensitivity and specificity in [mammography](https://pubmed.ncbi.nlm.nih.gov/26267331/) and [lumbosacral imaging](https://pubmed.ncbi.nlm.nih.gov/29614070/) (abstracts read in the local PubMed snapshot). Here the vote raised misses, so that result did not carry over to this finding and cutoff.

**Next check.** Randomize uncertain films to an unaided reread, an AI reread or a blinded peer, with equal time and the miss cost set in advance.

## Replay

Needs the [installed table](README.md#replay). Takes about 30 seconds. It first reproduces 13 totals from [results.json](results.json), including the 163.0 corrections, 71.5 reversals and 411.7 tie-breaks of the overall vote.

```bash
just verify-peer-vote-data
```
