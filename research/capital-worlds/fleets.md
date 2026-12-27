# A country can lead on machines and trail on machines per worker

**China had 5.74 times the estimated US stock of industrial robots in 2025. The US had 1.67 times as many per manufacturing worker.** For a free program that can run on every machine, the stock is the starting count. For its effect on the average worker the denominator matters. For building more machines the relevant observations are orders, factories and physical inputs. These are three different macroeconomic questions.

[Software and machine ages](README.md) · [Physical trade](trade.md) · [Source ledger](fleet-evidence.json) · [Calculations](vintage.json)

## Which counts can be compared?

Use the International Federation of Robotics (IFR) [industrial definition](https://ifr.org/industrial-robots), including programmable manipulators with at least three axes. The series omits most software, many special-purpose machines and warehouse vehicles without such a manipulator. Installations are attributed to the user market. [The methods, pp. 8 and 12](https://ifr.org/img/worldrobotics/Sources___Methods_WR_2025_Industrial_Robots.pdf#page=8), allow shipments for some reports and revisions. These dates need not be dates of first production.

| 2025, physical counts | Mainland China | United States | China / US |
|---|---:|---:|---:|
| Estimated machines in service at year end | 2,344,856 | 408,467 | 5.74 |
| Annual installations | 354,226 | 38,428 | 9.22 |
| Change in stock | 317,666 | 14,753 | 21.53 |
| Implied withdrawals, revisions included | 36,560 | 23,675 | 1.54 |
| Machines per 10,000 manufacturing employees | 193 | 323 | 0.60 |

[JARA's IFR table, p. 1](https://www.jara.jp/data/dl/Operational_stock_2025.pdf#page=1) supplies the stocks. Compare the [world installation totals, pp. 4–5](https://ifr.org/img/worldrobotics/Executive_Summary_WR_2026_-_Industrial_Robots.pdf#page=4), [prior China stock, p. 4](https://ifr.org/img/worldrobotics/Executive_Summary_WR_2025_Industrial_Robots.pdf#page=4), [prior US stock, p. 1](https://ifr.org/downloads/press_docs/2025-09-25-IFR_press_release_Americas_in_English.pdf#page=1), [November density release](https://ifr.org/ifr-press-releases/news/robot-density-highest-in-south-korea-singapore-and-germany) and [German edition, p. 1](https://ifr.org/downloads/press_docs/DE-2026-NOV-12-IFR_Pressemeldung_Roboterdichte.pdf#page=1). The association, translations, charts and releases repeat one underlying series. Global stock here is 5,079,078.

For these countries, [IFR, p. 12](https://ifr.org/img/worldrobotics/Sources___Methods_WR_2025_Industrial_Robots.pdf#page=12) constructs stock from 12 years of installations. It mentions a possible life nearer 15 years. Actual utilization, resale across borders, early scrapping and refurbishment can all change service. The published life rule makes the high ratio of net additions partly a mechanical consequence of small Chinese cohorts 12 years earlier. The [chart reconstruction](fleet.py) gets within 703 machines for China and 284 for the US. That checks transcription and conventions. It supplies no independent evidence for a survival curve. The [magnet study](../production-graph/magnet-hours.md) still needs complete machine inventories and working hours to retirement.

## How a denominator moved China

The [original 2023 release](https://ifr.org/news/global-robot-density-in-factories-doubled-in-seven-years/) put China at 470, ahead of the US at 295. Combine this with [the Chinese stock](https://ifr.org/downloads/press2018/2024-SEP-24_IFR_press_release_World_Robotics_2024_-_China.pdf#page=1) of roughly 1.755 million and the implied employment base is just **37.34 million**. The [2024 update](https://ifr.org/ifr-press-releases/news/robot-density-surges-in-europe-asia-and-americas/) uses newer employment data and gives China 166 with growth of 17%. That implies about 142 the year before, or 140.85–142.92 if the level and growth were separately rounded. The [next release](https://ifr.org/ifr-press-releases/news/robot-density-highest-in-south-korea-singapore-and-germany) explicitly cites the economic census.

We can nearly reconstruct the revision. Use 1,755,132 machines at end 2023 and employees in [China’s fifth economic census, table 2-3](https://www.stats.gov.cn/english/PressRelease/202412/t20241226_1957902.html) ([Chinese edition](https://www.stats.gov.cn/sj/tjgb/jjpcgb/qgjpgb/202605/t20260508_1963639.html)). Manufacturing legal entities employ 104.815 million. That gives 167.45 robots per 10,000. Adding 18.361 million employees of self-employed businesses gives **142.49**. The separate [enterprise release](https://www.stats.gov.cn/english/PressRelease/202412/t20241226_1957900.html) has 104.814 million for its narrower label. Keep the populations distinct.

Only the broader reconstruction of these two falls inside the rounding interval. This does not identify every step IFR used. One cannot read a collapse of automation from 470 to 166 or splice the two releases to extrapolate labor displacement.

## Physical activity in autos

Compare [annual automotive installations, pp. 16–17](https://ifr.org/downloads/press_docs/Market_Presentation_WR_Press_Conference_2026.pdf#page=16) with [OICA vehicles produced, all types, p. 1](https://oica.net/wp-content/uploads/2025/11/prod-total-2025.pdf#page=1). Assigning every US unallocated installation to autos gives a deliberately unfavorable comparison for China.

| Year | China additions per million vehicles | US additions per million vehicles | Ratio | Ratio with all unassigned US in auto |
|---|---:|---:|---:|---:|
| 2023 | 2,145 | 1,154 | 1.86 | 1.32 |
| 2024 | 1,828 | 1,296 | 1.41 | 1.18 |
| 2025 | 2,285 | 1,320 | 1.73 | 1.23 |

In 2025 the numerators are 78,905 and 13,526 and the denominators 34,530,738 and 10,243,844. As a second convention, [Chinese national output](https://www.stats.gov.cn/english/PressRelease/202601/t20260120_1962350.html) of 34.778 million and the [Federal Reserve G.17, table 3, p. 8](https://www.federalreserve.gov/Releases/G17/20260218/g17.pdf#page=8) annual average of 10.18 million assemblies give 1.71. These plants can install for future lines, replacement or parts exported to other assembly locations. A shift in model mix can move both numerator and denominator. The comparison measures investment intensity. A test of domestic productivity would require tasks performed locally, hours and saleable output with matched content.

The total ratio also conceals specialization. Chinese additions relative to the US run 34.04 in electrical and electronics, 26.13 in metal and machinery, 5.83 in autos and 1.92 in food. Of the US increase of 4,260 across sectors, 2,759 came from unassigned installations. In the Chinese chart, general industry is a subtotal including several rows. Sum only general, electrical and auto for the country. Check against the [China release](https://ifr.org/downloads/press_docs/EN-2026-SEP-24-IFR_Press_Release_WR-CHINA.pdf#page=1), [Chinese version](https://ifr.org/downloads/press_docs/CN-2026-SEP-24-IFR_Press_Release_WR-CHINA.pdf#page=1) and [US release](https://ifr.org/downloads/press_docs/EN-2026-SEP-24-IFR_Press_Release_WR-USA.pdf#page=1). Counting the components twice would overstate the growth.

## Supplier group and plant location

IFR shows [55% of new installations from Chinese suppliers](https://ifr.org/ifr-press-releases/news/five-million-robots-now-operate-in-factories-globally) in 2025. Under the 12-year life rule the domestic group represents only **39.36–39.87%** of the stock. This outer interval sums rounded supplier counts and holds the published stock fixed. Broadening a three-year eligibility window by just one year changes whether this supplier group is a majority. Its share is at least 53.42% in the latest three years and at most 49.71% in four, allowing for chart rounding. Compare [the prior charts, pp. 16 and 19](https://ifr.org/downloads/press_docs/PressConference2025_presentation.pdf#page=16) with [the current ones, pp. 15–17](https://ifr.org/downloads/press_docs/Market_Presentation_WR_Press_Conference_2026.pdf#page=15). For the latest three years [reconciling both supplier groups jointly](README.md#who-can-upgrade) gives a tighter bound.

A foreign brand may offer local production, service and control. [ABB reported in 2025, p. 2](https://resources.news.e.abb.com/attachments/published/127379/en-US/39C4C431BC4D/20250702_ABB_strengthens_China_robotics_leadership_with_three_new_robot_families_EN.pdf#page=2) that it made over 90% of its robots for Chinese buyers locally. [Its earlier US announcement, p. 2](https://resources.news.e.abb.com/attachments/published/100876/en-US/CA7A8CFC2792/Press_Release_ABB_to_expand_Robotics_factory_in_US_.pdf#page=2) projected close to 90% for customers in the Americas. The [2024 opening, pp. 1–2](https://resources.news.e.abb.com/attachments/published/113579/en-US/522E327DAD30/20240313_ABB_opens_refitted_state-of-the-art_U.S._robotics_facility_reaffirming_commitment_to_US_customers_EN.pdf#page=1) reports 30% more space. The projection and square footage leave the eventual US share unknown. Neither proves local access to a controller board, a certified update or a replacement motor. A supplier list based only on [customs](trade.md) would miss much of this distinction.

A direct version of the [machine reproduction question](../productive-capacity/autonomy.md) already exists. [ABB in Shanghai, p. 1](https://resources.news.e.abb.com/attachments/published/97670/en-US/19F16D94C15A/20221202_ABB_opens_state-of-the-art_robotics_mega_factory_in_Shanghai_EN.pdf#page=1) describes robots handling parts and performing assembly operations. [FANUC, p. 7](https://www.fanuc.co.jp/en/profile/news/pdf/fanucnews2019iii_e.pdf#page=7) reports an August 2017 construction start and partial operation the following August at a location including controller work. These observations establish task feasibility and some elapsed construction time. We have no whole-factory bill of materials, share of its own replacement needs met onsite or measured time to duplicate capacity.

## Measurement check

The [ledger](fleet-evidence.json) includes queries, corpus snapshots and examples. Of 72 local abstract searches, 64 were empty. The hits did not supply comparable current fleet cohorts or utilization. The public tables and a small set of manufacturer examples were selected during exploration. [Full replay](README.md#checks) checks document digests, text anchors and the embedded chart images. Two independent transcriptions would improve on one reader checking totals, common years and country releases. The next discriminating observation is a representative cross-tabulation by supplier, controller year, cumulative service hours and output accepted after an update. A country-level count cannot substitute for it.
