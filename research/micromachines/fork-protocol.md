# Which view should a tracker buy?

Use a mathematical fork to test a decision rule before making any claims about hardware. In this experiment the tracker only **identifies** a branch. It cannot steer, deliver a payload or measure a treatment outcome.

```text
                   + branch  (+x,+y) ─────────
                  /
   incoming ─────●                         z →
                  \
                   − branch  (−x,−y) ─────────
                                  ↑
                          observations here
```

The two paths become parallel to the z-axis. During observation, the transverse coordinates remain fixed and the machine moves along z. The first camera measures the x-coordinate. The other measures y. All distances are in arbitrary units. An offset of zero hides separation in that view.

## Observations and costs

- Let `x,y` each range from 0 through 4, excluding (0,0). The probability of the positive branch is either 1/2 or 2/3. Each geometry has both priors and both side-view missing rates, giving 96 settings in 24 geometries. The tracker knows the offsets, prior and missing rates.
- A free first observation is either missing (probability 1/8) or the true x-coordinate plus error. An extra frame observes x after one tick. A side view observes y after two ticks. The frame is missing with probability 1/8, the side view with probability 1/8 or 1/2. Missingness is independent across attempts and of branch and error. An attempted measurement still costs time when it returns nothing.
- Each error is a centered binomial draw with weights `1, 6, 15, 20, 15, 6, 1` for −3 through +3. With probability `r` the follow-up reuses the signed offset error of the first camera. Otherwise draw independently. This rule also applies to a missing first reading, whose offset stays hidden. The reference model uses `r = 1/2` for another frame and `r = 0` for the side. This is an assumed correlation model.
- The action is to label the branch positive or negative, or leave it unresolved. Lose **100** for the wrong label, **25** for unresolved and zero for a correct label, plus **2 per tick**. A wrong-label rate counts all trials, including unresolved trials in the denominator. Every policy has at most one extra measurement and at most two ticks. Count actual use separately.

## Locked comparison

Sort the 24 geometries by the hexadecimal SHA-256 of `lab-fork/1/x/y` with decimal offsets substituted. Hold out the first eight geometries, including all four settings of each. Use only the other geometries for development. No fitting or subject data. Freeze this protocol before computing policies. Commit the code and a digest of every held-out observation, choice and contingent response before grading.

Compare always leaving the branch unresolved, using the first reading alone, always buying another frame, always switching views, the best fixed purchase per setting (including stopping), and a purchase chosen after seeing the first reading. Also test the adaptive policy designed as if both follow-ups were independent. Choose terminal actions by least conditional expected loss. Break action ties in favor of unresolved, then negative, then positive. Break purchase ties by stopping, then frame, then side.

Use exact probability sums for wrong labels, unresolved cases, frequency of each purchase, delay and total loss. Weight all 32 held-out settings equally. For each frozen policy change the reuse probabilities to every combination of 0, 1/2 and 1, keeping the marginal error distributions unchanged. Compare the adaptive and fixed rules **without retraining**. Include a separate diagnostic for how well a policy could do if the reuse rates were known.

**Test.** The adaptive rule must save at least 0.25 loss units per trial on average over the best fixed purchase at the reference rates, and cost at most one unit more than that same fixed rule in every other reuse scenario. Report losses and wins by geometry and the worst excess across scenarios, including failures. Optimality under the design model alone follows from having more choices. The size and stability of the gain are the issues here.

Use an independent finite-world calculation to check the planner on development cases. Compare actual decisions, delays and risk in the held-out calculation. The probabilities and prices are invented. Varying one synthetic assumption does not establish performance on a real instrument.
