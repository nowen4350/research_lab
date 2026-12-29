# How much does a court aggregate reveal?

[Study](objection-supply.md) · [Plant model](objection-mills.md) · [Candidate and swap checks](objection-reserve.json) · [Monthly evidence](objection-cargo.md) · [Sensitivity certificates](objection-cargo.json)

## The quantity in dispute changed

In the [public 2024 Court of International Trade opinion, pp. 5–11](https://www.govinfo.gov/content/pkg/USCOURTS-cit-1_21-cv-00015/pdf/USCOURTS-cit-1_21-cv-00015-3.pdf#page=5), California Steel Industries (CSI) originally brought 170 slab requests from 2018. The court uses 5348 as representative. U.S. Steel opposed each with a full individual response. The [seller's letter](https://downloads.regulations.gov/BIS-2018-0006-13393/attachment_2.pdf#page=4) expressly disputes the size of the **sum**. In rebuttal CSI specified 2.3 million metric tonnes across sources without identifying a unique way of dividing it. The same exchange describes a 9,000–14,000 t monthly contract range. The parties disagreed over who limited volume, how much more was available and when.

The legal question differs from capability in an empty factory. [Pages 27–31 and 38](https://www.govinfo.gov/content/pkg/USCOURTS-cit-1_21-cv-00015/pdf/USCOURTS-cit-1_21-cv-00015-3.pdf#page=27) remand 31 denials from 2018 totaling **1.373 Mt** over the treatment of timely supply. The opinion sustains 162 other denials, including the remaining contested 2020 cases. This finding neither proves physical impossibility nor identifies a purchase obligation. The dates in p. 30 n. 23 are exceptionally useful. The 31 submissions ran from April 29 through May 8 and the corresponding objections from June 14 through July 5. ECF 103 Appendix 1 and ECF 144 Annex 1 are cited but I could not recover an authenticated item list from the accessible court and public archive sources. No paid docket access was used.

### Even a real contract is ambiguous

Take a hostile reading of the correspondence. Suppose 14,000 t is a hard cap on all deliveries from this seller until October 1. Credit four full months including partial June. A uniform call on 1.373 Mt needs 210,652 t in 56 days. Only 42,000 t could arrive by August 30 even spreading sales over three full monthly allowances. Yet **one** of 45 equal installments needs only 30,511 t, which fits the latter cap.

With a day-80 first installment, even the July 5 start needs two by October 1, or 61,022 t versus the generous 56,000 t ceiling. Day 56 raises this to 152,556 t, day 100 permits zero before October. Reducing the day-80 call by about 8.2% clears this particular two-installment constraint. [The opinion, pp. 9 and 30](https://www.govinfo.gov/content/pkg/USCOURTS-cit-1_21-cv-00015/pdf/USCOURTS-cit-1_21-cv-00015-3.pdf#page=9) gives reasons the hard cap itself may be wrong. Existing sales and new incremental orders might also draw on the same allowance. The calculation is intentionally generous by allowing the whole range to be redirected.

## What the archive can match

The four codes have 269 CSI postings through the old cutoff. Removing 96 Brazil cases and three outside the court filing dates gives 170 candidates totaling 5.536 Mt. [The quota change effective June 1](https://www.govinfo.gov/content/pkg/FR-2018-06-05/html/2018-12140.htm) and the opinion motivate this screen. A count match is insufficient evidence of an exact crosswalk. There are 140 native U.S. Steel matches here.

Restrict to the early filing dates, non-Brazil origins and affirmative U.S. Steel record. Now 143 candidates, 139 with directly matched full responses and identical chemical ranges, come from Japan and Mexico in **7207120050** and **7224900055**. They total 4.954 Mt. With width relaxed, the [directory screen](objection-mills.md#independent-equipment-and-restart-test) puts 49 on Granite only (727,000 t), 27 on Mon Valley only (1,384,000 t) and 67 on either Gary or Granite (2,843,000 t). All Granite-only candidates are Japanese and all Valley-only ones Mexican.

[Exact counting](objection_bundle.py) uses a generating function with one factor per filing, choosing either zero or that filing's integer thousands of tonnes. Extract the coefficient for 31 choices and 1,373 thousand tonnes. Recompute by class with polynomial coefficients packed into integers wide enough to avoid carries. Small samples are checked against enumeration. **16,953,659,973,413,105,596,121,368,381** combinations survive the two constraints. This broad menu admits different decision flags and multiple possible alternatives for a purchase. It tests the information in the aggregate and leaves legal interchangeability open.

For any 45-installment day-80 schedule with tenders in the objection period use two brackets. The **inner** schedule starts production July 5 and uses June 14 to set deadlines. The **outer** starts June 14 and sets deadlines from July 5. They shrink or expand every possible window. For a fixed historical output schedule, check the cumulative production through each installment's deadline. Assign all flexible work to Gary for a sufficient test. It can take even the whole 1.373 Mt on these assumptions. For an upper count rule out any overload of a unique site under the outer schedule.

| Eligibility on a common denominator of all mass and count matches | Sufficient share | At most possible |
| --- | ---: | ---: |
| Corporate routes, width relaxed | 24.935% | 45.522% |
| Also enforce directory widths | 16.836% | 30.623% |
| Also require directly matched chemistry and response | 6.155% | 11.382% |
| Instead use literal named sites and matched replies, relax widths | 0.00645% | 0.00645% |
| Corporate routes, width relaxed, slower restarts | 4.139% | 13.002% |

These are counts under the smooth production convention and alternative information filters. **No sampling law is assumed.** CSI could select the very orders that were hardest to replace. A rejected set could also fit under another allocation of historical output. The next tests let background output move.

## One substitution flips feasibility

Construct two [explicit portfolios](objection_exchange.py) of 31 old denied filings, both including 5348 as a constraint for this exercise. Both include two receipt dates, each distinct combination of code, chemistry and three dimensions at most once, native full U.S. Steel replies with chemistry matching, and width-compatible corporate routes. No assumption is made that the representative filing was actually retained. For each filing use its face quantity and 45 equal installments. Both portfolios total 1,373,000 t.

They share **30 filings**. One Mexican 125,000 t application changes from 225 mm to 200 mm. Except for identifiers and requested thickness, the two selected submissions agree on the entire extracted buyer record. All extracted bulk responses and the available native Nucor and U.S. Steel replies also agree after dropping references. No equality is imputed on protected contents, omitted text or actual material qualifications. Only the distribution of the two technical routes changes. A simple count, trade-value proxy or coded decision panel loses this distinction.

| Quantity test | More flexible set | More restrictive set |
| --- | ---: | ---: |
| Valley-only t | 550,000 | 675,000 |
| Time given | Inner | Outer |
| Valley-only installments due by year end | 19 | 16 |
| Valley-only t required during 2018 | 232,222 | 240,000 |
| Maximum 2018 residual t | 235,868 | 235,868 |
| Best joint service factor | **1.01570** | **0.98278** |

The check allows historical production to move around the calendar subject to the annual plant and firm quarterly restrictions. The 2018 Valley inequality is especially simple. Even with **all** its residual available after release, annual headroom is at most (2,900,000 − 2,640,000) × 0.90718474 = 235,868 t. The joint parcel program reaches the cut ratio and a separate flow verifies the resulting capacity ledger. Hence one set can be served at every date assignment using a feasible background schedule. The other cannot be served at **any** date assignment or permissible background schedule. Each individual order can be served. These existential and universal statements have different quantifiers.

Even this strong counterexample is fragile as evidence of a real shortage.

- The cut misses by 4,132 t. A common call below 98.28%, moving at least 11,621 annual tonnes off Valley under this timing, one fewer early installment, or roughly 4,555 more net tons of annual nameplate removes that specific rejection. The aggregate schedule passes if the changed lot can use Gary too, the start moves to August 1, or only the annual deadline binds. Accelerating the first delivery to day 56 can defeat the easy case.
- With **two** substitutions, 29 common filings and the same core receipt, posting, product, origins, quantities, shortage, time and disposition fields, a change from 504,000 to 729,000 Valley-only tonnes yields factors 1.1084 and .9100. It misses by 23,332 t. The two substitutions do not preserve the full native projection.
- A second one-substitution example changes 285,000 to 410,000 t. It separates cases for the smooth output profile but fails as a robust shortage witness. The supposedly hard case can attain 1.618 with reoptimized background activity.
- The 27 thin records name Dravosburg. [U.S. Steel 2018, PDF p. 50](https://www.ussteel.com/documents/40705/43725/USS-Form-10-K-2018.pdf#page=50) places the slab route at Braddock and sheet finishing at Irvin, West Mifflin. The [EPA mill inventory, PDF p. 391](https://www.epa.gov/sites/default/files/2015-10/documents/iron-steel_dd-vol_1_1982.pdf#page=391) associates Irvin with Dravosburg. Corporate access to the integrated works is plausible. Treating only the explicitly named slabmaking sites as available removes all 27 Valley-only routes. An alternative thin caster, tolerance waiver or interplant transfer can restore feasibility.

### Sensitivity to annual rates

The fixed one-substitution result reverses under plausible measurement choices. Give Mon Valley 2.541 Mt/year as in the later caster directory and the original easy case fails even with outer dates (factor .747). At 2.95 million net tons/year, the upper rounding stress on the works figure, even the original hard case fits (1.172). These are alternative ceilings. Rounding an annual rate, rating a caster and measuring sustained throughput are different operations.

The [interval test](objection_range.py) asks a weaker but more defensible identification question. At each gross capacity between 2,541,000 and 2,676,195 metric tonnes, **does there exist** a two-substitution pair with opposite feasible decisions under that same capacity? Yes. Four adjacent intervals cover the continuum. The pair can differ by interval. The respective easy/hard Valley subtotals in thousands of tonnes are 344/569, 475/700, 530/755 and 630/855. Each retains 29 common applications. The original stricter one-substitution match alone does not furnish this coverage.

At each lower endpoint verify the inner dispatch with late restarts and both signs of a 500-net-ton Valley output error offset at Gary. Convex combinations cover intermediate errors. More gross capacity preserves feasibility. At each upper endpoint the outer 2018 inequality fails even for favorable output rounding. Reserve another 250 t on both comparisons. A fixed four-substitution pair works across the whole range but includes two old pending records on each side. That relaxation weakens its legal interpretation. The records discriminate far less than an exact production schedule would.

## Two external checks on the docket arithmetic

**California Steel, April 2020.** [The court, pp. 12–13 and 31–32](https://www.govinfo.gov/content/pkg/USCOURTS-cit-1_21-cv-00015/pdf/USCOURTS-cit-1_21-cv-00015-3.pdf#page=12) gives 23 filings and 425,000 t. Here the seller explicitly addressed the combined volume. The [restart test](objection-restart.md) checks this against production over 92 possible windows. The later challenge retained 14 totaling 278,800 t. Page 32 n. 25 corrects actual 2019 purchases to 317,000 t. Prior purchases are evidence against zero willingness to sell, without identifying incremental availability in 2020.

There are 56 portal requests, 32 withdrawn and 24 denied. The 24 total 425,000 t. Restrict to U.S. Steel-linked cases and 23 total only 373,000 t. The missing link is a 52,000 t case whose earlier status still shows an open objection window. No deletion of one from 24 can reproduce both court totals. There are 2,589 subsets matching 14 and 278,800 t among the 24 and 1,973 among the 23. The 2020–21 national two-code Japan consumption total of 56,205 t, even 65,877 t across the broader headings, cautions against equating applications to realized imports. Neither the snapshot nor an entry tape establishes the missing decision file.

**NLMK, July 2020.** Here the [court identifies all 26, pp. 3, 10, 18 and 21–22](https://www.govinfo.gov/content/pkg/USCOURTS-cit-1_21-cv-00507/pdf/USCOURTS-cit-1_21-cv-00507-2.pdf#page=21). All 26 request IDs match July 15 portal arrivals and all are denied, with three named objectors each. The amount once is 1,399,999.998 t, versus 4,199,999.994 t when counted per objection. The [court, p. 18 n. 15](https://www.govinfo.gov/content/pkg/USCOURTS-cit-1_21-cv-00507/pdf/USCOURTS-cit-1_21-cv-00507-2.pdf#page=18) describes 60% or 100% answers from one firm that Commerce did not treat as sufficient given the absence of merchant slab sales. Even giving all qualifying Russian imports from July 2020 through July 2021 inclusive to these requests, at most **748,030 t** match the four codes. Two cells have no recorded supply. Across both complete years the maximum is 1,329,538 t. The implication concerns matched imports. A tariff that deters purchases can itself depress observed entries.

### Why the later portal cannot resolve every discrepancy

Commerce's [December rule, 85 FR 81065, response (d)(2)](https://www.govinfo.gov/content/pkg/FR-2020-12-14/html/2020-27110.htm) mentions about 19 million metric tonnes over the preceding year. [The portal audit](objection_portal.py) observes 142,200 steel requests from June 13, 2019 through December 2020. For receipts in the year through November 30, 33,162 opposed requests total 21.140 Mt once, 29.060 by distinct name and 29.531 across marks. Using all admissible dates of response gives 21.964–22.358 Mt once. Across **203** complete yearly windows the lowest must-include total is 20.007 Mt. These are later snapshots. Their failure to hit the approximate number does not establish an error by Commerce.

All 8,729 multi-name cases carry a common date set across names. Treat those as registry dates of uncertain meaning. Among 624 requests initially marked objection window open, 341 are subsequently denied. The observation process can lose individual protest times and late protests. A same-day list is weak evidence on who moved first. See the [behavioral test](objection-game.md) for what that limits.
