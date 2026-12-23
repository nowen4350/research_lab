# What is in a Roomba, and how long does one last?

**Six of seven Roomba parts lists match the declared package weight within four grams.** The largest discrepancy on the remaining package is 221.6 g. The household studies show some robots being abandoned within six months. Among repair visits with an age, the median is five years. Neither source gives the share of robots that survive to a given age.

This extends the [magnet search](magnet-hours.md) to whole products. The parts and the service records come from different robots, so we do not divide one by the other.

## Mass by part

iRobot publishes recycling manuals with photographs and a mass for each part. The masses are manufacturer declarations. The manuals do not describe the scale or how many units were weighed.

| Package | Declared, g | Parts listed, g | Residual, g | Battery | Boards | Motor, wheel, fan and brush parts | Loose metal | Plastic |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [800 Series](https://global.irobot.com/sfsites/c/cms/delivery/media/MCPV76N7ADCZG2JKT6UO4LZZXAO4) | 4,193 | 4,193.0 | 0 | 699 | 295 | 912 | 80 | 1,651 |
| [980](https://global.irobot.com/sfsites/c/cms/delivery/media/MC5BTDIOFQQZDANJHRKVXIOP7ANU), 2015 | 4,229 | 4,229.0 | 0 | 641 | 218 | 244 | 190 | 2,622 |
| [RVC-Y1](https://global.irobot.com/da/sfsites/c/cms/delivery/media/MCZM5RXJJKV5FPNDOKU4VEUN4F7I), 2018 | 3,765 | 3,764.6 | 0.4 | 277 | 194 | 713 | 188 | 2,207 |
| [RVD-Y1](https://global.irobot.com/ro/sfsites/c/cms/delivery/media/MC7ZQGHPEKFFGVBACOACF3P577NI), 2020 | 3,545.5 | 3,549.1 | −3.6 | 235 | 182 | 772 | 166 | 1,956 |
| [RCA-Y1](https://global.irobot.com/sfsites/c/cms/delivery/media/MC7PFNTDKQGRG6ZH4S3INYNROZ74), 2022 | 3,663.2 | 3,884.8 | **−221.6** | 252 | 116 | 549 | 667 | 2,014 |
| [RCG-Y1 and dock](https://global.irobot.com/sfsites/c/cms/delivery/media/MCUBY5V2UKTBEPFHTXCAU4HMDCBA), 2025 | 3,940 | 3,938.3 | 1.7 | 276 | 113 | 470 | 626 | 2,138 |
| [RCC-Y2](https://global.irobot.com/sfsites/c/cms/delivery/media/MCMCVN7TA3KNAJPEFWGMT7BYYJCU), 2025 | 2,869 | 2,869.8 | −0.8 | 227 | 99 | 427 | 272 | 1,673 |

The [record](roomba-lifetimes.json) has all 172 lines with page numbers, and the remaining cables, rubber, textiles, foam and mixed parts. We assigned each line to one group.

- **The battery is lighter in later packages.** It weighs 641–699 g in the first two and 227–277 g in the other five. The RVC-Y1 figure includes 47 g of AA cells. Seven chosen packages do not establish a fleet trend.
- **RCA-Y1 does not balance.** Its parts exceed the declared weight by 6.0%. The detail pages and summary agree with each other, so we cannot tell which figure is wrong. Leave it out of any calculation that needs a closed balance.
- **One label is wrong.** Page 5 of the 980 manual calls 641 g "Non Reusable Cables". The photograph shows a battery pack and the comment cites the Battery Directive. We count it as the battery.
- **These are packages.** Most include a dock, cord or accessories, and the 980 counts both a US and an EU cord. RVC-Y1 includes spare faceplates. Robot-only mass is not separable for every model.
- **Assemblies stay unresolved.** Copper, steel and magnets inside motors, boards and wheels are not itemized. The 980 lists 244 g of motors and photographs four. The manuals' extractable text never mentions a magnet or neodymium.

For comparison, the [EU study](magnet-hours.md) assumed a 5,041 g robot vacuum with 607 g of electronics. These boards weigh 99–295 g. The study's category may include other electronics, so the difference is a reason to check its scope.

## Time in service

Three sources observe different events. Keep them separate.

| Source | Robots | Event | Result |
| --- | ---: | --- | --- |
| [Swiss homes, 2011](https://doi.org/10.1007/s12369-013-0190-2) | 9 | Household stopped using it by about six months | 2 or 3 of 9. The 95% limits across both counts are 3–70% |
| [Atlanta homes, 2007–08](https://doi.org/10.1007/s12369-010-0065-8) | 30 | Household gave up after technical failures | At least 1, after five months. No upper limit |
| [Open Repair Data](https://github.com/openrepair/data/tree/75b766b28335d08abcd060b68e5eb72eb886c954) to July 2026 | 1,467 repair records | Brought to a community repair event | Median age 5 years, middle half 3–6, from 516 records with an age |

**The Swiss count is disputed within the paper.** Page 15 lists two homes that had completely stopped. Page 12 says an older participant stopped completely after about three months, but page 15 counts the matching home as a sporadic user. Stopping is a household decision. The two listed homes were disappointed with the robot, and the paper does not report that either unit broke.

**The Atlanta paper names one failure and leaves the rest open.** Page 8 describes the home that gave up. It also describes a participant who stopped after a few trials because of clutter. One home left after the two-month visit. The paper gives no status for each remaining robot, so treating them all as working would invent 28 or 29 observations.

**Repair records describe robots that someone brought in.** Of 1,404 with a known outcome, 363 (25.9%) were marked end of life. Under the [Open Repair standard](https://standard.openrepair.org/standard.html) this means repair was judged impractical or uneconomic. Actual disposal is unobserved. Other vacuums had 22.7%. Applying those vacuums' rates within each provider and country predicts 344 such labels, close to the 363 seen. The 114 robot records with this label and an age also have a median of 5 years. End-of-life shares by age were 33 of 173 under four years, 51 of 221 from four to six, and 30 of 114 at seven or over.

Of 1,018 robot records with a problem description, 280 mention a battery. That is a word count and does not diagnose the fault.

Five years is therefore **not a median lifetime**. Working robots and robots thrown away without a visit are missing. Ages are missing for 65% of records, and one robot can appear twice. We found robots by words such as "robot", "Roomba" and "Saugroboter" in the vacuum category. In 60 records we read, one appeared to be a pool cleaner. Robots described only as a vacuum are missed.

## What a new cohort would show

**Everything in this section is invented.** It assumes a Weibull life with shape 2 and a median of 5 years, to test the method.

- *Growing sales make failures look young.* If sales grow 15% a year, failures seen today have a median age of 4.0 years. At 30% it is 3.4 years. The true median is 5 in each case.
- *Six months is too short.* In 300 simulated cohorts of 30 or 200 robots, none reached its median in six months. At four years, at most 3% did.
- *Eight years is enough here.* The median was reached every time. The middle 90% of estimates ran from 4.1 to 6.3 years with 30 robots and from 4.6 to 5.4 with 200.

The survival calculation accepts robots that are still working and robots that join at a known age. Treating late joiners as new can overstate early survival. A [hand-worked test](test_roomba_lifetimes.py) gives 75% instead of 50%.

## Next test

Take one model with a closed parts list, such as RCC-Y2. For every unit in a defined group, record the purchase date, run-time counter, last date seen working, retirement date and reason, and battery replacements. Include units still working. Weigh the motors and their magnets when units retire. That would join mass and life for the same design.

## Replay

The first command runs the tests using Git inputs. The second reproduces the [aggregate results](roomba-lifetimes-results.json) from the pinned repair file and checks 26 quotations and all 172 masses against ten PDFs. Some manuals require the optional `cryptography` package for standard PDF reading. The recipe uses the locally cached version 51.0.1.

```sh
just verify-robot-lifetimes
just verify-robot-lifetimes-data
```

The record gives each URL and SHA-256. Save each PDF under its source name, such as `roomba-980.pdf`. The repair data is CC BY-SA 4.0 from the Open Repair Alliance. Only aggregates are in Git.

This was an exploratory search on 22 December 2026, with no scoring. Six abstract searches of the local paper library, combining robot vacuum, vacuum cleaner, cleaning robot and service robot with lifetime, life cycle, reliability and failure, gave no matched robot cohort among the titles shown. Web searches supplied the sources above. We chose the seven packages from the manuals those searches returned and left out docks and mopping robots, so this is not iRobot's full range. A paywalled consumer survey reports robot vacuum problems, but we could not check its age data.

[Study overview](README.md) · [Magnet search](magnet-hours.md) · [Fleet results](robotics.md)
