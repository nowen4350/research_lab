# How fast does a lesson from another war travel?

**Four months on average can mean six days in the middle and a year and a half in one case.** [Lee and Bondar at CSIS](https://www.csis.org/analysis/learning-without-bleeding-chinas-lessons-russia-ukraine-drone-war) distinguish the first public analysis in China from signs of implementation. Their average reproduces. It is fragile as a forecast of either event.

## Reconstructing the figure

We read all 15 UTC dates from the public [figure data](https://public.flourish.studio/visualisation/30438711/embed) and compared the pattern with [Figure 1 and its notes](https://csis-website-prod.s3.amazonaws.com/s3fs-public/2026-10/261007_Bondar_Chinese_Drones_Fig1.jpg?VersionId=SXbZcBt4NOl3X0wNXodyrXoXR6ftDl2r). The table follows the plotted row order. Intervals use the first observed appearance as day zero. These are historical reporting intervals. No sensitive performance or location data are needed.

| Row | Days to Chinese analysis | Days to public training or hardware evidence | Days between the two reports |
|---|---:|---:|---:|
| 1 | 43 | 1,054 | 1,011 |
| 2 | 6 | 410 | 404 |
| 3 | 528 | 958 | 430 |
| 4 | 1 | 136 | 135 |
| 5 | 2 | 338 | 336 |
| Median | **6** | **410** | **404** |

The publication mean is 116 days. One case contributes 528 of the 580 days, or **91%**. Leaving out a single case yields means from 13 to 144.75 days. The second endpoint averages 579.2 days. Four cases fall within 120 days for analysis, two take under a year for the second endpoint. The database of publications is broader than these five selected cases. Do not treat it as five random trials or as evidence about how often implementation fails.

There are substantive date choices. The first row starts from recovered material. The figure note gives a later date for first combat use. The last row's note distinguishes a later flagship assessment from earlier writing. Dates assigned to approximate periods can make a difference of days meaningless. Both public series could follow earlier private work. Military organizations can develop similar ideas independently. [RAND’s discussion of methodology, PDF pp. 11–12](https://www.rand.org/content/dam/rand/pubs/research_reports/RRA3100/RRA3141-4/RAND_RRA3141-4.pdf#page=11) also distinguishes public commentary from evidence about senior decisions.

Giving away all research software would not mechanically remove the 404-day median gap. Some work can happen in parallel. A faster first publication can even lengthen the measured interval without changing when a product works. Test for a change in the date of independent acceptance instead.

## What actually crossed borders?

The direction matters. [The UK government in October 2022](https://www.gov.uk/government/news/uk-sanctions-iran-over-kamikaze-russian-drones) already attributed Iranian production of systems used by Russia in Ukraine. Shared ancestry alone cannot establish a later return of know-how from Russia to Iran. [CSIS discusses reports of cooperation](https://www.csis.org/analysis/time-confront-escalating-russia-iran-intelligence-cooperation). Establishing that a particular outcome resulted from that learning would require a dated change and evidence that it came through that channel. The larger claim about autonomous systems improvising reliable new missions has no validation here.

There is firmer public evidence of defensive learning in the other direction. In March 2026 the UK [reported British and Ukrainian specialist support in the Gulf](https://www.gov.uk/government/news/ukraine-defence-partnership-set-to-boost-global-production-and-national-security). In a **separate** UK agreement we can check the distance between a commitment and public evidence of production. The dates below measure statement to statement, never factory lead time.

| Date | Days from announcement | What the UK publicly said |
|---|---:|---|
| [10 Sep 2025](https://www.gov.uk/government/news/groundbreaking-ukraine-tech-sharing-agreement-to-deliver-drones-and-support-jobs) | 0 | Announced a jointly developed defensive product and a future volume target |
| [20 Nov 2025](https://www.gov.uk/government/news/octo-puss-ukrainian-battlefield-equipment-set-to-go-on-display-in-downing-street) | 71 | Expected mass production later that year |
| [9 Jan 2026](https://www.gov.uk/government/news/uk-accelerates-200-million-of-funding-for-deployment-to-ukraine-as-air-defence-support-stepped-up) | 121 | Said production would begin that month |
| [26 Feb 2026](https://www.gov.uk/government/news/new-drone-factory-opens-in-suffolk-to-boost-ukraines-armed-forces-against-russias-war) | 169 | Reported production had begun, still described volume as a goal |
| [17 Mar 2026](https://www.gov.uk/government/news/uk-ukraine-joint-statement-enhanced-security-and-defence-industrial-collaboration-declaration) | 188 | Joint statement confirmed licensed production arrangements |

The February statement describes a different factory in its headline. The relevant evidence is a separate sentence about the licensed product. The November and January descriptions differ in scope. This sequence does not identify the first unit date, an achieved monthly rate, a delivered quantity or a measured effect in the Gulf. Several announcements by one government are dependent evidence.

## A game of cheap demonstrations

Here is one way cheap software could **slow procurement**. A civilian buyer publicly commits to declining, accepting a demonstration, or paying one per applicant for an independent acceptance test. A supplier knows whether it can perform. It applies if its expected private benefit exceeds its preparation cost, otherwise it stays out. The buyer observes only the evidence permitted by its chosen rule. Assume the published rule binds and a representative supplier is capable with probability 0.4. This is an illustrative prior.

- The supplier receives six per acceptance. Capable and weak suppliers pay two and seven respectively times a common preparation price. Either can pass a demonstration.
- The buyer nets six from a capable acceptance and loses eight on a weak one, before test cost. A capable supplier always passes the independent test. A weak one passes with probability p. Both sides know p. No applicant means no test cost.
- The buyer maximizes expected payoff before seeing the private type. Ties favor declining, then the demonstration. After preparation becomes cheap enough for both types to enter, a demonstration may lose its ability to separate them.

| Preparation price | Weak pass chance | Demonstration | Independent test | Best choice |
|---|---:|---:|---:|---|
| 1 | 0 | 2.40 | 2.00 | Demonstration |
| 0.1 | 0 | −2.40 | 2.00 | Independent test |
| 0.1 | 0.2 | −2.40 | 0.44 | Independent test |
| 0.1 | 0.4 | −2.40 | −0.52 | Decline |

At the cheap price the weak supplier enters the independent test when 6p > 0.7. Once both enter, the test is worth 1.4 − 4.8p to the buyer. **At or above 7/24, the buyer declines.** If cheaper software also makes the weak firms capable, that prediction can reverse. With both entering, a demonstration alone pays for itself when more than 4/7 can perform. If firms could renegotiate or post enforceable warranties, the choice set would change too.

For a field test, count unsolicited offers, paid evaluations, withdrawals, independently accepted deliveries and repeat orders at fixed terms before and after a change in preparation cost. A rise in successful handovers at unchanged evaluation expense would weaken the congestion explanation. The [industrial bargaining study](shifting.md) covers a related choice when an alternative is still being qualified. None of these examples estimates war probabilities.

## Replay

Run `just verify-spillover` for [the five rows and the game](spillover.json), [calculation](spillover.py) and [tests](test_spillover.py). Run `just verify-spillover-data .local` for [nine archived inputs](spillover-files.json) in `.local/spillover/v1/`. The figure file verifies the dates. The still image is hash-checked. We verified the linked CSIS and RAND discussions on the web. Direct retrieval of the article and RAND PDF returned 403, so replay does not check their prose. [Dependencies](../../frontier/lineage/spillover.json).

Local searches used PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, both abstract indexes, all years, newest first, four displayed per query. Queries `"Ukraine" "Iran" drones`, `"military innovation" "Ukraine"` and `"UAV" "Ukraine" diffusion` returned 1, 0 and 0 records. None supplied transfer dates. The figure and the UK sequence were chosen after reading them. The latter uses easily accessible English releases, with no claim to exhaustive coverage.

[Release spillover-v1](../../releases/spillover-v1.json) pins this calculation. Run `just replay spillover-v1 spillover`, `just replay spillover-v1 spillover-data` and `just replay spillover-v1 knowledge` with the pinned environment and inputs.
