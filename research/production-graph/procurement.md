# Which relationships survive a second check?

**The clearest company links involve US recipients.** A US distributor, [Ingram Micro](distribution.md), appears under 14 primes between two changes of ownership. A second US company has recurring prime awards and a third provides services to two different primes. A separate supplier in China appears on two wafer reports, both under the same prime. None of these facts establishes that a US program relied on a factory in China or that a purchase was improper.

This is an exploratory review of historical public records. A connection has at least four dimensions. Count distinct years, prime recipient IDs, awards and independently documented corporate relationships. Keep the evidence for each. An award action can revise a prior action.

## Three additional ways a connection becomes visible

| Company | What the records establish | What remains unknown |
| --- | --- | --- |
| **Dill Air Controls Products LLC** | FY2025 Defense awarded 31 distinct awards with 34 actions. Only 23 awards had positive obligations. Those sum to $107,331.26 net, with 11 zero actions. The August 2026 snapshot of partial FY2026 has another 15 awards for the same recipient ID, 11 positive, $55,902.49 net. | How much of any product was made by a parent, where its parts were fabricated, and how readily another firm could replace them. |
| **KUKA Robotics Corporation** | Two FY2025 engineering service reports for $53,046.49 and $31,985.11. Two different prime IDs, two reported prime parents, two award keys and $85,031.60 in reported amounts. Both awards and prime IDs also occur in FY2025 contract actions. | The country of origin of serviced equipment or its parts. A service can be entirely domestic. |
| **Jinan Jingzheng Electronics Co., Ltd.** | Two subaward reports for wafers, substrates and crystals. July 2025 for $195,500 and June 2026 for $43,200. One reported Chinese recipient ID, one prime, one award, two subaward numbers. The FY2025 pair matches the prime records. | The material specification, fabricator, delivery, installation and end use. The public description cannot identify a chip or a customer platform. |

**Dill.** Shanghai Baolong names the acquisition in its [company history](https://en.baolong.biz/about). Its [2024 filing, p. 170](https://static.cninfo.com.cn/finalpage/2025-04-30/1223422247.PDF#page=170) and [2025 filing, pp. 5 and 168](https://static.cninfo.com.cn/finalpage/2026-04-28/1225208822.PDF#page=168) each list a 90% interest in that US company. The 2025 table uses DILL, defined on p. 5. All 34 actions in the December FY2025 extract name Shanghai Baolong in the standardized parent field. The raw field names Dill, and the domestic or foreign field says US owned. Preserve the conflict. None of the 34 actions has a China origin code, and 23 report US origin. Corporate affiliation and product origin answer different questions.

**KUKA.** A [civilian NIST repair award](https://www.usaspending.gov/award/CONT_AWD_1333ND24PNB730103_1341_-NONE-_-NONE-/) names Midea Group as parent. Its [Treasury record](https://api.usaspending.gov/api/v2/awards/CONT_AWD_1333ND24PNB730103_1341_-NONE-_-NONE-/) matches the subrecipient's UEI, normalized first street line, state and ZIP5. It is a separate transaction in the same federal data system. The independent [2025 company report](https://www.kuka.com/-/media/kuka-corporate/documents/ir/reports-and-presentations/en/annual-report/annual-report-2025.pdf#page=57) describes Midea's indirect 100% interest in the group and lists the Michigan robotics company on [p. 128](https://www.kuka.com/-/media/kuka-corporate/documents/ir/reports-and-presentations/en/annual-report/annual-report-2025.pdf#page=128). The [GLEIF record](https://search.gleif.org/#/record/5299005EDOORI5JCRN39) gives a German direct consolidating parent and a mainland Chinese ultimate consolidating parent. The [December 21 snapshot](../../data/collections/gleif-v1.json) carries relationship start dates of March 29, 2018 and February 13, 2024 respectively. Accounting periods and filing dates are separate. The registry street differs from the federal record, so no street match to GLEIF is claimed.

One FY2023 subaward for the same federal recipient names a robot. KUKA's [2023 group accounts](https://www.kuka.com/-/media/kuka-corporate/documents/ir/reports-and-presentations/en/annual-report/annual-report-2023.pdf#page=58) already describe Midea's interest, and [p. 129](https://www.kuka.com/-/media/kuka-corporate/documents/ir/reports-and-presentations/en/annual-report/annual-report-2023.pdf#page=129) lists the US company. We still excluded that order from the narrower dated registry test. A registry start date need not equal the acquisition date.

**Jinan.** The company [markets thin films under the NanoLN name](https://www.nanoln.com/ABOUT_NANOLN.html). Its catalog narrows the search. The separate [paper comparison](#what-full-text-adds) documents purchases in research. No shared order number links those papers to the federal reports.

## Breadth in the reported network

The [annual exports](years.json) contain 2,323,335 procurement subaward rows with FY2011–26 action dates, with Defense as the **awarding** agency. The latest year may still change. Across the entire set, 1,760 rows lack a usable prime UEI. We use the UEIs present in this vintage, including for old actions. They are not evidence that those identifiers were available at the original dates.

| Reported recipient country | Reports with valid recipient ID | Distinct recipient IDs | Two or more years | Two or more prime IDs | Both |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mainland China | 111 | 27 | 5 | 2 | **0** |
| Hong Kong | 11 | 6 | 2 | 1 | 1 |
| Japan | 1,408 | 189 | 93 | 41 | 39 |
| South Korea | 1,859 | 111 | 59 | 25 | 23 |
| Taiwan | 813 | 39 | 24 | 7 | 6 |

The other countries are descriptive comparisons. Their industry mix, reporting coverage and domestic production differ. CN and CHN count together. Hong Kong, Macao and Taiwan stay separate. Of the 111 reports, 110 have positive amounts and one is negative. There are 111 distinct report IDs and 82 distinct complete tuples of recipient, prime, award and subaward number. Only 57 list performance in China. The two recipients with multiple prime IDs each appeared in a window shorter than 30 days. Both stay unverified as durable links.

- **Qingdao Jinhuanghai Container** accounts for 44 reports on 43 awards in three fiscal years between 2011 and 2014. All share one prime. A [public reporting index](https://www.highergov.com/awardee/qingdao-jinhuanghai-container-co-ltd-13063293/) provides another way to find this historical record, using federal data.
- **Liaoning Fu-An Heavy Industry** appears in nine reports over FY2023–26, five subaward numbers and one award. Four reports list Corps of Engineers civil works funding and five list Defense funding. One amount is negative. The award's prime ID stays fixed but its reported parent ID changes. Counting parents as extra buyers can manufacture breadth.
- The normalized **China Energy Lithium** label appears under two different UEIs on a single prime award. Neither record supplies a DUNS cross-check. We keep separate identities.
- **Lenovo (United States) Inc.** appears as a prime recipient on one positive FY2025 action for $5,250 under server hardware, reported US origin. The partial FY2026 archive has only a negative adjustment for that UEI. This US entity stays outside the mainland recipient count.

[Reporting rules](https://www.acquisition.gov/far/52.204-10) concern first-tier subcontracts and include exceptions. [Treasury](https://www.usaspending.gov/data/about-the-data-download.pdf#page=12) describes the prime reporting process. A distributor, lower-tier supplier, subsidiary or small transaction can be invisible in this view. We cannot estimate the fraction of the whole supply chain from these denominators.

## Why the graph needs dates and separate fields

We compared the [August archives](../procurement-locality/holdout.md) with the [December FY2025 archive](../../data/collections/contracts-v1.json). Of 4,489,792 and 4,490,292 actions respectively, 4,468,501 match on transaction key, award key and recipient UEI. Of 47,362 recipient IDs in the intersection, 2,394 have a parent-name change on at least one action.

| Field | Rows that differ |
| --- | ---: |
| Standardized parent name | 809,845 |
| After normalizing case, whitespace, Unicode and punctuation | 739,294 |
| Raw parent name | 39 |
| Parent UEI | 56 |
| Obligation | 145 |
| Origin | 2 |
| Domestic or foreign code after decoding | 64 |

In 809,792 cases the standardized name changed with the same parent ID, including paired null IDs. All 34 Dill rows agree on transaction, recipient, award, parent ID, amount and origin. The August standardized parent was Dill on all 34. **Dating an acquisition from the label change would have been wrong.** August and December also exchange the positions of the code and description in the domestic or foreign columns. Comparing the literal fields would flag 4,458,117 rows.

Among 19,097 US-coded FY2025 subrecipient IDs, only 783 had a unique normalized legal-name candidate on both sides and a matching US state of incorporation in the active US GLEIF subset. Only 35 of those had a published active direct or ultimate consolidation link and one led to a mainland Chinese entity. The KUKA review above adds independent evidence. A separate name-only check on parent labels returned a China registry candidate even for a Korea-coded recipient reporting itself as parent. No such name-only hit enters the graph. The examples were chosen after inspection. This is not a blinded test of entity resolution.

## Microelectronics

Of 146,094 FY2025 subaward rows, 135,347 share an award key with a FY2025 prime action and 134,998 also match its recipient UEI, including all six mainland-coded rows. The [semi-join check](report-views.sql) avoids multiplying subawards by modifications. A mismatch can reflect timing.

| FY2025 prime scope | Actions | Awards | China origin actions | China origin awards | Null origin actions |
| --- | ---: | ---: | ---: | ---: | ---: |
| All | 4,490,292 | 4,104,152 | 3,520 | 3,170 | 89,709 |
| PSC 59 electrical and electronic components | 84,960 | 70,839 | 630 | 579 | 3,494 |
| 5961 semiconductor devices and associated hardware | 1,116 | 929 | 18 | 16 | 2 |
| 5962 electronic microcircuits | 1,436 | 1,048 | 0 | 0 | 24 |
| 5998 assemblies, boards and associated hardware | 5,888 | 4,335 | 10 | 9 | 256 |

Rows overlap by design. No FY2025 prime action reports a mainland recipient. The 3,520 origin matches include 3,040 positive, 196 negative and 284 zero actions. The [recorded origin](../company-evidence/README.md) may describe a final product. A narrow [description filter](sub-fields.sql) found one mainland-coded report with chip-related wording across all 16 years. Without stronger matching evidence its supplier and product interpretation stays unresolved.

For historical context, [GAO](https://files.gao.gov/reports/GAO-25-107283/index.html) found almost all FY2020–24 microcircuit obligations recorded US manufacture and origin despite limited visibility into components. The [2012 Senate investigation](https://www.armed-services.senate.gov/imo/media/doc/Counterfeit-Electronic-Parts.pdf#page=10) separately documented an indirect route through a distributor and relayed the Air Force estimate of about 84,000 suspect parts from Hong Dark Electronic Trade. This historical finding applies only to the investigated records. Nothing connects it to the present examples.

## What an audit can establish

The [Inspector General's public findings for DODIG-2019-106](https://www.dodig.mil/reports.html/Article/1920236/audit-of-the-dods-management-of-the-cybersecurity-risks-for-government-purchase/) identify Lenovo computers and Lexmark printers among FY2018 Army and Air Force government purchase card transactions. The at-least-$32.8 million figure covers the broader group of IT items examined, including other brands. It cannot be assigned to either company. The public summary describes management commitments to update policy and training. [Oversight.gov](https://www.oversight.gov/reports/audit/audit-dods-management-cybersecurity-risks-government-purchase-card-purchases) dates the report to July 30, 2019.

This supports historical purchases of products sold under those brands. Neither the seller nor the prime award nor the component origin follows from that finding. Keep it separate from the [dated ownership cases](distribution.md), even when years overlap. No assessment of product security or current status is made here.

## What full text adds

Local PubMed abstract queries for `"Jinan Jingzheng"` and `"NANOLN"` returned zero hits in `full-pubmed26n1767-e21942ab6af869c6`. We then compared fields **within** 167,600 distinct papers in 57 physics shards from the [pinned arXiv Markdown mirror](https://huggingface.co/datasets/ragarwal/arxiv-markdown/tree/64afbfa92b18789ab91e5f6cb84543202187d49a). This mirror covers selected subjects and dates. The initial supplier was chosen after seeing the award report.

The [same alias filter](paper_trace.py) found 272 body matches and zero title or abstract hits. A stricter filter found 35 acquisition or supply phrases, of which ten used bought or purchased. Twelve of the 35 also contain a Defense-related token. Tokens can appear in disclaimers or abbreviations. Papers can share wafer stock, authors or funding. These are retrieval counts.

[One paper](https://arxiv.org/pdf/2601.18043#page=2) explicitly says it purchased material from NanoLN. Its acknowledgments on p. 4 describe research support. [Two](https://arxiv.org/pdf/1708.02889#page=12) [earlier papers](https://arxiv.org/pdf/2107.01171#page=2) also identify the supplier. This documents a commercial research use. Neither a funding acknowledgment nor the name of the wafer supplier establishes who paid for the wafer.

[Reviewed paper links](../../frontier/graphs/capacity.chips.json) · [Public aggregate checks](purchasing-results.json) · [Paper counts](papers-results.json) · [Replay](README.md#replay)
