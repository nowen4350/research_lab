# Does the answer depend on when the factory clock starts?

**Yes, even for the same make and model.** Take the launch quarter and the next four quarters, counting Model 3s built. A Chinese recall alone covers 144,208 domestically built vehicles in Shanghai's window. Tesla reported 94,268 worldwide in the corresponding earlier window when it launched in Fremont. Yet shifting the US window one year forward gives 329,976 worldwide, more than a broad, conditional upper bound on the Shanghai launch. These are different comparisons. Neither identifies a national productivity effect.

## Construct bounds from different records

We selected the Model 3 retrospectively because one company supplied production counts and two geographically distinct launches. The unit is a vehicle. The trim mix, production system, staff, demand, disruption, localization, methods and experience changed. There is no matching on capital expenditure or worker-hours.

**Fremont.** Tesla dates production and first deliveries to July 2017 in the [2017 Form 10-K, PDF pp. 5 and 18](https://ir.tesla.com/_flysystem/s3/sec/000156459018002956/tsla-10k_20171231-gen_0.pdf#page=18). The first five worldwide production figures are [260](https://ir.tesla.com/_flysystem/s3/sec/000156459017019158/tsla-8k_20171002-gen_0.pdf#page=3), [2,425](https://ir.tesla.com/_flysystem/s3/sec/000156459018000054/tsla-8k_20180103-gen_0.pdf#page=3), [9,766](https://ir.tesla.com/_flysystem/s3/sec/000156459018007463/tsla-8k_20180403-gen_0.pdf#page=3), [28,578](https://ir.tesla.com/_flysystem/s3/sec/000156459018016465/tsla-8k_20180702-gen_0.pdf#page=3) and [53,239](https://ir.tesla.com/_flysystem/s3/sec/000156459018023815/tsla-8k_20181002-gen_0.pdf#page=3). The sum is an upper bound for Fremont under complete reporting. It requires no estimate of exports or domestic sales.

**Shanghai.** [Tesla's 2019 Form 10-K, PDF pp. 5 and 12](https://ir.tesla.com/_flysystem/s3/sec/000156459020004475/tsla-10k_20191231-gen_0.pdf#page=12) dates commencement there to December 2019. [The earlier operating report, pp. 8–9](https://ir.tesla.com/_flysystem/s3/sec/000156459019037581/tsla-8k_20191023-gen.pdf#page=9) describes trial builds and unfinished licensing. Both dates fall within the quarter-based comparison if the trial date is October. A quarter containing launch gives the December start less regular production time than July.

The [national regulator's notice](https://www.samr.gov.cn/zw/zh/art/2023/art_73f34d736a6a4f849c52ac650dbc4d6e.html) is preserved in a [Fujian government republication, Tesla items 2–3](https://scjgj.fujian.gov.cn/zt/fjscjgyqbb/fkzs/202201/t20220120_5821274.htm). We use only the 144,208 domestic Model 3 entries. The reported production window is October 14, 2019 through December 27, 2020, 441 inclusive days. We exclude the separate 35,836 imported Model 3s and all Model S vehicles. The Chinese terms 生产日期 and 国产 denote production date and domestic manufacture here. We assume each entry represents one qualifying build and that domestic Model 3 assembly in the window was at Shanghai. The notice supplies no serial-level deduplication. It need not cover the entire factory. Its October start cautions against treating a production-range boundary as a delivery date.

**Upper bound.** Count even the first nine months of 2019, every other manufacturer in Shanghai, and every other new-energy vehicle type. The city's industrial bulletins report [8.30 万辆 in 2019](https://tjj.sh.gov.cn/tjgb/20200329/05f0f4abb2d448a69e4517f6a6448819.html) and [23.86 万辆 in 2020](https://tjj.sh.gov.cn/tjgb/20210317/234a1637a3974c3db0cc47a37a3c324f.html), around table 7. One 万辆 is 10,000 vehicles. The [2020 city briefing](https://www.shanghai.gov.cn/nw9820/20210225/39bdfa402b0d47afa687b524466b2bd3.html) repeats the second figure. It is the same series. Add 100 vehicles to each printed figure to allow a full unit of display precision. This puts the launch under **321,800**, conditional on the statistics covering all eligible Shanghai builds, including exports. Large industrial enterprises are the reporting population. Verify the plant's inclusion before using this ceiling in a forecast.

## Change just the comparison date

Use the [quarterly series](launch.json) from the company reports. The Q3 2019 report on p. 8 repeats Q3 2018 and supplies the next four quarters. On p. 9 Fremont is in production and Shanghai in pre-production. For the later US comparison we assume all reported production before Q4 2019 came from Fremont, or subtract a specified number made elsewhere. The five overlapping windows are a sensitivity analysis.

| Start | End | Worldwide Model 3 production | Versus the Shanghai launch range |
| --- | --- | ---: | --- |
| 2017 Q3 | 2018 Q3 | 94,268 | Below by at least 49,940 |
| 2017 Q4 | 2018 Q4 | 155,402 | Inside |
| 2018 Q1 | 2019 Q1 | 215,952 | Inside |
| 2018 Q2 | 2019 Q2 | 278,717 | Inside |
| 2018 Q3 | 2019 Q3 | 329,976 | Above by at least 8,176 |

A single quarter's shift loses the initial strict result. The later comparison is more fragile. Omitted early production plus invalid recall entries would have to total **49,940** to allow an early tie. Omitted city units plus later production outside Fremont or overcount would need only **8,176** to allow the later tie. Both are deterministic error budgets. As a separate check that avoids the 2019 Shanghai number, the four quarters ending 2019 Q3 total 276,737, against at most 238,700 citywide in calendar 2020 under the same coverage rule. The periods still differ.

## When does cheaper software help?

Tesla [reported](https://ir.tesla.com/_flysystem/s3/sec/000156459020000161/tsla-8k_20200103-gen_0.pdf#page=3) a demonstrated rate over 3,000 per week excluding local battery pack production, alongside fewer than 1,000 customer-salable cars produced in Shanghai by that report. [Its 2020 Q3 update, p. 9](https://ir.tesla.com/_flysystem/s3/sec/000156459020047108/tsla-8k_20201021-gen.pdf#page=9) describes changes in battery cost, sourcing and shifts. Output, installed rate and supplier readiness require separate observations. A [US assembly study](https://pubmed.ncbi.nlm.nih.gov/39285190/) examines labor intensity through a technology transition. It supplies no labor coefficient here.

[Launch](../../proofs/ResearchLab/Economics/Launch.lean) extends the [lab's investment model](../productive-capacity/expansion.md). Start a fixed ramp at the later of the design and qualification dates. All arrivals and slots are relative to that start. A delay can move the whole profile. A calendar with fixed shipping slots needs the [separate delivery model](../delivery-frontier/timing.md). Interchangeable jobs wait, slots expire and a kit goes to one unit. Pay setup and a software fee once if producing and a positive per-unit bill, all integer quantities.

Let T be the number timely and equipped, and F the number affordable. The schedule theorem `schedule_iff` gives maximum output as min(T,F). Earlier engineering and lower fees cannot reduce it (`earlier`, `cheaper`). Moving design earlier behind a qualification gate yields zero timing gain (`blocked`). The exact result `overlap` shows that the gain from both changes beyond the sum of their separate gains equals

**max(0, min(new T, new F) − max(old T, old F)).**

Count ranks that were neither timely nor affordable before the changes and satisfy both constraints afterward. For example, if ten units were already timely and all ten become affordable, the fee cut alone explains all ten. The interaction is zero. For a fixed line this interaction is nonnegative. With a choice of projects it can be negative. If the same project wins both single-change scenarios the interaction must remain nonnegative (`common_winner`).

[FactoryRamp](../../proofs/Studies/FactoryRamp.lean) illustrates the difference. The deadline is two periods, the budget 20, and variable cost 1. Design moves from period 1 to 0 and the fee falls from 10 to zero. One line with a setup of 10 and slots only in its second period needs both changes to gain ten units (`complementary`). Instead let the buyer choose between a fast line with that setup and a slow line with no setup. Either change alone gains ten units, and both together gain ten (`switch`). These are illustrative numbers. The same file proves the conditional vehicle ordering and tie thresholds (`ordering`, `ties`).

The deeper identification problem is `response_iff`. Even holding baseline output, fees, arrivals, kits, unit cost and budget fixed in a one-period construction, changing unobserved slots alone can justify **every gain from zero through the saving in unit-cost equivalents**. This is why neither country's observed ramp establishes which gains more from AI. Obtain design release, qualification, compatible kit receipts, unused acceptance slots, posted and realized fees, orders and ownership for a matched product. Check the implied deadline bound against actual acceptance before interpreting gains as income.

[Replay](README.md) verifies [14 archived records](launch-files.json), the quarter overlap, the Chinese dates and counts and both unit conversions. [Tests](test_launch.py) include 100 sets of before/after limits, 10,000 two-line menus and sensitivity to a duplicated quarter or inclusion of imports.
