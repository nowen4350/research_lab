# Where should a defense buyer check for a second source?

**The FY2026 file gives 33 distinct markets to review.** Start with the evidence needed to qualify another producer. Ten markets had few winners and recurring one-offer purchases, 15 traced entirely to one-offer agreements, and eight had the same subcontractor reappear across different prime groups on other award keys. Nothing here establishes 33 shortages.

The strongest product examples point to different actions. Test a second **ferroniobium producer** against the same chemistry and prior lot certificates. For **antimony**, verify alternative feed even for US-made ingots. For **manganese**, get the actual mass assay before comparing countries. [The order evidence](physical.md) shows why.

[How to run it](#replay) · [Competition tests](bids.md) · [Materials and companies](physical.md) · [Proofs](reserve.md) · [Aggregate data](results.json)

## Which review comes first

| What the graph observes | Check first | Evidence for closing the review |
| --- | --- | --- |
| Few recipients and repeated one-offer selections | Ask why other firms did not bid, and whether a competing producer has passed inspection | Independent eligible production with quantities available by the same deadline |
| Many orders placed through a single-offer agreement | Recover the competition at award. Test another qualified source before renewal | A second accepted source, or documentation that the agreement covers a different requirement |
| The same subcontractor across prime groups on other award keys | Compare the work, producer, site and line | Unrelated work or separate production and independent feed, with dates |
| A named stockpile purchase and concentrated imports | Check the assay, producer label, manufacturing stage and available quantity | An acceptable lot traceable to independent feed and production |

| Qualification check | FY2024 | FY2025 | FY2026 |
| --- | ---: | ---: | ---: |
| At most three winners and a strict majority of one-offer selections in at least five known standalone purchases | 16 | 9 | 10 |
| At most three winners, fewer than five known standalone selections, all awards traced to one-offer agreements | 14 | 18 | 15 |
| Recurrent common subcontractor across groups on other keys | No prior year | 1 | 8 |
| Distinct markets selected | 30 | 28 | 33 |
| Of these, most awards coded small business | 21 | 16 | 17 |

The **qualification queue** combines the first three rules, removes duplicates and preserves every reason. The separate material review keeps small purchases below the ten-award comparison threshold visible. In FY2026, eight of the ten in the first row had a majority of awards coded small. These are exploratory requests for evidence. A small-business designation, an award count, a waiver or a country share cannot establish an inability to deliver. No algorithm here prices military importance or orders capital spending.

For a separate question, [the fixed-budget test](bids.md) found 53 later one-offer majorities per 100 reviews from prior bidding patterns, versus 31 from a raw fraction, five from volume and zero from fewest winners. Those are later reported competitions. The qualification queue has **no measured hit rate for shared physical production, missed deliveries or successful substitution**.

## The graph

An edge states one observed relation, its direction and a source locator. A matching identifier can connect records. Passing through a material or an industry does not transfer a country's trade share to a contractor.

| Starting record | Supported link | Limit |
| --- | --- | --- |
| Positive Defense action | Award → recipient UEI, reported parent, product and industry, referenced agreement | A reported parent is not necessarily the controlling owner or a production site |
| Agreement | Agency plus instrument → original base action, solicitation, reported offers | A count belongs to the selection on that instrument |
| Subcontract record | Award plus report number → reported prime and subrecipient | No automatic claim of identical work or exclusive dependence |
| Industry and text | Historical USGS use or a literal material name → research lead | Neither is a current bill of materials. Even the word “lead” can be unrelated |
| Stockpile order | Reviewed wording → purchase form → one or more candidate statistical lines | A form mapping may be broad, ambiguous or absent |
| Customs line | Matched statistical code, description, unit and calendar period → US quantities by recorded origin | A national flow lacks a contract, shipper and buyer key |
| Waiver or specification | Instrument, date or solicitation → source document | Preserve application status, amendments and the difference between terms requested and delivery |

The public files contain methods, [reviewed mappings](matches.json), evidence locators, aggregate counts and negative results. The source files, DuckDB graphs and individual queues stay in private storage. A material query returns distinct purchase evidence, agreement terms, reported origin fields and national context side by side. A pair query also shows which records could not be reconciled. The [earlier production graph](../production-graph/) remains the source for separate, dated ownership research. We make no link on similar names, lawyers or unrelated registrations.

## Coverage

The fiscal files contain 12,786,425 prime actions and 427,620 subcontract rows for Defense agency 097 in FY2024–26. Each annual graph counts an award key once per four-digit numeric product and six-digit manufacturing industry when its positive actions agree on a valid recipient. The graph preserves eligible low-volume purchases. Only pairs with at least ten keys enter the recurring-market comparison.

| Fiscal file | Eligible markets | At most three recipients | Of those, fewer than five known standalone selections | At least two reporting primes | Common subrecipient | Common after parent checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2024 | 2,814 | 731 | 699 | 163 | 43 | 15 |
| 2025 | 2,729 | 704 | 682 | 230 | 59 | 42 |
| 2026 | 2,353 | 582 | 551 | 202 | 59 | 30 |

**Tracing the agreement.** Use the agency and parent instrument on the order, require one base action with the same recipient, product and industry and a signature no later than the first included order action. Collapse orders on that instrument before counting one- and multiple-offer bases. In FY2026, using just that year's Defense file gave some competition evidence in nine of the 551 markets. Including Defense back through FY2022 raised this to 62, including 19 with every award traced. [Earlier agreements](base-files.json) provide a separate extension. Adding the supplements raises the number with some matching evidence to **77 of 551**, including 26 fully traced. Of those 26, 15 traced entirely to one-offer bases, nine to multi-offer bases and two to a mixture. Eleven of the 15 went back to just one one-offer instrument. The [results](results.json) retain the post-2021 comparison and all unmatched categories. Where a broad agreement has a different product classification, investigate its order process separately.

Among the 120,142 referenced award keys in those 551 markets, the number lacking any original base fell from 99,197 to 832. Yet 107,998 carry a different product or industry classification from the underlying agreement. Another 42 have no usable count. The remaining 5,131 and 6,139 reference consistent one- and multi-offer bases respectively. This is why expanding the records helps much less than the number of extra links suggests.

**Tracing the subcontract.** Collapse positive reports by award and subaward number within fiscal year. Require stable IDs, a distinct prime and supplier, a consistent prime product and industry and a qualifying prime action at or before the first report. Look back to FY2024 for these prime anchors. Of 325,629 report keys, 128,491 survive. The [reasons](subcontract.sql) for exclusions are mutually exclusive. A missing report is unknown. Differing annual coverage and the left boundary can change counts without a change in production.

For the stricter check, require the buyer's parent to be stable across its annual manufacturing awards and consistent on the referenced prime. Remove visible within-group paths. Require two distinct parent groups. A missing parent for the subcontractor falls back to its own ID. In FY2025 only four of 42 markets also showed the same substantial normalized description across groups, and one showed a shared material word. In FY2026 these numbers were two and zero. A matching description needs at least 24 characters and four words. Even exact text can be administrative boilerplate.

| Earlier markets with a shared subrecipient | Returned | Again had two reporting primes | Same supplier again across groups | Also on keys absent from the preceding year's manufacturing awards |
| --- | ---: | ---: | ---: | ---: |
| 15 in FY2024 | 13 | 12 | 9 | 1 |
| 42 in FY2025 | 42 | 39 | 14 | 8 |

The final eight markets cover 12 repeated supplier–market combinations involving 11 suppliers. The prime groups can change. An absent key in the preceding file might be an older agreement. **None of the 12** shared a qualifying description or material word across groups in the later file. Different descriptions can still refer to the same work.

Seven of the eight are in [transportation equipment manufacturing](https://www.bls.gov/iag/tgs/iag336.htm). That industry also accounted for 24 of the 42 earlier markets and 111 of 230 markets with two reporting primes. Of the earlier 24, 22 still had two reporting primes and seven showed a shared supplier on other keys. Elsewhere those numbers were 17 and one out of 18. This was a comparison chosen after viewing the results. Reporting and industry composition may account for the pattern.

**Do not count a renewal as another independent observation.** Seven markets were on both FY2025 and FY2026 review lists. All seven recurred under the agreement rule. Six used a common agreement across years, and only one used an additional agreement. Recheck the original production terms once, then track changes.

## Comparison sample

The [open question](../../frontier/questions.md#capacity-trace) is whether recurring links identify a real shared production step without an independent alternative. The [matching code](supply_trace.py) freezes the comparison before obtaining production records. No physical outcomes have been scored. The public [results](results.json) include the assignment digest under `2026.sample`.

Use all 12 recurring links. Each gets a separate FY2025 control supplier shared across two or more parent groups in the same product and industry. A control must still have an eligible report in that market in FY2026, lack a verified overlap there and be outside the recurring group everywhere. Process markets with the fewest choices first, then larger parent counts. Prefer the closest number of earlier parent groups, then the closest report count, then identifiers. Never reuse a comparison supplier. The matching is greedy. Multiple links can involve the same company or market.

Eleven of the 12 pairs match exactly on earlier parent count. The recurring and comparison groups have 109 and 93 earlier reports respectively. The private reader file lists only the FY2025 records in case ID order, with group and match labels withheld. Give a second reader this file and the following instructions without the later procurement screen. A reader looking up the later filings can infer group membership. Record any unblinding.

1. Spend at most 60 minutes per case. Check the same FY2025 requirements and due dates in both groups. Identify whether two prime groups required the same part or acceptable substitute and drew on the same producer, site and production step. A common distributor alone is insufficient.
2. Set `scope` to `same`, `different`, `other` for a documented nonproduction role or `unknown`. Record dated specification, site and process locators under `production_evidence`. Keep unverified and disputed cases unknown.
3. For a shared step only, mark `alternative` as `qualified` if independent accepted capacity could cover the same quantity by the due date, or `unavailable` with dated evidence ruling it out. Record certification, availability after other commitments, quantity and deadline under `delivery_evidence`. Silence stays `unknown`. Enter whole `minutes`.
4. Count `same` with `unavailable` as confirmed. Compare counts per 12 assigned cases at 12 allocated hours per group. Report actual minutes separately. Keep unresolved and unreturned cases in the denominator. The difference bounds allow every unresolved case in either group to go either way. A difference spanning zero leaves the direction unresolved. The tally checks fields and allocation. A reviewer must verify the supporting documents.

## Sources and boundaries

The [Defense contract archives](inputs.json), [earlier years](../continuity/earlier.json), [FY2025 collection](../../data/collections/contracts-v1.json), [subaward exports](../production-graph/years.json) and [FY2025 subawards](../../data/collections/subawards-v1.json) fix recent and historical versions. The [Treasury transaction requests](base-files.json) record filters for five agreement supplements. FY2016 and FY2020–21 include all agencies. FY2017–19 cover Defense and GSA and FY2022–26 cover GSA. From 1,750,971 actions, 170,381 are original bases before matching to current purchases. The initial five-year GSA download hit 500,000 rows and was excluded. Two shorter downloads returned 621,962 rows. In each comparison only agreements signed by fiscal year-end can join. These government files can be revised. Calendar trade windows and procurement fiscal years are separate. [USGS uses](../../data/collections/enduses-v1.json), [net import reliance](../../data/collections/minerals-v1.json) and [Census editions](../reallocation/files.json) extend the [material ledger](../continuity/ledger.md). Of 237 historical use rows, 168 industries and 16 materials are represented. See [the physical review](physical.md) for the Census comparison, contract evidence and coverage of the 62 materials.

[GAO-25-107283](https://www.gao.gov/products/gao-25-107283) motivates checking the limits of lower-tier reporting. Earlier lab work on [repeat buying](../continuity/vehicles.md) motivated separating orders from competition. Our [two tests](bids.md) are retrospective. Other patterns and case choices are exploratory.

The local abstract search used PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69` without a year filter, first five matches per query. Searches for `"defense industrial base" "supply chain"`, `"supply chain" "government procurement"`, `"critical minerals" "supply chain" "risk"`, `"supplier" "network reconstruction"` and `"supply chain" "firm-level" "input-output"` returned 0, 7, 4, 1 and 8 matches. [arXiv 2408.07705](https://arxiv.org/abs/2408.07705), [arXiv 2310.00446](https://arxiv.org/abs/2310.00446) and [PMID 41402254](https://pubmed.ncbi.nlm.nih.gov/41402254/) were discovery context only. These collections omit many procurement sources. Administrative observations come from the cited files.

## Replay

Use the Research Lab root with the locked Python environment. The first command checks the Git aggregates and synthetic cases offline. The second rebuilds the private graphs and both comparisons from the archived inputs under `.local/resilience-graph/raw/` on the PN51. The third checks the Lean library, including [the conditions and units](reserve.md).

```sh
just verify-supply-review
just verify-supply-review-data
just verify-proofs
```

The entry point is `just supply-review`. Run `build` once for a new recipe before querying. Keep all redirected outputs under `.local/`. Each query opens a read-only graph after checking its digest. The FY2026 file is the default. Use `--year 2025` for an earlier one.

```sh
just supply-review build > .local/resilience-graph/aggregate.json
just supply-review queue qualify --limit 100
just supply-review queue bids --limit 100
just supply-review sectors
just supply-review actions
just supply-review material Niobium
just supply-review pair 9640-331110
just supply-review links material:Manganese --limit 10
```

Use `just supply-review company UEI` with a returned twelve-character recipient ID. The answer separates reported names, direct award and subcontract roles and named purchase forms. Use `links firm:UEI` with the same ID for parent evidence. To run the comparison, keep the blank reader file and the completed copy separate. The tally rejects an untouched sheet.

```sh
just supply-review sample > .local/resilience-graph/reader.json
just supply-review tally .local/resilience-graph/returned.json
```

Use `queue shared` for all common suppliers with stable parent labels, `queue renewals` for few winners, fewer than five arrangements and sparse bids, and `queue sources` for literal text matches. The `pair` and `links` commands follow the displayed codes and typed identifiers. A limit of 1–100 bounds returned rows. The qualification list is in code order, with the full count on each result. The bids list ranks only the registered repeat-bidding rule.

## Refresh

For a new cut, supply a new private directory. The following command opts in to public downloads for missing ZIPs. The archive date identifies the Treasury prime file. The month selects two matched Census windows. The Treasury subaward export is generated on request. This can change even when the other files are unchanged.

```sh
R=.local/resilience-graph/another-cut
just supply-review collect "$R" --year 2026 --through 202610 --release 20261206 --history --download
just supply-review scan "$R"
just supply-review queue qualify --snapshot "$R" --limit 100
just supply-review material Manganese --snapshot "$R"
```

`collect` counts CSV records, checks hashes and writes a new `snapshot.json` before running the scan. It refuses to replace the receipt. For offline collection omit `--download` and `--release`, and provide `prime.zip`, `sub.zip`, `IMDB2510.ZIP` and `IMDB2610.ZIP` for the example. Repeat with `scan` to verify the same inputs. The source ZIPs and reference data are required when rebuilding. A changed digest, unmatched calendar or empty procurement population stops the check.

The optional `--history` reuses the lab's prior fiscal files, original agreements and previous graph. It supports FY2025–27 on this baseline. Without it the comparison uses one fiscal file and cannot detect year-to-year recurrence. The 2024 year-end Census reference must be distinct from both windows. The USGS, historical use, waiver, grade and historical agreement sources stay at their pinned vintages until deliberately updated. Refreshing a snapshot leaves both experiments and earlier snapshots unchanged.
