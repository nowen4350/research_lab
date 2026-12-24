# Following a fuel pump through six recalls

**One dated correction explains a 3,572-entry discrepancy.** A second correction briefly reverses its sign. A graph that keeps just the latest value for each organization loses the explanation. This is a worked example of how the lab should handle its own evidence.

We chose equipment recall 20E-085 because [Denso’s November 24, 2021 amendment, page 2](https://static.nhtsa.gov/odi/rcl/2020/RMISC-20E085-7677.pdf) explicitly names the six vehicle campaigns that make up its total. We followed all six. They span five reporting groups. The earlier 20E-026 and other recalls are outside the denominator. The [source register](pumps-files.json) pins 29 documents. The [dated links](pumps.json) and [calculation](pumps.py) preserve each version.

## Reconcile the parent and its inputs

Compare only the campaigns already named at that stage. Use the latest dated versions we located by each report date. Those dates establish the sequence of filings. We cannot tell when a particular analyst received them.

| Supplier filing | Printed sum | Same scope with dated vehicle counts | Printed minus dated |
| --- | ---: | ---: | ---: |
| [Nov 17, 2020](https://static.nhtsa.gov/odi/rcl/2020/RCLRPT-20E085-9538.PDF) | 1,517,721 | 1,517,721 | 0 |
| [Apr 20, 2021](https://static.nhtsa.gov/odi/rcl/2020/RMISC-20E085-0872.pdf) | 2,153,866 | 2,150,294 | +3,572 |
| [Aug 11](https://static.nhtsa.gov/odi/rcl/2020/RMISC-20E085-3188.pdf) | 2,318,892 | 2,315,320 | +3,572 |
| [Aug 27](https://static.nhtsa.gov/odi/rcl/2020/RMISC-20E085-5265.pdf) | 2,350,199 | 2,357,569 | −7,370 |
| [Sep 30](https://static.nhtsa.gov/odi/rcl/2020/RMISC-20E085-1626.pdf) | 2,361,141 | 2,357,569 | +3,572 |
| [Nov 24](https://static.nhtsa.gov/odi/rcl/2020/RMISC-20E085-7677.pdf) | 2,483,801 | 2,480,229 | +3,572 |

[Honda’s March filing](https://static.nhtsa.gov/odi/rcl/2021/RCLRPT-21V215-7054.PDF) counted 628,124. [Its April 8 letter, pages 1–2](https://static.nhtsa.gov/odi/rcl/2021/RMISC-21V215-8257.pdf) removed 3,572 already included in 20V-314. Denso’s April report picked up [Toyota’s revision](https://static.nhtsa.gov/odi/rcl/2020/RMISC-20V682-4179.pdf) and used Honda’s original figure. The subsequent increments preserve that difference arithmetically. Meanwhile Subaru went from [165,026](https://static.nhtsa.gov/odi/rcl/2021/RCLRPT-21V587-6466.PDF) to [175,968](https://static.nhtsa.gov/odi/rcl/2021/RCLRPT-21V587-5927.PDF) on August 25. Denso added the extra 10,942 on September 30. The documents support both the announced-count convention and a revised-count convention for different questions. We have no vehicle identifiers to rule out other overlaps.

## Separate purchases, manufacturing and intellectual property

- **Procurement.** [Denso’s purchaser list, pages 3–4](https://static.nhtsa.gov/odi/rcl/2020/RCLRPT-20E085-4149.PDF) records seven buyers for possible use. Four share names with the five groups in the recall sum after mapping legal names to reporting groups. Ford, Mitsubishi and Magnuson appear only on the purchase side of this comparison. Chrysler appears only on the campaign side. Neither list can substitute for the other.
- **Assembly and origin.** [Toyota’s Yaris attachment, pages 1–3](https://static.nhtsa.gov/odi/rcl/2021/RMISC-21V617-5658.pdf) identifies Toyota Motor North America as the affiliated sales company and Mazda de Mexico Vehicle Operation as the manufacturer for 31,307 Yaris entries. The attachment lists Japan and the United States for pump origin. Its [summary form, page 3](https://static.nhtsa.gov/odi/rcl/2021/RCLRPT-21V617-3402.PDF) locates the named supplier in Japan. Neither splits units by pump plant. [Mazda’s separate filing, pages 1–3](https://static.nhtsa.gov/odi/rcl/2021/RCLRPT-21V875-3022.PDF) assigns 229 of 121,038 entries to that Mexican operation. We can trace **31,536 campaign entries** to the operation across two brands. This supplies no national share of value added.
- **Components.** In the five vehicle forms with structured part numbers we checked, the distinct label counts were 27 Honda, 10 Subaru, 2 Yaris, 4 Mazda and 1 Chrysler. No exact match crosses those forms. We split commas, dropped trailing drivetrain annotations and preserved punctuation. [Mazda’s earlier form, page 4](https://static.nhtsa.gov/odi/rcl/2021/RCLRPT-21V875-1378.PDF) had three labels at the same population. Toyota’s larger campaign is excluded from this part comparison. OEM identifiers can differ for compatible parts. Pump, module and assembly can be different levels of the same bill of materials. No verified substitution matrix follows.
- **Corporate control.** [Aisan’s shareholder notice, PDF pages 17 and 27](https://www.aisan-ind.co.jp/article_source/data/ja_news/files/871a20ac7efd31d9eb1f8c04d3111013d8685815.pdf) reports completion of the business transfer in September 2022, acquisition of all interests in Kyosan Denso Manufacturing Kentucky on September 1, and renaming on April 1, 2023. This is our reading of the Japanese text. Compare the [English company history](https://www.aisan-ind.co.jp/en/company/history.html) and [Kentucky listing](https://www.aisan-ind.co.jp/en/company/group/america.html).
- **Patent rights.** One purposively selected fuel-pump patent, [US10233881B2, legal events](https://patents.google.com/patent/US10233881B2/en), records Denso as assignor and Aisan Kogyo as recipient, effective April 7, 2023 and recorded June 23, reel/frame 064074/0010. This secondary index is a lead for checking the instrument. Neither ownership record identifies where the recalled pumps were made or which patent, if any, they used. Do not backdate the acquisition.

## Compare the same clock

The common quarter is the first one covered by all six retrieved series. Each link goes to the quarterly table on page 1. The later reports can revise history. The comparison describes reported cumulative counts, with unequal time since notice.

| Campaign | Population | First reported quarter | Remedied then | Report number in 2022 Q3 | Remedied by 2022 Q3 |
| --- | ---: | --- | ---: | ---: | ---: |
| [Toyota 20V-682](https://static.nhtsa.gov/odi/rcl/2020/RCLYLY-20V682-0803.PDF) | 1,525,742 | 2021 Q1 | 13.13% | 7 | 83.87% |
| [Honda 21V-215](https://static.nhtsa.gov/odi/rcl/2021/RCLQRT-21V215-9042.PDF) | 624,552 | 2021 Q2 | 39.23% | 6 | 86.53% |
| [Subaru 21V-587](https://static.nhtsa.gov/odi/rcl/2021/RCLQRT-21V587-5379.PDF) | 175,968 | 2021 Q3 | 14.76% | 5 | 85.03% |
| [Toyota 21V-617](https://static.nhtsa.gov/odi/rcl/2021/RCLYLY-21V617-9819.PDF) | 31,307 | 2021 Q4 | 3.43% | 4 | 61.02% |
| [Mazda 21V-875](https://static.nhtsa.gov/odi/rcl/2021/RCLQRT-21V875-2023.PDF) | 121,038 | 2022 Q3 | 41.23% | 1 | 41.23% |
| [Chrysler 21V-879](https://static.nhtsa.gov/odi/rcl/2021/RCLQRT-21V879-5456.PDF) | 1,622 | 2022 Q3 | 24.91% | 1 | 24.91% |

Reports count 2,039,106 of 2,480,229 entries as remedied, or 82.21%. Inspections requiring no remedy and returns to inventory can qualify. Actual pumps replaced, units produced per day, notice exposure and service bottlenecks remain unknown. Even the Honda–Mazda ranking reverses between columns. Using equal report numbers still leaves partial quarters, eligibility and customer behavior uncontrolled.

## What would establish resilience?

In [Qualification](../../proofs/ResearchLab/Economics/Qualification.lean), assume each job needs one qualified physical unit by a common cutoff, unused units can be reassigned after a disruption, and all permitted pairs are known. For every nonempty collection of jobs count the **union** of their compatible units after removing a named group. Survival of any k additional unit losses is equivalent to that count reaching the number of jobs plus k. To see necessity, remove k units from a collection with too few spares. For sufficiency apply [Hall’s theorem](https://leanprover-community.github.io/mathlib4_docs/Mathlib/Combinatorics/Hall/Finite.html) to what remains. The Lean results are `covers_iff` and `survives_iff`. Adding qualifications preserves feasibility (`more_choices`). When the verified and possible graphs are both admissible extremes, testing them identifies guaranteed and possible survival respectively (`identified`, `possible_iff`). Shared constraints on edge combinations can invalidate the latter interpretation.

[Recall](../../proofs/Studies/Recall.lean) gives a counterexample (`same_counts`, `common_failure`). Two jobs each have two choices among three units. If both can use only the same pair, losing one of that pair blocks service. If their pairs overlap in just one unit, any single loss is survivable, yet a common loss of the two outside units defeats the plan. This is synthetic. The same file checks `revise_once`, `six_campaigns` and `ranking_switch` on the campaign arithmetic. [Tests](test_pumps.py) enumerate all 2,048 small group, compatibility and loss-budget cases and test missing dates and duplicate counts. [Replay](README.md) checks the inputs.

The next useful observation is a lot-level cross-reference linking an affected component to a qualified replacement, producing facility, stock and arrival date. Trial the resulting graph against an actual accepted substitution. If a verified edge fails that test, withdraw the edge and rerun every dependent conclusion.
