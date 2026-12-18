# When does another frame help?

**Two timed proportions identify the direction of a hidden circulation. Three identify its size.** These statements concern exact probabilities in a particular three-state Markov model. They allow repeated visits. Three individual photographs cannot do this.

[Starting example](README.md#when-more-frames-cannot-help) · [Exact calculation](motion.py) · [Results](motion.json) · [The research question](../../frontier/questions.md#machines-hidden)

Run `just verify-motion` from the repository root. It needs Python 3.12–3.14, no data files or network. The arithmetic below is a worked example. The cited papers supply the background.

## What an ordinary camera misses

[A textbook weather example in Atay et al., section 3.2, p. 8](https://arxiv.org/pdf/1606.05665#page=8) combines rain and snow. From either, the probability of sun next is 1/4. From sun, the next day is always rain or snow. Every measurement history therefore leads to a next-day prediction determined by the latest visible state. This is strong lumpability.

Now imagine a camera that sees A but combines B and C as X. Every machine in our family has the same visible transition matrix.

| Current view | Next A | Next X |
| --- | ---: | ---: |
| A | 1/2 | 1/2 |
| X | 1/4 | 3/4 |

From B **and** C the return probability is 1/4. Conditioning on a longer history can change the mixture of B and C, but the mixture still returns with probability 1/4. Multiplying the conditional probabilities proves equality of every finite visible record, given the same initial view distribution. Even a stopping time based on that record supplies no distinction here. [Piephoff and Cao](https://arxiv.org/abs/2511.10337) study a different model in which timing can carry evidence about hidden processes.

## A measurement that separates the possibilities

Let `r`, `s` and `t` be the chances of seeing B **given that the next view is X**, starting from A, B or C respectively. They are free to vary from zero to one. For example, the transition probabilities out of B are `1/4, 3s/4, 3(1−s)/4`.

We want the stationary current `J`, the probability per step of A → B minus that of B → A. Define `m = P(B | X)` at a stationary time. Balancing departures and returns gives `P(A) = 1/3`. Thus

$$
J = \frac{1}{3}\frac{r}{2} - \frac{2m}{3}\frac{1}{4}
  = \frac{r-m}{6}.
$$

One quarter of stationary X frames follow A. The rest follow another X. Write `v` for the chance of B in the latter group. Then `m = r/4 + 3v/4`, so `J = (r−v)/8`.

**With only the ordinary camera, any current between −1/8 and 1/8 fits.** Even learning `r = 3/4` exactly leaves the interval [−1/32, 3/32]. The bounds are attainable. Set `s = t = v` to realize any desired `v` at fixed `r`. Assuming a uniform stationary distribution would narrow these bounds by supplying extra information.

### Trigger the measurement on a departure

Start counting after A. Let `bₖ` be the fraction of B at the **kth consecutive X** among visits that reach that frame. A return to A ends the visit. The shared 1/4 return probability makes survival independent of the hidden label. Hence

$$
b_1=r,\qquad b_{k+1}=t+(s-t)b_k.
$$

Write `u = b₂` and `d = s−t`. Stationarity gives `m = r/4 + 3(t + dm)/4`. Substitute `u = t + dr` to obtain

$$
\boxed{J=\frac{r-u}{8-6d}}.
$$

- **Direction.** The denominator lies between 2 and 14. A larger B fraction on the first frame than the second implies positive current. Equal fractions imply zero.
- **Magnitude.** When `u ≠ r`, the third proportion gives `d = (b₃−u)/(u−r)`. For instance, two machines share `b₁ = 3/4` and `b₂ = 3/8`. If `b₃ = 7/16` the current is 1/24. If `b₃ = 3/8` it is 3/64.
- **Boundary.** A second X **after an entry** and a random stationary X **that follows X** have different sampling rules. In general `u ≠ v`. Noise or a small denominator `u−r` makes plugging sample proportions into the ratio unreliable. The code rejects incompatible exact triples. It does not estimate a current from noisy data.

The [tests](test_motion.py) compare direct path sums through six steps and check the sign and magnitude against an independent balance calculation on all 2,197 triples of `r,s,t` in twelfths. The algebra covers the continuum.

## What 32 attempts can tell us

Use the [first two machines](README.md#when-more-frames-cannot-help). Add machine 3 with rows `(4,3,1), (2,5,1), (2,0,6)` in eighths. Machines 2 and 3 both have current 1/24. Their first two frames behave differently.

For each independent visit beginning with A → X, read the first hidden label, then the next if still at X. Record B → C as positive and C → B as negative. Their probabilities are `3r(1−s)/4` and `3(1−r)t/4`. The difference is `3(r−u)/4` and therefore has the sign of the current. Other pairs and immediate returns count toward the budget.

At zero current, conditional on the number of label changes, the two directions are equally likely. Use the [exact conditional McNemar calculation](https://pmc.ncbi.nlm.nih.gov/articles/PMC3716987/), allowing 2.5% in each tail and leaving the direction open otherwise. This conservative choice makes the false-call budget explicit. [The program](signs.py) sums every count combination. There is one decision at a fixed sample size, with no interim stopping.

| Machine | Positive change | Negative change | Chance of calling positive after 32 attempts | After 128 |
| --- | ---: | ---: | ---: | ---: |
| 1, zero current | 1/8 | 1/8 | 0.94% | 1.57% |
| 2, positive | 3/8 | 3/32 | 58.53% | 99.81% |
| 3, positive | 3/32 | 0 | 7.39% | 98.37% |

Machine 3 only changes in one direction during this window. With 32 visits it averages three changes. The test needs at least six unanimous changes. Returning no verdict is common even with a real current.

**The observation rule can dominate the result.** Suppose machine 1 runs, but the second reading is saved only a quarter of the time after C and always after B. Ignoring this makes the chance of a false positive direction grow from **9.67% at 32** to **73.47% at 128**. If those recording rates are known and selection depends only on the first label, the null fraction of positive changes among saved changes is `1/(1+1/4) = 4/5`. Using it reduces the false positive direction at 128 to **0.98%**. An unknown selection rule cannot be corrected from the saved pairs alone.

## When the first purchase is worth zero alone

There is a separate decision. Identify machine 2 or 3 on **one** visit, with prior probabilities 2/3 and 1/3, one point for being right and a cost of 0.01 per fine reading. Both machines have the same current. We are asking which mechanism generated it.

Either reading alone leaves the best guess at machine 2. The [timed planner](timed.py) uses the [shared value-of-information solver](../value-of-information/voi.py) and closes the first window when time advances. The optimal policy reads immediately. On C, stop. On B, wait one step and read again only if the view is still X. Choose machine 3 only for B followed by B.

The second purchase occurs with probability `(3/4)(3/4) = 9/16`. On the B,B path, the prior-weighted probabilities are `(2/3)(3/4)(2/8) = 1/8` for machine 2 and `(1/3)(3/4)(5/8) = 5/32` for machine 3. Switching on that path improves accuracy by 1/32. Expected cost is `(1 + 9/16)/100 = 1/64`. **The pair gains 1/64 after costs.** A one-step planner stops and earns no gain. At 0.02 per reading, stopping ties the pair.

All rates, costs and observations here are mathematical assumptions. The calculations say nothing about whether a given instrument can make these distinctions on a real device.

### Sources and checks

Local arXiv `reading-04566c8439fd6f69` contains the two theory papers. We located the weather example with `lab-papers passage arxiv:1606.05665 --phrase 'An example for a lumpable'` and the timing discussion with `lab-papers passage arxiv:2511.10337 --phrase first-passage`. PubMed `full-pubmed26n1767-e21942ab6af869c6` returned seven results for `lab-papers search '"mcnemar" "exact conditional"' --scope abstract --source pubmed`, including [PMID 23848987](https://pubmed.ncbi.nlm.nih.gov/23848987/). This was a targeted methods search. We make no novelty claim.

Run `uv run --locked python -m pytest -q research/micromachines` for the path, grid, cost, tail and missingness checks. The [count tests](test_signs.py) also enumerate all 2,187 seven-attempt strings at each of two recording rates.
