# What should the next minute buy?

[Study results](README.md) · [Source notes](sources.md) · [Review queue](capacity.py)

**A reader has twenty minutes.** Across 35 readers in a replay, starting with the largest disagreements let them finish 356 rereads. Shuffling the queue let them finish about 455. The shorter list moved probabilities toward the panel more than four times as much. Speed, agreement and improving a decision are three separate goals.

## Two meanings of an oracle

A **hindsight oracle** knows which rereads will help and exactly how long each will take. With ten places it takes the largest positive gains. With a time limit it solves a 0–1 knapsack problem for each reader. It cannot invent a new answer or revise only part of a read. This is an upper bound on recombining the recorded passes.

An **optimal policy with known rates** knows the distribution of the next result. It sees the actual result only after paying for it. It can reserve scarce help for a later opportunity. It needs a goal and a model, including how often the same errors recur.

For an entire visit, let `s` include current evidence, remaining time and staff availability. `U(s)` is the best expected value of an allowed decision now. A question `q` might be a history clarification, a prior film, an independent opinion or a specific evidence lookup. Write down the possible answers, including an unavailable record. Then solve backwards from the last decision.

$$
V(s) = \max\left\{U(s),\ \max_{q\ \mathrm{available}}\left[
\sum_z P(z\mid s,q)V(s_{q,z}) - C(s,q)
\right]\right\}.
$$

The inner sum averages the best **next** decision after each answer. Subtract the burden, delay and other costs of obtaining it. Stop when none beats acting now. In a shared queue, consuming a slot changes the future state. Count that lost opportunity once. Treat required actions and deadlines as constraints. A more accurate estimate matters only through the chosen objective. Learning that the desired record is unavailable could make the next best action very different.

[Try the small visit example](../value-of-information/#what-changes-when-we-can-ask-twice) with `python3 research/value-of-information patient --trace`. Under invented utilities it pays to check a note first, then look up the report only after a positive note. The net expected improvement rises from 0.30 to 0.53. This demonstrates an adaptive procedure. Estimating the corresponding probabilities, burdens and patient outcomes in a clinic is an open problem.

## Give everyone the same time

Exploratory follow-up after the [locked count comparison](protocol.md). For each reader, order the fifty first reads by the same rules. The clock charges the recorded active seconds of each whole second read. If time runs out during a read, the first answer stands and no later item is tried. Only hindsight can skip ahead knowing a task's duration. We compare 256 shuffles per batch with a fixed seed. Values are reductions in squared error per 1,000 initial reads.

| Minutes per reader | Shuffled | Least certain | Largest gap | Hindsight |
| ---: | ---: | ---: | ---: | ---: |
| 10 | 1.55 | 2.89 | 9.61 | 28.21 |
| 20 | 3.17 | 6.54 | 13.19 | 34.43 |
| 40 | 6.08 | 8.99 | 16.65 | 38.04 |

At 20 minutes, the gap rule captured 38% of hindsight gain. The uncertainty rule finished 367 rereads. The clock omits interruptions, switching overhead and other duties. The [time check](workload.py) uses recorded behavior in a different order. It makes no claim that an interrupted review would be acceptable in practice.

## Would history have helped earlier?

In a separate, exploratory comparison in Design 1, 159 radiologists each read 15 films in each information condition. Exclude eight practice rounds per reader. Each of the four groups has 2,385 observations of the same finding. The films seen by one reader differ across conditions.

| What the reader had | Error per 1,000 | Mean active seconds |
| --- | ---: | ---: |
| Image | 80.49 | 167.3 |
| Image and AI | 77.86 | 167.0 |
| Image and history | 76.29 | 177.0 |
| Image, history and AI | 70.29 | 180.5 |

History and AI together had the smallest mean distance to the panel. The data do not price the work of obtaining the history. The study offered information in experimental sessions. Choosing what to request next and when to act would require a separate evaluation.

## When the bottleneck moves

A [two-centre study](https://link.springer.com/article/10.1007/s00330-024-10676-w) compared already authorized reports with software output. A vendor radiologist screened every discrepancy in under five hours, about three seconds on average, then local radiologists evaluated the referrals. This quick check differs from a full independent read. See Results, *Deep learning–based image processing* and *Review*.

| Historical stream | Films | Discrepancies screened | Referred | Locally confirmed | Per 1,000 screens | Per referral |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A, general | 19,637 | 3,942 | 28 | 21 | 5.33 | 75.0% |
| B, oncology | 5,467 | 1,347 | 19 | 14 | 10.39 | 73.7% |

Imagine two replenishing streams at those rates. These are **invented operating conditions**. Each screen draws an independent item. A referral immediately uses one full review slot. A confirmed case earns one point. A rejection still consumes the slot. No screening is allowed without room to handle a referral. Unreviewed items earn zero. The model assumes equal stakes and omits deadlines and fairness constraints. It cannot justify directing resources away from either population.

Let `n` screens and `k` full reviews remain. Let `q` be referrals per screen, `h` confirmations per screen and `c` an optional screen cost in points. The value of starting with that stream is

$$
h-c+(1-q)V(n-1,k)+qV(n-1,k-1).
$$

Take the best stream or stop for zero. The last term charges a scarce review only if it is needed. With no screens or no slots the value is zero. [Replay](capacity.py) with `python3 research/second-read/capacity.py` using 1,000 screens, zero direct cost and a fixed mixture proportional to the original flag counts as a comparison.

| Full review slots | Fixed mix | Always A | Always B | Best adaptive | First stream |
| ---: | ---: | ---: | ---: | ---: | --- |
| 3 | 2.228 | 2.224 | 2.210 | 2.245 | A |
| 6 | 4.311 | 4.080 | 4.416 | 4.445 | A |
| 7 | 4.895 | 4.505 | 5.143 | 5.165 | B |
| 10 | 6.080 | 5.165 | 7.214 | 7.222 | B |

At six slots the best policy starts with A even though always choosing B beats always choosing A. Time to switch has value. Change A's 21 confirmations to 20, holding all else fixed, and B comes first at all five tested budgets. The advantage depends on a tiny difference in a small, selected sample. These counts tell us nothing about missed findings where the software agreed, individual reader skill or clinical benefit.

## What would distinguish the policies?

1. Ask a reader to choose one recurring decision, the possible actions, an important miss and the cost of an avoidable follow-up. Use invented examples. No patient material is needed.
2. For a teaching study, assign different matched cases to an unaided second look, suggestions from the start, a delayed reveal after a recorded opinion, or an independent colleague. Balance readers and order. Keep necessary context available in every arm. Blind any reference review to arm and first answer.
3. Give the arms equal time, count corrections and reversals, record work displaced elsewhere and audit a random sample of agreements. An independent reader needs the image and appropriate history before seeing other opinions. Escalate unresolved cases to a separate adjudicator in the experiment.
4. Judge whether the recommendation improved at prespecified costs. Track actual follow-up before making a patient benefit claim. The [LungIMPACT trial](https://pubmed.ncbi.nlm.nih.gov/41876649/) found no significant improvement in time to CT or lung cancer diagnosis from queue priority alone.
