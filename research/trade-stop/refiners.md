# When refineries slowed, who got less fuel?

**Five of seven reporting economies retained a larger share of domestic use than of gross exports in April–June 2026.** Four of the same seven did so in July–September. Both [locked comparisons](allocation-protocol.md) pass. The second result reverses if we pool barrels. Lithuania's recorded output collapse conflicts with three crude throughput series. South Korea illustrates why a sales series can point in the wrong direction.

[Evidence](#the-country-comparison) · [South Korea](#south-korea-higher-revenue-on-fewer-tonnes) · [Lithuania](#the-lithuanian-break-precedes-the-shock) · [World oil](iran.md) · [Replay](README.md#replay)

## The country comparison

[JODI](https://www.jodidata.org/oil/support/user-guide/data-available-in-the-jodi-oil-world-database.aspx) reports physical volumes. Demand includes refinery fuel and international bunkers as well as deliveries to the inland market. A country can import finished fuels and export them again. We cannot infer the allocation inside any particular refinery.

Compare 2026 with the same quarter in 2025. From 118 reporters in the pinned [secondary file](iran-inputs.json), remove the seven Gulf producers used in the world balance and China, whose demand was already studied. Of 110 left, 53 have complete comparable second quarters and 35 meet all three prior scale floors. Require a decline in gross refinery output of at least 5% **and** 25 thousand barrels a day. The resulting seven all meet the follow-up requirements. [Code](allocation_rules.py) and [digest](allocation-lock.json) were committed in `e8b4e72` before this cross-country comparison. All ratios below are percentages of the prior year's corresponding volume.

| Economy | Q2 output | Q2 use | Q2 exports | Q3 use | Q3 exports |
| --- | ---: | ---: | ---: | ---: | ---: |
| United Kingdom | 86.4 | 94.6 | 81.2 | 98.0 | 97.2 |
| Hungary | 54.6 | 88.5 | 69.4 | 97.5 | 92.1 |
| South Korea | 82.3 | 84.1 | 76.4 | 89.4 | 92.8 |
| Lithuania | 46.2 | 94.5 | 110.8 | 95.5 | 103.4 |
| Poland | 87.6 | 94.9 | 111.8 | 102.0 | 84.6 |
| Romania | 83.5 | 97.4 | 80.4 | 91.8 | 73.8 |
| Taiwan | 86.9 | 82.4 | 74.3 | 90.1 | 104.6 |
| **Pooled barrels** | **82.4** | **88.3** | **80.3** | **93.3** | **94.3** |

The second-quarter change across these reporters was −1,177 thousand barrels a day of production and −237 of imports. Cutting exports released 505. Net additional draw from reported product stocks was only 1. The remaining +174 comprises +107 from the statistical difference and +68 from other terms including transfers and differences between stock levels and recorded flows. This leaves use down 733. Rounding affects subtraction. The [world balance](iran.md) covers different products and countries. Do not add these offsets to it.

**Would we have seen this without the shock?** Repeating the screen in nine earlier years selects different economies. Six of the eight years with five or more eligible economies also show a Q2 majority. In 2025 it was seven of seven. Using a zero percentage floor while keeping the absolute floor produces six of nine in 2026 Q2 and only four of nine next quarter. Restricting to [assessment code 1](https://www.jodidata.org/oil/database/data-downloads.aspx) leaves four of six in each quarter. The main tests use 216 code 1 and 36 code 3 cells. [These codes](https://www.jodidata.org/forum/jodi-support/what-do-colour-codes-indicate-in-jodi-wdb) summarize reporting assessments. Even the highest-rated numbers can disagree with an external measure.

The data suggest a difference in who absorbs the reduction. The test selects on declining output, which can reflect maintenance, reporting or declining demand. It cannot tell us how much the war caused or which allocation rule a buyer used. Countries trade with one another. These seven votes are dependent.

## South Korea, higher revenue on fewer tonnes

The [trade ministry's August 10 clarification](https://www.motir.go.kr/attach/down/095a2dda9c864e1d90d751f7668a1117/5eafd4e7848f92a2b96245b6494683b8/9a9db098b587ee18b321c826f3707a49#page=1) reports **21.3% lower export volume and 45.4% higher export value** for gasoline, diesel and kerosene in March–June 2026 versus a year earlier. The implied average value per volume rose 84.75%. The 50.9% value increase on page 2 covers a broader basket including jet fuel and lubricant base oils. A newspaper comparison reproduced at the top of page 1 starts in April. We use the ministry's own four-month comparison. Mix and relative price changes both enter average value.

The Korean [March 13 order, article 8](https://www.motir.go.kr/attach/down/debc2e19d8870bf491bf5e73464259e8/14b7d7dc99610823ba7b084f5df2176f/778bdbf5db9ced7c8fd52756c00bf0cd#page=4) limited ordinary gasoline, automotive diesel and indoor kerosene exports by covered businesses to the corresponding 2025 monthly amount, with adjustment authority. This is a working translation. The [October 29 announcement](https://www.motir.go.kr/kor/article/ATCL8764a1224/155119250/view) allowed a conditional diesel increase to 110% where domestic supply obligations and stock conditions were met. The [November 17 adjustment guidelines, article 3](https://www.motir.go.kr/attach/down/debc2e19d8870bf491bf5e73464259e8/96f74bd74b4920199295e24ae7e9013b/778bdbf5db9ced7c8fd52756c00bf0cd#page=1) address prior commitments and atypical prior maintenance among other cases. Article 8 on page 4 permits reconsideration. The later rules are evidence about how a limit can change. They do not establish which applications were approved during the shock.

We checked the physical direction with JODI. Add gasoline, gas/diesel oil and kerosenes, then subtract the jet subset once. These classes include more grades and uses than the order covers. The attempted UN monthly Korean tariff-line requests did not return comparable quantities. Keep this check separate from the ministry's measurement.

| March–June | 2025 | 2026 | Retained |
| --- | ---: | ---: | ---: |
| Export proxy, million tonnes | 13.288 | 10.444 | 78.60% |
| Reported use proxy, million tonnes | 11.487 | 10.282 | 89.51% |
| Export proxy, million barrels | 103.899 | 81.133 | 78.09% |
| Reported use proxy, million barrels | 89.886 | 80.694 | 89.77% |

The tonne and barrel versions share observations and conversions. A below-limit total is compatible with a month at the limit. A monthly cap can also matter if it prevents the sales increase that high prices would otherwise invite. Identifying a binding cap needs firm, month, eligible grade, exceptions and unmet orders.

[Studies.EnergyChanges](../../proofs/Studies/EnergyChanges.lean) proves `opposite`, `rounded` and `same_total`. Given the ministry's indices, a common basket and rounding to the nearest tenth of a percentage point, the unit-value increase lies strictly between 84.5% and 85%. The example uses four hypothetical equal base months and no waivers. [CheckTradeStop](../../proofs/CheckTradeStop.lean) reads the indices from [refiners.json](refiners.json). No equation infers intent from sales.

## The Lithuanian break precedes the shock

One apparent exception makes the case for checking both sides of a material balance. In Q2 Lithuania reports more exports, roughly flat use and substantially less product output. Its change in the statistical difference, 122.1 thousand barrels a day in magnitude, exceeds the 108.4 decline in reported output. It is the only selected reporting economy with a Q2 discrepancy this large relative to its decline.

| Q2, thousand tonnes | 2025 | 2026 |
| --- | ---: | ---: |
| JODI crude intake | 2,328 | 2,417 |
| Eurostat observed crude intake | 2,328 | 2,415.7 |
| ORLEN Lietuva crude throughput | 2,330 | 2,416 |
| JODI gross product output | 2,345 | 1,083 |
| Eurostat refinery output | 2,344.7 | 1,083.1 |
| Eurostat product statistical difference | 0 | −1,318.3 |

The [owner's Q2 presentation](https://www.orlen.pl/content/dam/internet/orlen/pl/en/investor-relations/reports-and-publications/financial-results/2026/2q2026/ORLEN_2Q26_EN.pdf.coredownload.pdf#page=19) reports rising crude throughput. Its [Q3 presentation](https://petrobaltic.orlen.pl/content/dam/internet/orlen/pl/en/investor-relations/reports-and-publications/financial-results/2026/3q2026/ORLEN_3Q26_EN.pdf#page=19) shows 2,552 thousand tonnes against 2,452 a year earlier, also up. [JODI primary and secondary reports](iran-inputs.json) and [Eurostat's monthly oil table](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/nrg_cb_oilm?format=TSV&compressed=true) may share national submissions.

In Eurostat, July to August **2025** saw Lithuanian product output fall from 852.0 to 377.3 thousand tonnes as the statistical difference went from zero to −406.2. Three output lines, O4652, O4661 and O4630, switch from positive values to `@C` missing entries. In April 2026 all three are zeros and in May and June all three are missing. JODI's Q2 gasoline, kerosene and LPG series show zero production. The timing and the imbalance make a reporting change plausible. We do not fill any suppressed value. Crude and product tonnes differ because of other feeds, processing and losses.

An exploratory screen flags a missing statistical difference or an absolute change at least as large as the output decline. Excluding Lithuania leaves **five of six** first-quarter comparisons and **four of six** follow-ups in the predicted direction. The pooled Q3 result still goes the other way. A corrected national product series or measured product liftings could resolve the discrepancy.

[Panel extraction](refiners.py) · [Source checks](refinery_audit.py) · [Aggregates and sensitivity](refiners.json) · [Archive and checks](files.json)
