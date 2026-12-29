# What does 144 million tonnes measure?

[Study](objection-supply.md) · [Ledger and checks](objection-accounting.json) · [Later portal](objection-external.json) · [Input register](objection-inputs.json)

## Reproduce the headline

[McDaniel and Parks, November 13, 2018](https://www.mercatus.org/economic-insights/expert-commentary/us-steel-manufacturers-claim-unrealistic-quantities-production) reported 14,492 objections to 8,730 requests as of November 1. Sum the 66 firms in their [workbook](https://www.mercatus.org/system/files/tariff_exclusion_and_objections_table.xlsx). There are exactly 14,492 links. The repeated buyer quantities total **144.568414 million metric tonnes** (Mt). The quantity fields on the objection side total **144.135529 Mt**. That last sum reproduces the headline. Reading this as additional steel available for sale introduces three assumptions.

1. Each objector offers the whole amount in the requested form. The original spreadsheets refute this even within a single firm's objections.
2. Each link represents additional demand. Parallel claims commonly concern the very same order. Adding them is useful for measuring the reach of an opposition campaign, but a replacement order need only be filled once.
3. Each annual quantity becomes an incremental order in a common period. The strongest buyer-specific evidence includes a much smaller combined requirement, staggered delivery and a pre-existing domestic supply contract.

[Commerce's 2018 monitor, p. 6](https://legacy.trade.gov/steel/countries/pdfs/2018/q2/imports-us.pdf#page=6) gives 81.6 Mt of US production for 2017 and the cited company numbers. The company and national bases differ. [Worldsteel's 2018 table, p. 5](https://worldsteel.org/wp-content/uploads/2018-World-Steel-in-Figures.pdf#page=5) reports company totals. [U.S. Steel, 2018, PDF p. 154](https://www.ussteel.com/documents/40705/43725/USS-Form-10-K-2018.pdf#page=154) shows 15.911 million net tons in 2017 including Europe (14.434 Mt at 0.90718474 t per net ton), versus 10.820 million for US facilities (9.816 Mt). [AK Steel's 2018 report, PDF p. 26](https://www.annualreports.com/HostedData/AnnualReportArchive/a/NYSE_AKS_2018.pdf#page=26) lists 5,596,200 **tons of shipments** in 2017. A nearby numeral cannot validate a 5.60 Mt melt or spare-capacity benchmark. Output, merchant sales, foreign production and unused domestic capacity answer different questions.

| Firm | Published objections | Published field Mt | Prior output cited Mt | Later archive links | Later field Mt | Unique requests Mt | Current yes Mt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Nucor | 3,296 | 41.197 | 24.39 | 3,388 | 41.293 | 40.463 | 3.077 |
| U.S. Steel | 2,220 | 45.982 | 14.43 | 2,267 | 46.350 | 46.041 | 44.556 |
| AK Steel | 1,269 | 29.718 | 5.60 | 1,285 | 29.744 | 28.286 | 27.807 |

The last column counts each request once within that seller if any response is affirmative on current or prompt ability. Firms overlap. The three totals cannot be added to get unique orders. Even a nonbinding assertion of ability to handle one order may be material to the decision on it.

## Two archival clocks

Use the later [QuantGov steel archive](https://www.quantgov.org/tariffs) and its [codebook, PDF pp. 8 and 12](https://quantgov-documentation.s3.amazonaws.com/Section-232-Tariffs-Codebook.pdf#page=8). Join objections by ID to the standalone request menu. The expanded sheet also has unopposed records. Keep a link only with an objection ID. Use the request **posting** day through November 1 inclusive. The archive lacks the old objection filing day. This nearby cohort includes later replies and dispositions. The exact historical freeze is unavailable.

| Accounting step | Count | Mt | Interpretation |
| --- | ---: | ---: | --- |
| Posted requests | 31,538 | 60.844 | Includes 22,452 without a linked response |
| Objection field | 14,963 | 145.057 | 33 quantities missing, 50 zero |
| Buyer field per objection | 14,963 | 145.436 | Same links, upstream amount |
| Buyer field once per seller and request | 14,412 | 140.895 | Collapses same-name repeats |
| Buyer field once per opposed request | 9,086 | 54.777 | 18 missing, 49 zero |
| At least one current yes | 6,910 | 52.562 | Applies the prompt-ability screen |
| Also 100% unavailable per buyer | 5,254 | 47.698 | A disagreement screen, before checking equivalence |

Measure mass on reported positive quantities in kilograms divided by 1,000. Missing quantities supply no measured mass and have no finite upper bound without an assumption. Product numbers agree on 14,454 links and amounts on 14,145, allowing transcription rounding. No correction based on plausibility. The old sample through October 1, allowing the normal filing period to elapse, gives 14,668 links and 54.368 Mt once. Sorting 2018 objections by ID and cutting at 14,492 almost exactly reproduces the headline (144.144 Mt copied) yet includes 15 requests posted after November 1, as late as December 5. Even six explicit name reconciliations in [the ledger](objection_ledger.py) leave eight published firms short by 28 links, with 499 additional links elsewhere.

The [one-year update](https://www.mercatus.org/economic-insights/expert-commentary/tariff-exclusion-requests-one-year-update) reported 19,543 objections and 149.7 Mt. Through March 18, 2019 by request posting we see 20,021 and 150.090 Mt copied. Counting each of 12,962 requests once gives 57.643 Mt. Multiple links occur on 35.12% of these requests. This overlapping vintage supports the duplication diagnosis, with no independence claim.

### How much archival drift would matter?

Call an earlier repeated **buyer** tonne supported only if its underlying request and weight are covered by the later unique ledger. At most 54.777 Mt of earlier unique tonnes can be supported. Even counting every unsupported repeated tonne as unique, reaching 81.6 Mt requires at least 26.823 Mt, or **18.55%** of the earlier 144.568 Mt, unsupported. This bound conditions on support. The survival rate is unknown.

A link-count assumption is much weaker. Give a request with m later links m−1 removable copies of its weight. The minimum overlap retained after losing k links is total overlap less the k largest such copies. At just **45** optimally chosen losses the remaining overlap ceases to rule out 81.6 Mt using that inequality alone. The actual link discrepancy is larger. [The two bounds](objection_overlap.py) condition on different information. Neither establishes an exact earlier unique amount.

Collapse possible alternative orders even further by retaining just the maximum per group. Buyer, code, weight, origin list and receipt-day matches give 34.322 Mt. Buyer, code and posting day give 16.275 Mt. Buyer and code alone give 10.614 Mt. These scenarios can merge distinct grades and omit purchases. Conversely, [a resubmission changing the code](https://downloads.regulations.gov/BIS-2018-0006-0770/attachment_1.pdf#page=1) escapes a strict code match. The economically incremental amount could be zero.

## Check the native fields

The [request](https://downloads.regulations.gov/BIS-2018-0006-0002/content.xlsx) asks for annual kg (N28), historical average consumption (P32), unavailability (P35), time to delivery (P36), manufacture and ocean times (P37–38) and shipment count (P39). The [objection](https://downloads.regulations.gov/BIS-2018-0006-0003/content.xlsx) repeats the requested amount (O17), asks about current or eight-week capability (K22) and **separately** asks what fraction the seller can supply in time (S70), shipping, manufacturing and transit times (S71–73) and for an explanation (D74). Time until shipment can already include manufacture. Do not add both to transit. A yes on K22 does not identify S70. The latter is missing from the bulk projection.

The [selection rule](objection_archive.py) targets all 423 opposed buyer filings in 7207120010, 7207120050, 7224900045 and 7224900055 and 1,173 linked replies by the three sellers. Outside these codes it takes each seller's 100 largest links and 30 by a fixed ID hash from the remainder. The first attachment gave 1,370 normal spreadsheets, 463 protected packages and 153 unavailable responses. Trying attachment two on the 153 gave 86 further spreadsheets and 67 protected packages. No protected content was opened. [Extraction](objection_forms.py) uses cached values in selected fields. Each recovered buyer matched on code and amount and marked slab. Results are conditional on selection and readability.

| Seller on the four codes | Target links | Read | Direct reference | Also code and kg match | S70 among direct references |
| --- | ---: | ---: | ---: | ---: | --- |
| Nucor | 443 | 443 | 443 | 422 | All 60% |
| U.S. Steel | 424 | 251 | 250 | 250 | All 100% |
| AK Steel | 306 | 43 | 42 | 42 | All 100% |

The 443 Nucor responses cover **36.942 Mt** on the repeated buyer basis. All contain substitution language and 280 mention finished product. K22 is no in 438 and blank in five. The time fields read 84, 84 and 98 days throughout. Counting these as full spot slab offers changes both the good and the quantity. For matched AK replies the times are 52, 42 and 10. The matched U.S. Steel claims reference proprietary material and lack these numerical times. Unread records are especially frequent for AK Steel.

Across the whole audit 1,022 reference-confirmed numerical S70 answers cover 76.588 Mt on the repeated basis. Weight each answer by the linked buyer's quantity, accept substitutes, and let every other answer range from zero to full. The implied timely responses cover 61.330–130.178 Mt out of 145.436 Mt. Even the upper extreme loses **15.259 Mt**. These are still repeated tonnes. Only four verified answers concern China-listed requests. Outside the four codes we read 296 of 390 responses, including 13 zero shares and 266 full shares. The uniform slab pattern need not extend across steel.

## The article's three examples

The [original commentary](https://www.mercatus.org/economic-insights/expert-commentary/us-steel-manufacturers-claim-unrealistic-quantities-production) also described three individual denials. [Checking these separately](objection_menu.py) supports the narrow observation. All three carry a buyer report of 100% unavailability, a prompt-capability objection and a production-coded denial in the register. The disagreement goes beyond whether a mill can make the steel.

- [Arrow Shed's request 0531](https://downloads.regulations.gov/BIS-2018-0006-0531/attachment_1.xlsx) raises internal use by integrated suppliers. There are two objectors. [U.S. Steel's response 7568, p. 2](https://downloads.regulations.gov/BIS-2018-0006-7568/attachment_1.pdf#page=2) explains that it allocates melt months ahead, had already committed much of its capacity when approached and believed it could supply the volume later that year. A failed early inquiry and potential later availability are compatible.
- [Seneca's letter 0770](https://downloads.regulations.gov/BIS-2018-0006-0770/attachment_1.pdf) explicitly corrects the code in 0019. The earlier request has an incompleteness flag and the replacement a production denial. Both drew objections. Adding both volumes would count a known resubmission.
- [American Trim's request 0804](https://downloads.regulations.gov/BIS-2018-0006-0804/attachment_1.xlsx) reports failed trials for finish, gauge and forming. [The response 7888, pp. 1 and 3](https://downloads.regulations.gov/BIS-2018-0006-7888/attachment_1.pdf#page=3) lists multiple requests together and reports a successful additional trial and plans for more. One trial cannot establish reliability at volume. Conflicting observations can also be about different dates.

These are checks on underlying statements and indexed outcomes. The original decision letters for this trio were not used to authenticate precise legal grounds. The next four letters are a separate check on decision coding.

## What the agency saw

The [initial procedure, PDF p. 6](https://downloads.regulations.gov/BIS-2018-0006-0001/content.pdf#page=6) allowed 30 days after posting. The [September 2018 rule, 83 FR 46026, supplement 1 (c)(6), (d)(3–4), (f)](https://www.govinfo.gov/content/pkg/FR-2018-09-11/html/2018-19662.htm) spells out quantity, quality, national security, the eight-week production test, possible substitutes and renewed filings after a failed representation. This clarification postdates the first requests. [GAO-20-517, pp. 17–19 and 22–23](https://www.gao.gov/assets/gao-20-517.pdf#page=24) describes discretion over longer import times and reports a large denial-rate difference between contested and uncontested requests. Agency review and evidence are selected by the parties.

Among the 9,086 opposed requests, the later snapshot records 2,965 production-coded denials (10.331 Mt), 2,773 incomplete, 719 denials without a classified reason, 1,494 pending and 1,135 approvals. In the 22,452 others there are 64 production-coded denials and 16,397 approvals. The November report's single approval counted decisions available at the time. Use the priority rule in [the ledger](objection_ledger.py) for flags that can coexist. Four manual checks fix the meaning, without establishing a population error rate.

- [Decision 133241](https://downloads.regulations.gov/BIS-2018-0006-133241/attachment_1.pdf) concerns 6567 with one linked objection. [Decision 131307](https://downloads.regulations.gov/BIS-2018-0006-131307/attachment_1.pdf) concerns 43225 with two. Both mention sufficient production.
- [Decision 121242](https://downloads.regulations.gov/BIS-2018-0006-121242/attachment_1.pdf#page=2) concerns 27147. Domestic availability appears alongside inconsistent information. The archive labels the reason incomplete.
- [Decision 63441](https://downloads.regulations.gov/BIS-2018-0006-63441/attachment_1.pdf) concerns 25131, an unopposed one-year approval.

[Commerce moved to the portal in June 2019](https://www.govinfo.gov/content/pkg/FR-2019-06-10/html/2019-12254.htm). In [December 2020, 85 FR 81060, comments (d)(3–5) and revised (c)(6)(i)](https://www.govinfo.gov/content/pkg/FR-2020-12-14/html/2020-27110.htm), Commerce expressly contemplated partial responses, declined to compel sales or purchases, and distinguished delivery in eight weeks from earlier delivery than the foreign alternative. That later text cannot turn 2018 objections into contracts. Even among **approved** steel exclusions, [GAO-23-105148, pp. 10–12](https://www.gao.gov/assets/gao-23-105148.pdf#page=14) found about 6 of 70 billion approved kg used in its March 2018–September 2021 analysis. An objection's call rate remains unobserved.

## China and coverage

The opposed cohort has 971 requests listing China and 619 naming only China. Counting the full filings gives 0.564 and 0.515 Mt respectively. Reported China parts sum to 0.588 Mt, exceeding the entire listed mass. Only 311 requests pass a parts-sum and origin-consistency check. The four slab codes cover 36.291 Mt once and **none** lists China. They account for 102.486 of 145.436 repeated Mt. Excluding them leaves 18.486 Mt once. These are US exclusion records, with no inference about Chinese authorities or firms' private information.

The local shelf was searched first on December 29, 2026, with `lab-papers --json search "$term" --scope abstract --limit 8`, all years and no availability filter. The snapshots were `full-pubmed26n1767-e21942ab6af869c6` and `reading-04566c8439fd6f69`. The query `"section 232" tariff*` yielded [PMID 39854373](https://pubmed.ncbi.nlm.nih.gov/39854373/) on equity returns. The queries `steel tariff* exclusion*`, `tariff* objector*`, `tariff* lobbying steel` and `steel production capacity tariff*` yielded no matches. These corpora have limited economics and legal coverage. Original reports, administrative files, legal decisions and industry records supply the evidence here. The linked commentary, trade monitor and GAO reports are contextual readings. The [offline checks](objection-replay.md) use the underlying pinned tables, forms, notices and accounts.
