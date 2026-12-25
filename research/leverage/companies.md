# Which company actually appears in the record?

**Jinan Jingzheng Electronics** has the strongest recent match across the three name sources here. One mainland recipient identifier, one prime and one prime award, with two positive reports in different fiscal years. The wording is consistent with the company's products. Performance is coded in the US. That last fact alone makes "imported from China" an unsupported inference.

A supplier record establishes a reported commercial connection. Ownership, product origin, delivery, authorization, recurring dependence and political direction each need additional evidence. We found no basis in these data for alleging espionage or misconduct by the matched firms.

## Count the reports three ways

We extended the [earlier Treasury review](../production-graph/procurement.md#breadth-in-the-reported-network) with a dated ownership and trademark check. Same [16 annual archives](../production-graph/years.json), 2,323,335 reports under Defense-awarded prime contracts, FY2011–26, using the vintage's recipient identifiers even for older actions. The observation is an action reported by a prime. Subaward number, recipient identifier and prime award key define a comparison key, not a unique shipment. The last year is provisional.

| Mainland address in the file | Reports | Comparison keys | Recipient IDs | Prime awards | Prime IDs |
| --- | ---: | ---: | ---: | ---: | ---: |
| All years | 111 | 82 | 27 | 68 | 22 |
| Positive amount and Defense funding | 106 | 81 | 27 | 68 | 22 |
| FY2023–26 | 18 | 13 | 8 | 5 | 5 |
| FY2023–26, positive and Defense funded | 13 | 12 | 8 | 5 | 5 |

See [the aggregate](companies.json) and [rebuild](companies.py). Mainland means CN or CHN in subawardee country with a 12-character uppercase alphanumeric UEI. Hong Kong, Macao and Taiwan are separate. Funding and awarding agency are separate filters. Only three of the 13 recent reports in the last row record performance in China. Ten record US performance. A delivery destination, site and bill of materials cannot be recovered from these codes. [Reporting thresholds and exceptions](https://www.acquisition.gov/far/52.204-10) and missing lower tiers prevent extrapolation to the whole Defense supplier population.

**Qingdao Jinhuanghai Container** alone contributes 44 older reports, 43 awards and one prime across three fiscal years in FY2011–14. Of these 41 use a container term. An old concentration of reports can dominate a search long after the period ends. Across all 27 identifiers in the earlier screen, none had reports both in multiple years and with multiple prime IDs. Neither observation rules out continued supply through another route.

## Two names out of 26

Uppercase each name and keep A–Z and 0–9 only. Drop empty keys and keep legal suffixes. This leaves 26 distinct nonblank labels. Compare with 763,278 [trademark filings](../../data/collections/trademarks-v1.json) with original applicant role 10, Chinese address and nationality, and entity codes 03, 09, 10, 11, 16 or 99. The 467,012 owner keys include miscellaneous code 99. Compare separately with 2,706,519 unique application IDs in the [2021–25 first-applicant mirror](../material-paths/history.md), with the last partition incomplete. The same two labels match both screens, across three trademarks and six patent applications. We knew both names from prior analysis. This is a cross-check on an existing sample, with no estimated recall.

| Label | Reported connection | Independent check | Where the inference stops |
| --- | --- | --- | --- |
| Jinan Jingzheng Electronics Co., Ltd. | Two FY2025–26 reports with wafer, substrate and crystal language. Both identify the recipient itself as parent. | NANOLN applications 86025553 and 86238023. The latter mentions lithium niobate. One application match. Compare [US 2023/0059629 A1](https://patents.google.com/patent/US20230059629A1/en), [the producer's catalogue](https://www.nanoln.com/ABOUT_NANOLN.html) and [Jinan’s September 2026 notice](https://jnepb.jinan.gov.cn/col/col10507/art/2026/art_d21d310b5f52487b876d7eef738aa1af.html). | The Chinese notice records receipt of a line modification assessment. It does not certify capacity, receipt by a customer or the composition of those orders. |
| China Energy Lithium Co., Ltd. | Two foil reports on one prime award, FY2020 and FY2024. Both record performance in China. | CELKING 85822338 covered batteries, canceled September 2022. Five application matches. [US 12,519,142 B2](https://patents.google.com/patent/US12519142B2/en) independently supports lithium capability. | Two distinct recipient IDs survive. Same legal person and same manufacturing source remain open. Cancellation of a mark does not establish a plant closure. |

Counsel gives a useful false-join check. For 86025553, 86238023 and 85822338, uppercased trimmed attorney text recurs across **714, 197 and 2** applicant keys including the seeds. Alphanumeric normalization raises these to 717, 200 and 2. Allowing one additional character edit adds no further keys. A name string need not identify one attorney. Dates of representation and client relationships remain unobserved. These counts explain why our [reader](company_graph.py) never promotes shared counsel to a parent edge.

## Follow the corporate rights

The [USPTO documentation](https://www.uspto.gov/sites/default/files/ip/officechiefecon/Trademark_Case_File_Data_Documentation_31January2013_final.pdf#page=56) distinguishes owner roles from within-role sequence. The [party code table](https://www.uspto.gov/sites/default/files/products/tmdailyapp-documentation.pdf#page=36) describes both older and revised conventions. We use the recorded registrant and later role codes on specific serials. These are histories of rights to signs. A filing date cannot date a transfer of equity.

- **Dill Air Controls Products LLC.** DILL 71558285 runs from the original registrant through Eaton and DACP Acquisition to Dill Air Controls (role 47). Shanghai Baolong's [definition](https://static.cninfo.com.cn/finalpage/2026-04-28/1225208822.PDF#page=5) and [subsidiary table](https://static.cninfo.com.cn/finalpage/2026-04-28/1225208822.PDF#page=168) show a 90% interest in the US entity for 2025. In the two [equal prime windows](purchases.json), Dill had 14 and nine positive award keys, all with US origin. Its name says nothing about room air conditioning.
- **Lenovo.** THINKPAD 74526170 and 75248281 record IBM, IBM Asia Products, Lenovo (Singapore) and a Hong Kong Lenovo PC International name. No automatic merger of the last two name variants. Separately, a [2024 district court order](https://www.govinfo.gov/content/pkg/USCOURTS-txed-2_23-cv-00449/pdf/USCOURTS-txed-2_23-cv-00449-0.pdf#page=1) describes Lenovo (United States) Inc. as wholly owned by Lenovo Group Limited. The US name appears on 13 subaward reports across six awards, two primes and seven fiscal years in FY2013–25. The [December 21 registry](../../data/collections/gleif-v1.json) shows direct and ultimate consolidation of the Hong Kong group by Legend Holdings. Legend calls Lenovo a [subsidiary](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0522/2026052200045.pdf#page=1) and reports [32.95% equity](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0828/2026082800825.pdf#page=11) in June 2026. Consolidation can coexist with minority equity. The newer observations cannot be carried back to 2013. Across all positive prime categories, two FY2025 first-half award descriptions mention Lenovo absent from recipient and parent names. Neither half has a THINKPAD token. The narrower [equipment test](../production-graph/brands.md) has different exclusions.
- **Liaoning Fu-An Heavy Industry.** Nine reports across four years, one award. Five are Defense funded, four both positive and Defense funded. Four list the recipient itself as parent. The [English issuer name](https://static.cninfo.com.cn/finalpage/2026-08-28/1225516346.PDF#page=5) and [June 2026 parent table](https://static.cninfo.com.cn/finalpage/2026-08-28/1225516346.PDF#page=173) link the issuer to Fu-An Holdings (福鞍控股有限公司), with a 23.63% direct stake and a 50.84% voting block with concert parties. The second figure describes a group of voters.
- **KUKA Robotics Corporation.** Three US subaward reports on three awards, two with engineering language. The registry reports KUKA SE & Co. KGaA as direct and Midea as ultimate consolidator. Compare the US company at [item 63](https://www.kuka.com/-/media/kuka-corporate/documents/ir/reports-and-presentations/en/annual-report/annual-report-2025.pdf#page=128) with the German group's [indirect ownership](https://www.kuka.com/-/media/kuka-corporate/documents/ir/reports-and-presentations/en/annual-report/annual-report-2025.pdf#page=57). The MIDEA marks take a separate route. Five reviewed serials include a GD registrant and later Midea Group entry. [Cooling](cooling.md#follow-the-supply-agreement) checks a different subsidiary and separates manufacturing from distribution.

## The buyer relationships can predate the acquisition

The [earlier distribution study](../production-graph/distribution.md#count-relationships-once) lets us date two additional paths. The graph reads its [open ownership intervals](../production-graph/periods.json) and [counted windows](../production-graph/purchasing-results.json) directly.

| US subrecipient | Historical relationship | Reports strictly between closings | Distinct primes | Also seen before |
| --- | --- | ---: | ---: | ---: |
| Ingram Micro Inc. | Tianjin Tianhai, later HNA Technology, indirect control, Dec 2016 to July 2021 | 133 | 14 | 9 |
| Lexmark International, Inc. | Ninestar-led investors, Nov 2016 to July 2025, issuer reports control safeguards | 9 | 2 | 1 |

**Five** of Ingram's 14 primes recur across years in the window. The existing archive now names the successor Platinum Equity on **111** of those 133 reports. A current-parent search would miss the earlier relationship. Buying a distributor can put an owner in a chain where buyers already have long-standing relationships. This is a historical commercial footprint. The evidence cannot establish access to operations or instructions by a state. See the [separate 2018 purchase-card audit](../production-graph/procurement.md#what-an-audit-can-establish) for purchases under the Lenovo and Lexmark brands. That audit cannot assign those items to these specific contracts.

## Keep the contradiction

**Yangzhou Tonglee Reefer Container** appears once in FY2013, with a container term, performance in China and an AIA Company Limited Beijing Branch parent string. Item 14 of CIMC's [2012 annual list](https://www1.hkexnews.hk/listedco/listconews/sehk/2013/0424/ltn20130424809.pdf#page=179) and [2014 interim list](https://www.hkexnews.hk/listedco/listconews/sehk/2014/0916/ltn20140916169.pdf#page=137) shows 100% interests in the same English-named entity on either side of the report. A [later company page](https://www.tlc-yz.com/product/logistic-equipment-container/reefer-container/) calls it a prior operating entity. Its lapsed registry record lacks a current parent link. None of this resolves the exact action date. Preserve both statements, prefer the financial tables for their reporting dates and request dated registry history and an identifier crosswalk. The product term does not establish a refrigerated container.

The [Federal Maritime Commission's 2022 report](https://www.fmc.gov/wp-content/uploads/2022/03/ContainerandChassisManufacturingFinalReport.pdf#page=4) describes over 95% concentration in global container manufacture. That is a reason to investigate. It cannot select the maker of this item, much less today's US installed fleet. The [allocation proof](cooling.md#when-use-is-unavoidable) explains why.

There is stronger historical evidence for a different case. In 2012 the [Senate Armed Services Committee](https://www.armed-services.senate.gov/press-releases/senate-armed-services-committee-releases-report-on-counterfeit-electronic-parts) reported that approximately 84,000 **suspect** counterfeit parts from Hong Dark Electronic Trade entered the Defense supply chain. This is an attributed committee finding. We carry no such inference over to the procurement matches.

## A delivery that a country filter would miss

A different historical case tests a weakness directly. According to the [Justice Department's plea announcement](https://www.justice.gov/usao-nj/pr/chief-executive-officer-admits-false-statements-conceal-foreign-origin-forklifts), the head of Toner Connect LLC admitted falsifying labels on two forklifts purchased in China and provided to the Army. The account describes difficulties servicing them because their identity had been concealed. The [charging document, paragraphs 1e–h](https://www.justice.gov/d9/2023-12/cai.information.pdf#page=2) gives an approximate January 7, 2019 award date, approximately USD 247,000 and a delivery that August. Treat the plea announcement as evidence of the admission. The charging document supplies linkage details. Neither names the upstream company. We have no evidence of any role by that company in the false statements.

After reading the case we [registered the field check](origin-protocol.md) and [scorer](origin_test.py) at `59e2baa` before retrieving the [FY2019 Defense prime archive](https://files.usaspending.gov/award_data_archive/FY2019_097_Contracts_Full_20261206.zip). The lock predicts US origin on a unique qualifying transaction. The [source record](origin-source.json) distinguishes the December 6 release name from December 10 CSV names. All 4,340,655 actions in its five CSVs enter the scan.

| Filter | Distinct FY2019 award keys |
| --- | ---: |
| Normalized recipient name | 44 |
| USD 246,000–248,000 positive action | 658 |
| Same amount window and within 31 days of January 7 | 79 |
| All three filters | **1** |

[The field prediction passes](origin.json). One action, the exact day, forklift wording, a US recipient and US product origin. Product code 3930 did **not** match. Under the registered rule the term sufficed. Dollars are used solely as a linkage key.

[Exploratory diagnostics](origin_data.py) find that even dropping the name, only one of the 79 has the forklift term. The obligation rounds to 247,000 but differs by more than 100 dollars. The description omits both the model token and an explicit token for two. Tightening to USD 100 or requiring either token would miss it. This is a **probable** link. We lack a common contract identifier in the public case document. A China-only origin search misses that candidate. This does not establish the legal accuracy of the field, a population error rate, or a similar issue at any other supplier. It gives a concrete reason to verify serviceability and provenance separately.

Run `just verify-leverage-origin .local` for the independent ZIP. The archived case PDF and live plea announcement have different roles. The plea page is web-only because the archive request returned a page without article text.

The [Hudson parent test](pressure.md#a-failed-test-of-the-parent-fields) demonstrates the reverse problem. Every selected action repeats the subsidiary as its own parent. A shared mark connects it to the separately documented parent. This does not establish that a similar label in a foreign decree identifies either legal entity.

## An exact payment and a missing word

The [Commerce order on Vizocom ICT, PDF pp. 2–3](https://www.bis.gov/media/documents/vizocom-ict-final-order-2-24-2026.pdf#page=2) records the supply of 450 Chinese-produced items to the Navy with the manufacturer misrepresented. The company admits the conduct described in the charge. The order does not identify the Chinese supplier. This is evidence for physical sourcing in 2019, with no inference about present dependence or another supplier.

The [replication protocol](payment-protocol.md) and [test](payment_test.py) were committed in `8eea4ff` after the forklift comparison and before looking up this company in the same file. The legal account gives a precise sum, used **only** to identify a record. There are 180 actions under the name prefix and exactly one action among all 4,340,655 with the amount USD 165,109.50. That unique row also meets the name and timing conditions. It reports US recipient and origin. The transaction description does not contain the required product word, so the registered decision remains **open**.

A [separate check](origin_data.py) after scoring found the expected awarding branch and the word in the product class description. Neither the transaction description nor the base description contained it. Only 2,212 of the 5,556 actions with this word in the class text also had it in the transaction description (39.8%). This rate is conditional on a broad class label, not a recall estimate for a specific product. [Counts](origin.json) support a probable match. There is still no shared identifier. The admission stands independently of the statistical match. Both historical cases were selected because their disclosed origins make a discrepancy plausible.

## Inspect the graph

Run `just leverage-firm Hudson`, `just leverage-firm Lenovo`, `just leverage-firm carrier`, `just leverage-firm Tonglee` or `just leverage-firm Ingram`. The [reviewed edges](relationships.json) combine with role histories, recorded names and [prime counts](purchases.json) in the [graph reader](company_graph.py). The reader imports the company records from the [earlier product graph](../production-graph/graph.json), keeps its source labels and records six correspondences without merging legal entities. Repeated sources do not count as independent witnesses. Arrows run from a named company to the holder of the stated right, or from a record to a reported name. Supplier and buyer roles refer to a disclosed agreement. Read each edge separately. A new owner, an assignment, a restated legal entity or a source conflict triggers review of that edge and its dependent claims.

For original coverage run `just verify-leverage-collections /srv/data/research-lab/repo/.local`. For the cited reports use `just verify-leverage-data .local`. Next seek a second independent dated buyer record or signed delivery certificate and a corporate register extract at the transaction date. A stable name, patent title and shared law firm are insufficient.
