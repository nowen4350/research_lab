# When does an earlier warning help?

Suppose a blood test detects a recurrence before a scan. The extra time might allow a useful change in care. It could also mean living longer with the knowledge of a recurrence while the outcome stays the same. **What would we need to learn to tell these apart?**

We start with a literature review about cholangiocarcinoma, use logic to test what the reported numbers permit, then use an invented shipment problem to put a price on the next observation. The two domains share a question about acting on alerts. No medical payoffs or treatment recommendations are inferred from the shipment model.

**Start with [what was randomized](policy.md).** The local search found 51 records. Following 355 trial registrations found three reports mentioning the marker, and all three were in the paper search. Read the comparisons, or use the [blank guide](policy-form.md) for an independent review.

## What the papers can establish

In [one postoperative study](https://pmc.ncbi.nlm.nih.gov/articles/PMC11723488/#sec16), a blood signal preceded **confirmed recurrence** in 15 of 16 cases. It preceded **the first positive scan** in 11 of those 16. The study included 56 people with several types of biliary tract cancer. A [later study restricted to cholangiocarcinoma](https://pmc.ncbi.nlm.nih.gov/articles/PMC13795885/) reported a median 34 days from a positive signal to radiographic relapse in a selected group of 16. The [comparison of four cohorts](cohorts.md) shows why the endpoint, denominator and possibility of counting the same patients twice matter.

The [registry screen](contrasts.md) found 50 records and eight randomized designs. None of those eight had results posted on ClinicalTrials.gov in the December 17, 2026 snapshot. Several randomize a drug or operation. Randomizing the decision to act on an earlier warning is a different comparison. The [withdrawn trial](https://clinicaltrials.gov/study/NCT06690281) closest to that question enrolled zero participants. This search could miss relevant trials and journal reports.

A useful study would compare predefined response policies from a common starting point with comparable eligibility, follow-up and measurement of survival, quality of life and harms. Keep the whole eligible population in view, including people whose signal never becomes positive. See [marker-based trial designs](https://pubmed.ncbi.nlm.nih.gov/15774793/) and the [NCI explanation of lead time](https://www.cancer.gov/about-cancer/screening/research/what-screening-statistics-mean).

## What can we prove without guessing a probability?

Suppose the outcome occurs on day 300. A warning on day 100 leaves 200 days to the outcome. A scan on day 150 leaves 150 days. The 50-day difference comes entirely from moving the starting clock. [Lean](Warning.lean) proves the identity for any ordered dates.

Now count favorable outcomes by a fixed horizon. There are `N` units, `S` successes under usual practice, and `M` units that would trigger a response. Assume the same alerts under both policies, no spillovers, and that outcomes can change only for the alerted units.

- `X` of the alerted units succeed under usual practice. The totals allow any integer from `max(0, S + M − N)` to `min(M, S)`.
- `Y` would succeed among those units if we acted. Without more information it could be anything from zero to `M`.
- The change in successes is `(S − X + Y) − S = Y − X`. Its exact range is **−min(M, S) through min(M, N − S)**. For known `X` the range becomes **−X through M − X**.

Every integer inside the bounds has a feasible assignment. These are logical possibilities. A probability model would add assumptions about how likely each one is. For `N = 10, S = 7, M = 4`, the range is **−4 to +3**. Learning that `X = 2` reduces it to **−2 to +2**, which still spans harm and benefit.

**When other units can change**, [the shared vehicle example](spillover.md) shows why an alert can save one shipment and delay three others. Allowing up to `K` unflagged outcomes to change expands the bound. A specific scheduling rule can narrow it again and even leave gaps.

A second [proof using the actual studies](cohorts.md) puts a limit on how many people could appear in two cohorts. The published subtype counts rule out one reading of a reference to 53 shared patients.

## What would we pay to learn next?

Consider ten shipments with the counts above. Keep the route for zero incremental gain, or reroute flagged shipments for a gain of `Y − X − 0.25`. A unit is the value of one on-time shipment. Three possible checks cost extra.

| Check | What it reveals | Cost |
| --- | --- | ---: |
| Link | How many of the four flagged shipments would arrive on time anyway, from a historical replay | 0.03 |
| Pilot | Success count in a separate local trial of four rerouted shipments | 0.10 |
| Neighbor | Success count in a four-shipment trial at another depot | 0.01 |

The [model](routing.py) assigns the four flags uniformly among ten shipments with seven usual successes. Each depot draws its own rerouting success rate from one of two beta distributions, Beta(1,3) or Beta(3,1), equally likely. The pilot and the proposed local change use the same local rate, independently given that rate. The other depot may share the choice of distribution or draw that choice independently. All costs and probabilities are invented.

The [planner](../value-of-information/) compares stopping now with paying for each possible check and choosing again after the answer. It integrates over 500 combinations of the three counts and the unobserved rerouting outcome.

| Maximum checks | First move | Expected gain after costs |
| ---: | --- | ---: |
| 0 or 1 | Keep | 0 |
| 2 | Link, then run the pilot only if `X` is 1 or 2 | 0.07738 |
| 3, correct assumption of shared distribution | Link | 0.08248 |
| 3, same policy applied to independent depots | Link | 0.04952 |

With a two-check budget, the pilot is worth buying one-third of the time. A planner looking only one step ahead stops immediately. A policy that assumes a shared distribution loses **36% of the two-check gain** when deployed in the independent world. Cheap evidence can be expensive when it changes the wrong decision.

### How confident must we be about transfer?

Let `p` be the prior probability that the depots share the choice of distribution. For a fixed policy, expected gain is a straight line between its two values in the table's possible environments. [The search](transfer.py) solves the problem at intersections of competing lines using exact fractions. This recovers seven winning payoff lines for three checks.

For `X = 1`, the neighbor moves ahead of the pilot above `p = 1039/1610` (about 64.53%). For `X = 2`, that happens only above `3406/3745` (about 90.95%). One policy wins only between about 64.53% and 64.60%. Testing at whole percentages would miss it. These thresholds are properties of this particular model. The [research agenda](../../frontier/questions.md) asks how to test transfer on held-out evidence.

## Reproduce the checks

From the repository root, the decision examples use only Python 3.12–3.14. The proof check also uses [Lean](https://lean-lang.org/install/) with the [pinned toolchain](lean-toolchain) and [SWI-Prolog](https://www.swi-prolog.org/) with CLP(FD). The reference run used Lean 4.33.1 and SWI-Prolog 10.0.2.

```bash
python3 research/early-warning/routing.py
python3 research/early-warning/transfer.py
python3 research/early-warning/check.py
```

The last command checks the proofs, compares [Prolog](warning.pl) and [Python](check.py) on all 506 original summaries through ten units, and compares both enumerations of the possible overlaps. It also checks the [spillover bounds](spillover.md) on 2,431 summaries, 5,005 linked summaries and 440 queues. `just logic` runs the whole comparison. The offline Python tests also check small category counts and exact policy switches.

For the saved [ClinicalTrials.gov](https://clinicaltrials.gov/data-api/api) input, run `python3 research/early-warning/screen.py .local/early-warning/registry.json --check`. This verifies the [query, digest and counts](registry-results.json) offline. Substitute the path to your original file.

For a new snapshot, choose a fresh file. The fetch makes live requests. A changed registry will fail the original check. Revisit the arm descriptions before updating the manual review.

```bash
mkdir -p .local
python3 research/early-warning/screen.py .local/registry.json --fetch
python3 research/early-warning/screen.py .local/registry.json
```
