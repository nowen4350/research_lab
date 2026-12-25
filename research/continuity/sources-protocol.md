# Does an earlier leading origin stay first by weight?

**Prediction.** The earlier leading country is still a largest partner by mass in at least two thirds of evaluable US mineral import codes in 2025.

Before querying these outcomes we read [USGS 2026](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026.pdf) including descriptions of 2025 events, national totals and the 2021–24 origin lists. We also know of export restrictions and earlier Comtrade tests for other products. This is an informed transfer across definitions, **not** an independent forecast. The codes below were chosen deliberately. They cover feedstocks, intermediates and metals. A narrower customs form need not represent a whole USGS chapter.

| HS6 | Product | Earlier named source | UN partner |
| --- | --- | --- | ---: |
| 251110 | Natural barium sulfate | India | 699 |
| 260200 | Manganese ores and concentrates | Gabon | 266 |
| 261510 | Zirconium ores and concentrates | South Africa | 710 |
| 261710 | Antimony ores and concentrates | Mexico | 484 |
| 282580 | Antimony oxides | China | 156 |
| 720293 | Ferroniobium | Brazil | 76 |
| 710691 | Unwrought silver | Mexico | 484 |
| 710812 | Other unwrought nonmonetary gold | Canada | 124 |
| 711011 | Unwrought platinum or powder | South Africa | 710 |
| 711021 | Unwrought palladium or powder | South Africa | 710 |

Take [UN Comtrade](https://comtradeplus.un.org/) reported US imports for 2025, reporter 842, annual goods, current HS, all customs procedures and transport modes, second partner world. One preview request per code. Require a positive world total, unique partners, a row for the predicted partner, fewer than 500 rows, no missing or flagged estimated net weights and the sum of nonworld net kilograms within one kilogram of world. Rank all nonworld partners, even residual categories, by net kg. Include exact ties at first. If fewer than six codes qualify, leave open. Otherwise pass if at least two thirds qualify as hits and fail below. Never treat a missing partner as zero.

Separately report switches at matched HS6 definitions from 2021–24, other metal forms and coverage failures. Missing world mass, estimated amounts, re-exports, differing country conventions, embedded content and reporting changes can all defeat a physical interpretation. This does not measure domestic consumption, final processing sites or a particular buyer.
