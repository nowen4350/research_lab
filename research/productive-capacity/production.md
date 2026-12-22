# When a cheaper input changes output

Both experiments use the same constraint. A team can only deliver the orders it has capacity and inputs to complete. All prices, demand responses and delivery schedules here are scenarios.

## Free coding with scarce review

Start at 100 orders for 100 each, including 40 for coding, 20 for review and 40 for everything else. One unit of review costs one. Reviewers have 2,500 units per period. At price P, demand D = 100 × (100/P)^e. Capacity C = 2,500 divided by review per order. Spending is P × min(D,C).

Set coding to zero, pass all savings through and use elasticity e = 2.

| Review per order | Price | Demand | Delivered | Spending |
| ---: | ---: | ---: | ---: | ---: |
| 10 | 50 | 400 | 250 | 12,500 |
| 20 | 60 | 277.78 | 125 | 7,500 |
| 25 | 65 | 236.69 | 100 | 6,500 |
| 30 | 70 | 204.08 | 83.33 | 5,833.33 |

For any positive price, spending exceeds the baseline only when both demand and capacity exceed 10,000/P. The [shared proof](../../proofs/ResearchLab/Economics/Capacity.lean) and [application](../../proofs/Studies/Production.lean) establish the exact boundary of 200 orders in the first row. A constant review cost of 20 leaves spending below baseline even with unlimited demand. The sharp empirical question is how reviewer time per accepted change moves at fixed quality.

The 48 scenarios vary coding, review, elasticity (0, 1, 2) and price pass-through (half or full). Quantities are continuous. Negative margins flag unsustainable prices. There is no market clearing, quality change, downstream harm or capacity investment.

## How long can copper stock cover a delay?

[De Keulenaer, tables 1 and 2](https://platform.europeanmoocs.eu/users/1000027285/EcoDesignCaseStudies/Case7-trafo-100-25.pdf#page=2) gives three historical 100 kVA transformer designs. AA′ uses 85 kg copper, CC′ 115 kg and C-amorphous 155 kg. These are design examples. They do not establish current compliance, interchangeability or a manufacturer's inventory.

Each week brings two CC′ orders and three build slots. Withhold the first three deliveries of 230 kg and restore them as one batch of 690 kg after L full weeks. Normal deliveries resume in week four. Track one stock shared by both designs. Each week, add receipts and orders, build whole units subject to copper and slots, then carry the remainder. Sum twelve closing backlogs to measure unit-weeks of delay.

| L | Peak backlog | Week 12 backlog | Unit-weeks with 230 kg opening |
| ---: | ---: | ---: | ---: |
| 1 | 0 | 0 | 0 |
| 3 | 4 | 0 | 12 |
| 6 | 4 | 0 | 24 |
| 13 | 4 | 4 | 42 |

With 230 kg, substituting two AA′ saves 60 kg, too little to finish another. With 460 kg and L = 6, five AA′ reduce delay from nine to four unit-weeks. This assumes qualification before the shock and substitution only during the first three weeks before replacement. The 24 scenarios include zero opening stock. A batch outside the horizon stays outstanding.

At constant quarter load, annual losses in kWh are 8.76 × (idle watts + full-load winding watts × 0.25²). Each AA′ adds 1,114.16 kWh a year relative to CC′ under this assumption. Five add about 5,571. A useful next test needs actual qualification constraints, load histories and the cost of delay. Industry spending shares alone cannot supply these quantities.

## Evidence to collect

A [controlled coding task](https://arxiv.org/abs/2302.06590) reported 55.8% faster completion. [Experienced developers in familiar repositories](https://arxiv.org/abs/2507.09089) took 19% longer with assistance. Different tasks and populations preclude pooling these into a price forecast.

[Image selection](https://arxiv.org/abs/2303.15319) cut images for inspection by 85% at 97% recall. [Circuit board inspection](https://arxiv.org/pdf/2312.09232#page=5) reported inline times of 20–40 seconds depending on size and roughly 50 seconds standalone including handling. Neither result establishes savings per accepted unit at equal quality. Measure labor, equipment, rework, escapes and accepted volume together.

The local title search used full-pubmed26n1767-e21942ab6af869c6 and reading-04566c8439fd6f69. Queries included “AI developer productivity” (9), “automated visual inspection” (25), “code review productivity” (1), “artificial intelligence manufacturing cost” (1), “distribution transformer copper” (0) and “transformer winding life cycle” (0). Title matches miss relevant work. The transformer sheet came from outside the snapshots.

## Replay

Run `python3 research/productive-capacity/production.py` for the grid. Keys give lead/substitution/opening or coding/review/elasticity/pass-through. Run `just verify-frontiers` for [balance and threshold checks](test_production.py) and `just verify-proofs` for Lean. All inputs are in [the model](production.py).
