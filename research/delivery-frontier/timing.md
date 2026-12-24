# When does an earlier drawing beat a cheaper one?

[Fixed plants](../productive-capacity/capital.md) · [Expansion](../productive-capacity/expansion.md) · [Shared parts](../domestic-output/assembly.md) · [Research plan](../../frontier/industrial.md) · [Proof](../../proofs/ResearchLab/Economics/DeliveryWindow.lean) · [Code](dd_timing.py)

**Two interruptions each cut on-time output from ten units to seven. After the first, releasing the design a week earlier recovers all three. After the second it recovers none. A fee cut recovers nothing in either.** Lost output alone cannot tell a buyer which remedy to pay for. The dates can. **A buyer who must choose before knowing the interruption can still compare the two without probabilities.** The test is whether the old plan, uninterrupted, has dates for more units than its money covers.

The example is invented. The rules below it are proved. A real California grid project then shows the one record that settles whether earlier engineering helps.

## Same loss, opposite remedy

Fourteen units are ordered for the end of week four. Each needs a released design, one bought part and an acceptance slot. There are seven slots a week and unused ones expire. Money is 140, the design fee is 40 and each unit costs 10. The old plan releases the design at the start of week three. The early plan releases it at the start of week two. The part normally arrives by then too.

| Units accepted on time | Old plan | Fee cut to zero | Design a week earlier | Both |
| --- | ---: | ---: | ---: | ---: |
| No interruption | 10 | 14 | 10 | 14 |
| Slots in week four lost | **7** | 7 | **10** | 14 |
| Part arrives at the start of week four | **7** | 7 | **7** | 7 |
| Slots in week two lost | 10 | 14 | 10 | 14 |

Without an interruption the fee cut is worth four units and the earlier release nothing. Losing week four reverses that ranking. In that row the two changes together add seven units, although the separate gains add up to three.

## Four rules

Let $m$ be the most units that money, kits and orders allow. Let $D$ be the most units that dates and slots allow. On-time output is at most $\min(m, D)$. A fee cut raises $m$. An earlier release raises $D$. Each gain below is a change in this maximum.

1. **At most one of the two changes helps on its own.** An earlier release needs $D<m$. A fee cut needs $m<D$. The joint gain is at least the sum of the separate gains.
2. **No interruption raises the gain from a fee cut.** This holds for lost slots, late parts or both, on any dates.
3. **A later part never raises the gain from earlier release.** The part becomes the thing everyone waits for.
4. **For lost slots the date decides.** The table assumes the same total design work under both plans.

| When slots are lost | Gain from a fee cut | Gain from earlier release |
| --- | --- | --- |
| Before the first original release | Unchanged | Never rises |
| Once every design and part has arrived | Never rises | Never falls |
| In between, or on both sides | Never rises | Can go either way |

The rules allow staggered releases and any whole-number calendars. They compare known calendars, which is hindsight. The [choice made beforehand](#choosing-before-the-interruption-is-known) comes later.

## A test with four counts

Take one batch whose other inputs are in place before the early release. Let $S$ be the slots after the old release and $S'$ those left after the interruption. Let $E'$ be the surviving slots in the window opened by the earlier release. The interruption makes earlier release **strictly** more valuable exactly when

$$E'>0,\qquad m<S+E',\qquad S'<S,\qquad S'<m.$$

In the example $m=10$, $S=14$, $S'=7$ and $E'=7$. With only ranges for the four counts, the answer is certain exactly when the inequalities survive the worst ends. Use the highest $m$ in the second and the lowest in the fourth, the lowest $S$ and $E'$, and the highest $S'$. The size of the window in normal times drops out.

## Choosing before the interruption is known

A buyer may take **one** of two offers at the same price, fee relief or earlier release, and cannot switch later. Exactly one state from a list will occur. The goal is units on time. Let $m$ be the cap under earlier release and $m'>m$ the cap under fee relief, both after paying the price. Let $D_w$ be the old plan's date limit in state $w$.

**In a known state, earlier release does at least as well exactly when $D_w\le m$.** Otherwise fee relief is strictly better. Three results follow with no probabilities.

- **Never worse.** Earlier release matches or beats fee relief in every listed state exactly when $D_w\le m$ in all of them.
- **States nobody listed.** Let $D_0$ be the limit with no interruption. If $D_0\le m$, earlier release is never worse under **any** later parts or lost slots. If $D_0>m$ and an uninterrupted period is possible, no such claim can hold.
- **Fewest missed units in the worst state.** Earlier release does at least as well on this score exactly when $D_w\le m$ in **at least one** listed state. A state left off the list can therefore overturn a strict preference for fee relief on this score. It can never create one.

In the example $D_0=14$ and $m=10$, so earlier release can lose to fee relief. Fee relief can lose too, by three units if week four is lost. The table scores each offer over a list. Missed units are out of 14 ordered. Regret is the most units lost against the better single offer, judged in hindsight.

| States thought possible | Missed at worst, fee relief | Missed at worst, earlier release | Regret, fee relief | Regret, earlier release |
| --- | ---: | ---: | ---: | ---: |
| Normal, or week two lost | **0** | 4 | **0** | 4 |
| Normal, or week four lost | 7 | **4** | **3** | 4 |
| All four states | 7 | 7 | **3** | 4 |
| Week four lost, or part late | 7 | 7 | 3 | **0** |

**The choice depends on the list and on the score.** Swapping one possible lost week for another reverses the worst-case choice. In the second row the two scores disagree. One more funded unit can settle that. At a fee of 30 the cap is 11 and regret becomes 4 for fee relief and 3 for earlier release. Adding the late part ties the worst case, because neither offer helps there.

By rule 2 no interruption raises the gain from a fee cut. If the normal state is on the list, the regret from choosing earlier release is therefore just the normal gain from fee relief. The scores describe the offers. We have no evidence on which one an owner would use.

## What two real projects identify

PG&E answered written questions about project dates after the [July 29, 2026 transmission forum](https://www.caiso.com/documents/iso-response-to-comments-matrix-transmission-development-forum-jul-29-2026.pdf#page=6). These are **forecasts by the utility**. We chose the projects after reading the answers.

If the design is ready on day $r$ and everything else on day $s$, releasing the design $d$ days sooner makes the job ready exactly $\min(d,\max(0,r-s))$ days sooner. When each date is known only to a month or a quarter, putting the ends of the ranges into this formula gives the sharpest possible bounds.

| Project | Design | Other inputs | Job ready sooner if design is 90 days earlier |
| --- | --- | --- | --- |
| [Borden–Storey line, p. 7](https://www.caiso.com/documents/iso-response-to-comments-matrix-transmission-development-forum-jul-29-2026.pdf#page=7) | Issued for construction December 2026 | Materials Q4 2027, not all bought. State notice of construction Q3 2027 | **0 days** if material delivery does not wait for the design. **1 to 90** if it moves day for day with the design and the permit does not |
| [Wilson substation, p. 6](https://www.caiso.com/documents/iso-response-to-comments-matrix-transmission-development-forum-jul-29-2026.pdf#page=6) | Complete in 2028 | Breakers and transformers already ordered, due in 2028 | **0 to 90**. The year alone cannot say which comes last |

**One dependency changes the Borden–Storey answer.** Compare two dates and the design looks a year ahead of the materials, so speeding it up looks useless. But PG&E's [July slides, p. 16](https://www.caiso.com/documents/presentation-pg-e-transmission-development-forum-jul-29-2026.pdf#page=16) blame a four-month slip on "conductor and cable design studies needed to support material selection". That supports the second reading for at least some of the material. The written answer says no studies remain outstanding, so the two accounts need reconciling. Under the second reading the permit still caps the gain. No advance in design, however large, makes the job ready more than **183 days** sooner. If the permit waits for the design as well, the cap disappears.

**Ready is not in service.** The slides plan construction from September 5, 2029, which is 614 to 705 days after the materials are due. Service is planned for May 1, 2030. An earlier ready date helps only if an earlier construction slot can be used. For Wilson the utility attributes its latest nine-month delay to a construction sequence built around "required outage and clearance windows". Those windows are the expiring slots in our model. Neither source lists them, so **the gain in on-time service is not identified for either project**.

**For one job that is already funded, fee relief adds nothing.** Both $m$ and $D$ are then at most one, so earlier release at the same price is never worse. The bounds above show it may add nothing either. The sources do not say whether these jobs are fully funded, and neither offer was made.

A firm zero needs less. Southern California Edison says it depends on one vendor's delivery to begin construction at Serrano, [estimated for July 2030, p. 21](https://www.caiso.com/documents/iso-response-to-comments-matrix-transmission-development-forum-jul-29-2026.pdf#page=21). If that date holds and does not depend on the remaining design, neither faster drawings nor a lower design fee completes the project before then.

## What to record in every case

The same fields serve a transformer, a turbine service visit and a data center. Give each date a range and say whether it is a forecast or an event.

| Field | What it settles |
| --- | --- |
| Deadline, quality test and units ordered | The outcome being compared |
| Design release and the revision number | $r$ |
| Purchase order date for each part, and the drawing revision it cites | Whether the part waits for the design |
| Receipt date for each part and permit | $s$, and any certain zero |
| Every slot **offered**, including unused ones | $S$, $S'$ and $E'$ |
| Funded orders and the actual fee terms | $m$, to compare with $D_0$ |
| Start and end of the interruption, and what it removed | Which rule applies |

Start with the purchase order. In the Borden–Storey case it separates zero from a positive bound. Then get the offered slots. Without them a sooner ready date cannot be turned into units on time.

## How this could fail

- **Test the bridge.** Across comparable jobs, randomize earlier release and fee relief separately and together. Record interruptions as they occur. Freeze the predicted sign for each job from its calendars before counting units.
- **What would count against it.** The rules concern maximum output, and a badly run line can miss it. If accepted units exceed the bound, a date, a slot or a substitution is missing from the record. On lines that reach the maximum, a larger gain from earlier release with a late part than without one would contradict rule 3.
- **Beat the simple forecast.** Compare against two rivals. One says a day saved in design is a day saved in service. The other predicts the remedy from lost output alone. The invented table defeats the second. Only outcomes can test the first.
- **Known omissions.** An early release that brings more design errors, rework, substitution between parts, paid overtime that adds slots, partial shipments and shared crews all change the calendars. A fee cut that lets a buyer order sooner is also an earlier release and must be entered as both.

## Relation to other work

The [deadline formula](../productive-capacity/capital.md#the-deadline-test) already handled one arrival calendar. Here a second input and an interruption are added, and the gains are compared across states. The [earlier study](../productive-capacity/capital.md#two-days-and-one-design) showed that price and speed interact. The new part is which dates fix the sign. The [shared parts rule](../domestic-output/assembly.md#a-backup-part-can-be-used-only-once) covers two lines drawing on one stock and is not combined here. The [Yates turbine record](../data-centers/power-gate.md#which-2027-projects-were-already-underway) has a delivery announcement and a forecast service quarter, but no design date or slots, so this test cannot be run on it.

Shortening a project by its longest path is standard. [Luo, Jin and Ye, abstract](https://arxiv.org/abs/2404.10514) state that problem. We make no claim that the rules are new to scheduling theory.

## Verification

Run `python3 research/delivery-frontier/dd_timing.py` in the locked environment. It recomputes every number here from the [case dates](timing.json) and compares them with the [saved results](timing-results.json). Add `--check .local/delivery-frontier/v1/timing` to verify the three archived PDFs by digest and 15 passages by page.

The [tests](test_dd_timing.py) enumerate every schedule, idle time included, for 19,683 small calendars. The rules are checked on every combination of three-period calendars in a small grid. Each count compares one interruption.

| Rule | Cases | Gain rose | Gain fell |
| --- | ---: | ---: | ---: |
| Fee cut, any interruption | 181,440 | 0 | 37,215 |
| Earlier release, later part | 76,545 | 0 | 15,431 |
| Earlier release, slots lost before | 48,600 | 0 | 10,895 |
| Earlier release, slots lost after | 4,536 | 776 | 0 |
| Earlier release, slots lost otherwise | 69,336 | 4,786 | 6,320 |

These counts describe the grid and say nothing about how often such cases occur. A separate simulator moves individual jobs through 25,000 random calendars of up to nine periods and finds no violation. For the choice made beforehand, the tests compare the date rule with every schedule for each pair of states on small two-period calendars.

- [ResearchLab.DeliveryWindow](../../proofs/ResearchLab/Economics/DeliveryWindow.lean) · `accepted_iff` ties the maximum to actual schedules. `one_binds`, `joint_gain`, `fee_gain_falls`, `input_delay`, `early_loss` and `late_loss` prove the rules. `amplifies_iff`, `robust_iff`, `ready_shift` and `ready_bounds` prove the two tests. `input_ceiling` proves the firm zero. `choice_iff`, `every_interruption_iff` and `guarantee_iff` prove the choice made beforehand.
- [Studies.DeliveryWindow](../../proofs/Studies/DeliveryWindow.lean) · `normal`, `same_loss` and `window_lost` prove the example table.

**Source trail.** Local arXiv and PubMed searches on December 24, 2026 used snapshot `reading-04566c8439fd6f69` and PubMed `full-pubmed26n1767-e21942ab6af869c6`. Title searches for `"project" "crashing" "time-cost"`, `"critical path" "delay" "supply"` and `"lead time" "disruption" "expediting"` returned nothing. The abstract search `"critical path" "crashing" project` returned the one paper cited. The forum documents came from a web search for utility reports naming both engineering and equipment dates. We found no later public update for these two projects at the addresses we tried.
