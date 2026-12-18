# Why two annual grant amounts disagree

**The two ledgers disagree on about 1.2% of projects in each year.** A change of grantee shows up disproportionately often. An action in the next fiscal year can explain the arithmetic of many differences. It takes an award notice or another explicit record to say whether it corrects the earlier year.

Run `just verify-grant-amounts "$FUNDING"` using [the revised tables](../../data/funding/). [Comparison SQL](differences.sql) · [Results for both years](differences-v1.json) · [Selection of new projects](cohort.sql). This is exploratory. We considered types of applications after examining 2016.

## Where the dollars diverge

Define the difference as signed Treasury actions in the award year minus the sum of all parent R01 application costs for that core project and fiscal year. A positive number means the Treasury sum is larger. Each project enters one row of this table. Keep zero-dollar projects and negative amendments. Count applications and transactions separately before joining them.

| FY2016 application types | Projects | Treasury higher | Treasury lower | Signed difference | Sum of absolute differences |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 4,403 | 10 | 24 | −$161,579 | $1,911,001 |
| 1, 3 | 64 | 1 | 0 | $3,567 | $3,567 |
| 1, 3, 3 | 1 | 0 | 0 | $0 | $0 |
| 1, 5 | 2 | 0 | 0 | $0 | $0 |
| 1, 6 | 13 | 0 | 1 | −$73,085 | $73,085 |
| 1, 7 | 41 | 7 | 12 | −$581,692 | $821,368 |
| **All** | **4,524** | **18** | **37** | **−$812,789** | **$2,809,021** |

[NIH's dictionary](https://report.nih.gov/exporter-data-dictionary) identifies 1 as new, 3 as additional support, 5 as a continuation and 7 as a change of grantee institution. We leave 6 as the observed code. For 53 of the 55 differences the Treasury action codes within the year were exclusively `A1`. One project had `A1` and `B1` and another had `A1` and `EX`. Only one of the 55 had multiple recipient identifiers in that year's transactions.

The [original calculation](README.md#follow-the-dollars-once) compared new applications alone, then all parent applications. The second definition introduced exactly one discrepancy. It was the largest, $435,772. The original amount matched Treasury and adding a type 7 application created the entire gap. This identifies what changed in our sum. It does not establish that the cost is duplicated or either provider made an error.

## Does it recur?

| Cohort | Differences | With a type 7 application | All others | Median absolute gap | Signed difference |
| --- | ---: | ---: | ---: | ---: | ---: |
| FY2016 | 55 / 4,524 | 19 / 41 | 36 / 4,483 | $13,016 | −$812,789 |
| FY2019 | 60 / 4,902 | 16 / 39 | 44 / 4,863 | $29,548.50 | +$2,317,726 |

In 2019, 41 differences were positive and 19 negative. The sum of absolute differences was $4,227,148. The sign of the net difference reversed. The concentration among institutional changes recurred. A uniform upward or downward correction would be hard to defend.

## What is in the adjacent years?

We looked one fiscal year in each direction within NIH for the same project and award. No differing project had actions for the prior year. We found next-year actions for 54 of 55 in 2016 and 59 of 60 in 2019. An offset is a signed amount that would exactly close the gap if added. The annual total includes all actions on that award during the neighboring year.

| Matching offset | FY2016 gaps | FY2019 gaps |
| --- | ---: | ---: |
| A single action only | 28 | 25 |
| Annual total only | 1 | 1 |
| Both tests | 3 | 1 |
| Neither | 23 | 33 |
| **All** | **55** | **60** |

Of the 31 and 26 single-action matches, 29 and 25 respectively also had a recipient identifier from the award year. The remaining gaps with neither kind of match total $571,868 and $2,773,857 in absolute value. We made **zero changes** to the fiscal-year totals.

The next check needs amendment notices or another record tying a specific action to the original budget period. Test the date, recipient and referenced award period before attributing a cause. A repeat award of the same size could also give an exact match.
