# How much US work gets cheaper if desk tasks cost a thousandth as much?

**Two definitions of desk work each cover about a quarter of US annualized wages. Only 14% meets both.** In legal services they imply direct savings of either **$38.94 or $6.18 per $100 of output**. In computer systems design they give **$39.26 or $47.22**. The choice of tasks matters more than the national totals suggest.

This exploratory 2023 comparison holds quality and volume fixed. First price **every** task in selected occupations at 0.1% of its old cost, with no new overhead. Then limit the hours, add review and allow substitution. The test is lower total cost per accepted unit. Neither survey measures which tasks a machine can perform.

## Who earns the exposed pay

[May 2023 OEWS](https://www.bls.gov/oes/2023/may/oes_nat.htm) covers 151.85 million jobs. Multiply jobs by mean annual wage within occupation. Divide the selected total by the same product for all jobs ($9.94 trillion). This annualizes many part-time jobs at 2,080 hours and excludes benefits. Compare [CPS](https://www.census.gov/data/datasets/time-series/demo/cps/cps-basic.2023.html) usual weekly earnings on the main job, weighted separately. Neither column estimates layoffs.

| Boundary | OEWS jobs, millions | Annualized pay | CPS workers, millions | CPS weekly pay share | CPS hours share |
|---|---:|---:|---:|---:|---:|
| [Software developers](https://www.bls.gov/oes/2023/may/oes151252.htm), 15-1252 | 1.66 | 2.30% | — | — | — |
| Core | 35.04 | 25.69% | 32.26 | 25.34% | 22.90% |
| Wide | 73.70 | 58.60% | 77.92 | 63.74% | 55.29% |
| Computer work with little handling or public service | 26.04 | 24.73% | — | — | — |

**Core** includes business and finance, computer and math, legal and administrative support (SOC 13, 15, 23, 43). Think reconciliation, code, legal drafting and records. **Wide** adds management, engineering, science, education, media and arts, and sales (11, 17, 19, 25, 27, 41). This deliberately includes field work, teaching and cashiers while missing some paperwork in care and production. Removing management, education and sales cuts wide CPS pay exposure to **32.35%**.

The core and wide OEWS bills are $2.55 trillion and $5.83 trillion before the cut. Of 144.57 million weighted CPS workers, 10.67% earned at least $2,500 weekly. They received **37.59%** of wide pay. Below $750, 33.74% of workers received **7.70%**. Weekly earnings combine hours and rates. Wide occupations covered 79.74% and 39.96% of workers in those two bands.

## Change the task test

Use [O*NET 31.1 activity importance](https://www.onetcenter.org/dictionary/31.1/csv/work_activities.html) on a 1–5 scale. Require computer work ≥4, handling objects <3 and working directly with the public <3 in **every** rated specialty of the six-digit SOC. [Developers](https://www.onetonline.org/link/summary/15-1252.00) score 4.61, 1.20 and 1.12. Lawyers score 4.00, 1.67 and 3.22. A client-facing lawyer can still delegate drafting.

Of 755 priced national matches covering 93.94% of pay, 133 pass. Only **13.98% of national pay** passes and belongs to core, or 56.54% of the passing pay. Raising the computer cutoff to 4.25 gives 21.65% nationally. Letting any specialty qualify gives 30.15%. Crediting all unmatched pay gives 30.79%. Dropping just the public-service restriction gives **46.72%**, raising the legal-services saving from $6.18 to $40.06. Importance ratings do not measure minutes.

## Where a dollar goes furthest

Apply each pay share to employee compensation in the [BEA 2023 use table](https://apps.bea.gov/industry/iTables%20Static%20Files/AllTablesSUP.zip). This assumes proportional benefits and releasable pay. For $100 of basic-price output take 100 × 0.999 × pay share × compensation/output. Compensation is one part of the bill. Purchased inputs, taxes and operating surplus including some owner income remain. For systems design the activity saving is $47.22 per $100 of output or $51.85 per $100 of compensation plus intermediates.

| US industry | Compensation / output | Developers | Core | Activity test | Wide |
|---|---:|---:|---:|---:|---:|
| Computer systems design 5415 | 59.94% | 14.42 | 39.26 | **47.22** | 59.21 |
| Legal services 5411 | 41.36% | 0.07 | 38.94 | 6.18 | 41.16 |
| Professional and technical 54, includes both | 46.53% | 3.97 | 25.34 | 26.60 | 44.11 |
| Management of companies 55 | 56.81% | 2.21 | 26.69 | 28.20 | 52.84 |
| Information 51 | 21.85% | 3.56 | 10.39 | 12.75 | 20.34 |
| Finance and insurance 52 | 28.38% | 0.97 | 16.67 | 10.10 | 27.91 |
| Computer and electronic products 334 | 47.77% | 6.00 | 16.60 | **28.47** | 39.83 |
| Manufacturing 31–33, includes 334 | 18.45% | 0.49 | 3.38 | 5.28 | 9.10 |
| Private hospitals 622 | 45.39% | 0.06 | 4.24 | 2.82 | 8.37 |

**Try to break the ranking.** [Legal services](https://www.bls.gov/oes/2023/may/naics4_541100.htm) has 94.24% core pay against 65.56% in [systems design](https://www.bls.gov/oes/2023/may/naics4_541500.htm), yet trails narrowly per dollar of output. Replace OEWS weights with CPS (1,235 and 3,026 observations) and legal leads $37.43 to $37.30. Each leads two quarters. Private employers alone give $37.45 to $37.14. Cap all weeks at the old $2,884.61 limit and systems leads $38.34 to $37.32. The core ranking is unresolved. Under the activity screen even giving legal every unmatched dollar lifts it only to $6.73.

**Factory exception.** Subtract 334 from manufacturing in both payroll and the BEA accounts before reweighting the remainder. Electronics has 5.76% of manufacturing output but 30.44% of the split activity saving. Other factories save $3.97 per $100. Recombining gives $5.38 versus $5.28 pooled.

Across **13 disjoint matches** ($29.20 trillion output, 61.48% of US compensation), the developer, core, activity and wide ceilings are **1.15%, 9.71%, 9.92% and 20.73%** of matched output. Professional services 54 leads in activity dollars ($867 billion). Across all US industries the mechanical limit even for *all* employee compensation is 29.94% of $47.42 trillion [gross output](https://www.bea.gov/help/glossary/gross-output-go). Holding the 13 estimates fixed and allowing zero through full exposure elsewhere gives **12.77–24.30%** for wide. Intermediate sales recur in gross output. Do not interpret these as GDP gains or add [upstream software requirements](scarce180.md#how-large-is-the-existing-bill).

## Could a US supplier win the order?

Illustrative electronics bids start at $120 US and $100 Chinese. Both suppliers know the specification, submit sealed bids and pass through all savings. The buyer takes the cheaper qualified, on-time offer. Applying the US industry activity ceiling gives **$85.84**. A Chinese price cut above **14.16%** preserves its lead. If only half the selected US work switches and each replaced hour needs six minutes of review, the US quote is **$104.63** even before China responds. A missing fab slot, packaging line or qualified part can exclude either bid. Match delivered quotes, review hours and capacity reservations on the same product before inferring a country advantage.

## Hours left to do

Suppose half the wide hours can move, leaving contact, approval and physical delivery. The CPS positive-hours sample contains 5.329 billion weekly hours and $177.10 billion usual pay. Within each major occupation value every hour at that group's pay divided by hours. Filling half of wide hours from cheapest to dearest or in reverse gives sharp **25.05–39.09%** shares of all pay under that restriction. Swapping one selected hour for a cheaper available one can only lower cost. Uniform halves give 32.07%. For core the corresponding range is 9.23–16.47%. Within-group sorting could widen both.

With uniform halves, buy the cheap service and spend six human minutes reviewing each replaced hour at its old rate. Wide saves **28.83% of the labor bill** at the original recipe. Human hours fall to **75.12%**, so 33.1% more completed work restores the old hours. At 50% more work, hours rise 12.7%. With half an hour of review instead, the saving falls to 16.00%.

| Substitution elasticity within labor | Labor cost left | Service volume per unit vs old | Human hours left | Volume restoring hours |
|---|---:|---:|---:|---:|
| 0 | 71.17% | 1.00× | 75.12% | 1.33× |
| 0.5 | 61.03% | 2.46× | 63.32% | 1.58× |
| 1 | 47.93% | 4.75× | 47.80% | 2.09× |

These are stress tests. With selected pay share p, hours share h, review v, price r = 0.001 + v and elasticity s, the constant-elasticity labor cost index is `C = (1 − p + p r^(1−s))^(1/(1−s))`, or `r^p` at s = 1. Conditional service demand is `(C/r)^s`. Human hours are `(1−h)C^s + hv(C/r)^s`. Each labor bundle retains its internal mix. Nonlabor inputs per unit stay fixed. With zero review and s = 1 the model requires 109× service volume, a reason to check compute and verification capacity.

**Discriminating check.** Randomize eligible client matters or integration tickets before staff choose easy cases. Hold acceptance criteria fixed, retain refusals, time reviewers and rework through acceptance and record outside purchases. Compare cost and accepted volume both with spare and fully booked reviewers. If clients require the same hours of named professional sign-off, savings on drafting alone need not increase output.

## Evidence and replay

```sh
python3 research/productive-capacity/desk.py
python3 research/productive-capacity/desk.py --json
uv run --locked --offline python -m pytest -q research/productive-capacity/test_desk.py
uv run --locked --offline python research/productive-capacity/desk.py --root .local
```

The first two use [public sums](desk.json). The last checks 19 files under `.local/desk-work/v1/` and rebuilds every cell. [Fields, hashes and probes](desk-files.json) · [extraction](desk_sources.py) · [calculation](desk.py) · [checks](test_desk.py). With `--root`, add `--emit-inputs` to print rebuilt sums.

* [OEWS tables](https://www.bls.gov/oes/tables.htm) use 2022 NAICS. [Coverage](https://www.bls.gov/oes/2023/may/oes_tec.htm) excludes unincorporated self-employment, most farming and private households. The 20 sectors sum to 10 jobs above the national estimate. Five absent or suppressed wide cells stay uncredited. The [O*NET archive](https://www.onetcenter.org/dl_files/database/db_31_1_csv.zip) mixes 911 profiles dated 2004–26. Exclude one flagged SOC, preserve specialty disagreement and use only complete detailed employment and pay pairs.
* BEA summary sheet 2023 uses V001, T005 and T018. Match private OEWS 21–23, 31–33, 42, 44–45, 51, 52, 54–56, 611 and 622 by activity. Leave agriculture, transport, housing, other mixed ownership and government gaps open. Classification vintages and benefits can shift rankings.
* [CPS layout](https://www2.census.gov/programs-surveys/cps/datasets/2023/basic/2023_Basic_CPS_Public_Use_Record_Layout_plus_IO_Code_list.txt) and [earnings change](https://www.census.gov/programs-surveys/cps/technical-documentation/user-notes/cps_2023_01.html). Pool 12 monthly outgoing groups, age 16+, earnings eligible, PWORWGT/12, PTERNWA and PRDTOCC1. Of 125,755 responses, 43,266 have allocations and 6,704 are topcoded. Use 119,838 with positive numeric main-job usual hours for time comparisons. Topcoding changed from April despite the older layout maximum. Retain released values. Quarter shifts are diagnostics, without design-based confidence intervals.
* Local first. `lab-papers --json search QUERY --scope abstract --limit 4`, newest, both sources, no year filter. Snapshots `full-pubmed26n1767-e21942ab6af869c6` and `reading-04566c8439fd6f69`. `"OEWS" "language models"` gave zero, `"occupational exposure" "language models"` three, `"GPTs are GPTs"` three, `"industry" "occupational exposure" "automation"` four. Screened arXiv 2303.10130, 2308.08776 and 2606.23633. No measured 99.9% accepted-unit saving surfaced. Exposure scores supply no coefficient here.

[Release desk-v1](../../releases/desk-v1.json) pins this calculation. Run `just replay desk-v1 desk`, `just replay desk-v1 desk-data` and `just replay desk-v1 knowledge` with the pinned environment and inputs.
