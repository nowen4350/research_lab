# How the trademark and Defense search was checked

[Findings](mark-influence.md) · [Commercial evidence](mark-channels.md) · [Results](mark_results.json) · [Evidence manifest](mark_evidence.json)

Could a mark, a parent or a product identify a documented connection missed by the seller’s legal name? We looked retrospectively. A qualifying graph addition needs a seller ID, a dated commercial report and a separate issuer record supporting the chain in that period. We chose thresholds, companies and examples after inspecting hits. No withheld labels, predictive comparison, probability sample or estimated total exposure. The [blind invoice question](../../frontier/questions.md#capacity-chips) remains open.

## Replay

Start with `just verify-mark-influence` for public tests of the rules, totals, dates and false matches. The following checks run offline. Set `INPUT` to a private directory containing `web/` with the 144 saved files named in the [manifest](mark_evidence.json), and `source/` with the read-only collection root. The default directory is `.local/mark-influence/v1`.

```sh
just verify-mark-influence-data "$INPUT"
just verify-mark-recount "$INPUT"
just verify-mark-influence-collections "$INPUT"
```

The first check needs only `web/`. It verifies digests and re-reads the parent filings and three order–contract pairs. The second needs only `source/`. It counts directly from the archives with Arrow, independently of the study database. The third joins the two, rebuilds all 62 tables in a fresh private directory and compares the resulting bytes to Git. The first two checks alone cannot validate the joined results.

For the frozen version use the following commands. The first three use Git or the private release archive. The final two need the same external directory as above.

```sh
just replay mark-influence-v1 mark-influence
just replay mark-influence-v1 mark-influence-data
just replay mark-influence-v1 knowledge
just replay mark-influence-v1 mark-recount "$INPUT"
just replay mark-influence-v1 mark-influence-collections "$INPUT"
```

The external root holds `source-cache/` with the [locked collections](../../data/collections/), `industry/` with [annual subawards](../production-graph/years.json) and [August extracts](../production-graph/vintages.py), and `patents-history/` with the [earlier shards](../material-paths/history.md). Use the existing verified cache projections. Raw input hashes, code and results are checked separately. The input directory can use links to the existing archives.

The [runner](mark_influence.py) uses four threads and a 12 GB DuckDB limit. It needs the locked environment, read-only source-cache projections and ZIPs, both August extracts, annual subawards, patents-history and the 144 private files in the manifest (134 distinct digests) including one review ledger. No network on replay. [Source verification](mark_inputs.py) precedes the screens. The [record checks](mark_records.py) match 16 individual positive actions, two options and 39 reports to public API records, including five Prestolite reports across four buyers. Three orders also match the underlying contracts by key, recipient and performance period. This checks transcription against the same source.

Public pages were checked on 29 December 2026. The manifest records requests for 143 saved responses. The SEC closing reports linked for Planar and Lexmark and [GAO decision B-421566](https://www.gao.gov/assets/830/827207.pdf#page=2) were checked online. The GAO decision supplies the Army’s account of the earlier upgrade contract. The archive download returned HTTP 403, so this historical account sits outside the offline checks and supplies no input to the counts. The replay uses the Leyard filing and the lab’s Lexmark dates. The 2024 Broad-Ocean report is saved from the East Money mirror. Some assignments required reading scans. The [issuer parser](mark_disclosures.py) verifies specific table cells. Recheck the cited passages for interpretation.

### Comparing tasks

After finding the GAO decision, we searched the two Defense prime archives for evidence against an exclusive relationship. We checked the depot’s award descriptions for storage and retrieval, warehouse management or data migration. The [Mattox award response](https://api.usaspending.gov/api/v2/awards/CONT_AWD_W912NW25P0007_9700_-NONE-_-NONE-/) retrieved 29 December 2026 agrees with the FY2025 record on award, buyer, date, obligation, solicitation and offer count. This is another view of the same source. We selected this comparison after seeing both outcomes.

`just replay mark-tasks-v1 mark-tasks` uses two archived USAspending responses. The [check](mark_tasks.py) pairs each award with its own solicitation, service description, seller and competition fields and verifies that the migration award falls inside the maintenance term. It reuses `web/dematic.json` and adds `checks/mattox.json` separately from the 144 original files. With those two paths under `$INPUT`, use `just verify-mark-tasks "$INPUT"` for the current tree. The historical search and GAO reading are outside this two-record check.

## Filing and company denominators

[USPTO mirror](../../data/collections/trademarks-v1.json) revision `8ebca96fccb92622b2892676620a444ede336f57`, [parts](../../data/collections/trademark-parts.json), through 30 November 2026. No orphan owner rows. Of 14,456,825 unique serials, 12,945,835 have text. Uppercase, replace runs outside A–Z and 0–9 with spaces, retain one to three words, 3–48 characters including a letter. This leaves 10,866,698 cases. Designs and other scripts are poorly covered. Whole signs only, with consecutive tokens.

The [owner screen](mark_frame.sql) keeps legal suffixes and removes punctuation and spaces for name keys. Reuse [entity codes and role conventions](../leverage/companies.md#two-names-out-of-26) 03, 09, 10, 11, 16, 99. This broad filter yields 26,073,544 nonempty rows. Require both recorded country fields to agree. Mainland agreement on 2,069,391 rows excludes 186 jurisdiction-only and 921 address-only. The 874,865 distinct key–serial pairs include overlapping roles. Excluding miscellaneous code 99 leaves only 119,266 mainland keys.

| Jurisdiction | Filings, all roles | Name keys | Original applicant keys | Unique candidate LEIs |
| --- | ---: | ---: | ---: | ---: |
| Mainland China | 823,350 | 528,873 | 467,012 | 862 |
| Hong Kong | 67,350 | 27,881 | 23,410 | 344 |
| Taiwan | 39,478 | 15,188 | 14,454 | 154 |
| Macao | 359 | 115 | 102 | 0 |

Role 10 reproduces 763,278 mainland applications. Role 30 appears on 561,179 registrations. Higher roles occur on 95,144 serials, an ASGN event on 125,306 and both on 93,391. Neither dates a sale. We checked 33 serials in Assignment Center, 80 entries and 11 empty responses. An empty response cannot certify unbroken title.

[GLEIF, 21 December 2026](../../data/collections/gleif-v1.json), 3,535,322 entities. Match at least six characters, same jurisdiction, ACTIVE, legal name or first projected other name or transliteration. For mainland keys, six ambiguous, 528,005 unresolved including short keys, 862 with one candidate across 4,787 filings. Of those 862 LEIs, 854 have authority RA000092 and only 100 have ISSUED status. Treat them as candidates. Reject multiple active published ultimate consolidators. Relationship periods do not date acquisitions. Of 530 foreign children under mainland groups, 32 joined title roles across 375 serials and 20 groups.

## Orders and the existing graph

The [Defense award archives](../../data/collections/contracts-v1.json) use awarding agency 097. FY2025 has 4,490,292 actions in the 6 December 2026 extract. Partial FY2026 has 2,529,673 through 4 August in the 6 August extract. The [earlier FY2025 extract](../production-graph/vintages.py) adds only a revision check. The [description search](mark_spend.sql) reduces 7,019,965 actions to 6,344,947 positive, 6,344,921 with text and 6,343,596 with one valid 12-character seller UEI across positive actions per award. These cover 6,149,845 awards. [FY2011–26](../production-graph/years.json) adds 2,323,335 reports, 2,274,204 eligible on 170,245 prime keys. Require positive amount, seller ID, prime key and description. Together there are 6,576,644 distinct normalized descriptions. Use transaction language, excluding base text carried forward.

**The two search orders matter.** Exact seller keys on the full roster hit mainland trademark parties on three of 51,962 prime IDs and nine of 76,755 subrecipient IDs. All three prime IDs were US-coded. Two share a key. None of the 148 positive actions contained the associated marks. The listed goods include lights or safes while orders include software and engineering. We accepted none of those three identities. The [patent comparison](../material-paths/history.md) adds 10,134 shared keys across 2,706,519 applications in 2021–25, last vintage partial. Only one key also matches a prime label.

The [parent screen](mark_industry.sql) requires a different parent label matching a mainland party. Four prime IDs on 42 actions fall to two on 25 positive actions with a prior registration and no cancellation by that day. Twelve supplier IDs on 410 subreports fall to nine on 250 reports by the same rule. We followed the Sunward name to its subsidiary table and Weichai’s hydraulic investment to KION’s filings. KION’s 193 and 184 rows in 2024 and 2025 each give one exact vendor, Dematic. Folding accents also reaches German STILL. We excluded it from the US and Canadian comparison. Across 70,671 US awards with eligible positives on multiple days, 279 changed from an external parent ID to the seller’s ID at least once. Dematic’s pattern recurs elsewhere.

[Rebuilding](mark_network.sql) the [FY2025 network](network.sql) reproduces all seven edge counts including 749 SEC–LEI links and 41,954 buyer–supplier pairs. Among 59,731 procurement IDs, 5,493 have normalized legal-name registry candidates. Only the known KUKA path reaches an explicit mainland ultimate in this join. Dematic stops at KION. Our supplement uses only four reviewed, unique FY2025 supplier IDs. Removing an ID deletes incident pairs. A buyer is isolated only if it loses its last external link. This diagnostic holds other transactions fixed. New bids, replacement qualification and unreported suppliers would change actual outcomes.

**Prior discoveries.** Jinan’s wafer reports and the Dill, KUKA and Lexmark relationships were already documented. The production and robot graphs supplied 30 labels each. The sign filter kept 28 and 30, of which four and seven recur in prime descriptions. It kept 17 of 51 leverage labels and three of five route labels. One from each set recurs. These searches overlap and cannot transfer a design’s parts list to an order. A case-insensitive search of the base commit’s research files found no Dematic, Avmax, Prestolite or Planar Systems reference. The new result is the dated attribution of previously visible supplier records.

### Counting a report

As a separate check after seeing the results, we asked whether repeat reports explained the high parent match count. Run this against the private `study.duckdb` produced by the full rebuild. The [network query](mark_network.sql) checks that each selected label has one supplier ID. The query below retains every FY2025 row for those IDs.

```sql
WITH ids AS (
  SELECT DISTINCT seller FROM sub
  WHERE fy = 2025 AND label IN ('PRESTOLITE ELECTRIC INC', 'PLANAR SYSTEMS, INC.',
    'AVMAX AIRCRAFT LEASING INC.', 'DEMATIC CORP')
)
SELECT count(DISTINCT report), count(DISTINCT award),
       count(DISTINCT (award, subnumber)), count(DISTINCT (buyer, subnumber)),
       countif(award IS NULL OR buyer IS NULL OR nullif(trim(subnumber), '') IS NULL)
FROM sub WHERE fy = 2025 AND seller IN (SELECT seller FROM ids);
```

We get 57 report IDs, 20 prime awards, 57 award and subaward number pairs, 50 buyer and subaward number pairs, and zero missing keys. Buyers can use a number across awards. Neither counting convention establishes how many distinct items were delivered. The seven buyer–supplier pairs are a better count of the relationships we can document.

## False matches and controls

Of 637,747 mainland signs, 505,565 have a registration. Strictly between registration and cancellation if present, 5,576 appear on 1,297,547 prime awards. That includes ordinary language. We reviewed two complete, deliberately small slices against the recorded goods and product context. One reviewer, no blinding, one judgment per sign–award. The private ledger and digest preserve the 105 judgments.

| Retrospective slice | Fits | Conflicts | Unclear |
| --- | ---: | ---: | ---: |
| At least five letters/digits (2,421 signs), one corporate title key worldwide with a mainland title in date (434), sign in legal name (56 signs on 3,257 awards), then exactly one award | 4 | 21 | 7 |
| Indirect chain inside registry dates (56 signs on 17,360 awards), at least six characters and at most ten awards (20 signs) | 13 | 50 | 10 |

The four direct fits were [SHINING 3D](https://www.usaspending.gov/award/CONT_AWD_W912NW25P0041_9700_-NONE-_-NONE-) (90639906, [scanner p. 8](https://campaign.shining3d.com/hubfs/FreeScan%20Combo-EN%2020220209-V1.1.pdf?hsLang=en#page=8)), [RAKwireless](https://www.usaspending.gov/award/CONT_AWD_SPE8EL25FJ4Q9_9700_SPE8EJ21D0025_9700) (79332341, [repeater p. 1](https://downloads.rakwireless.com/Meshtastic/Quick%20Start%20Guide_WisMesh%20Repeater%20Mini.pdf#page=1)), [Mindray](https://www.usaspending.gov/award/CONT_AWD_W81K0025PA134_9700_-NONE-_-NONE-) and Quectel. The indirect fits were ten LEDVANCE, two OCTRON and one NEXSEAL. INVICTUS headsets and spine items conflict with welding goods. DAYLIGHT stayed unresolved. For every fit, the action named a sign absent from seller, trade and parent labels on the award. No label exactly matched a corporate holder key. Counting every uncertainty as a fit raises 17 to 34 of 105. No receipt verified.

Five awards paired DJI with OSMO, MAVIC or ZENMUSE on one action, excluding nested phrases and requiring the same original registrant and unique registry candidate. Four code US origin. DJI alone also finds two awards coded DJI for Djibouti. DELL, the positive retrieval control, appears on 1,638 awards including 226 with the name in a seller or parent field. Two invented strings had zero hits.

### Matched applicants

[Match](mark_peers.sql) one eligible filing per original country–name key without replacement. Require one qualifying original, key length ≥6, first listed class, 2010–23 filing and live registration on 30 September 2024. Match by filing year, class, code 99, word count, digit, sign length (3–4, 5–7, 8–11, longer) and portfolio size (1, 2–5, larger). Digest order breaks ties. Of 212,314 mainland and 81,821 pooled JP/KR/DE/GB/FR/CA/AU/NL/CH/IT keys, 36,647 pairs remain.

| Keys with a hit in the same eligible prime universe | Mainland | Peer |
| --- | ---: | ---: |
| Whole sign in action during registration | 1,183 | 3,815 |
| Whole sign in a seller, DBA or parent label, including raw labels | 577 | 2,266 |
| Exact legal key in those fields | 2 | 136 |
| In description only | 765 | 2,035 |

Both sides hit descriptions in 402 pairs. [Name tests](mark_compare.sql) allow the whole window and never cross fields. In a stricter check, reject both members if either sign has fewer than six letters or digits combined or belongs to another key in the eligible filing pool. In the remaining 22,199 pairs, description hits fall to 92 and 364, respectively, with 80 and 313 in descriptions alone. Generic words, industry mix within class, alias availability and unmatched portfolios prevent interpreting counts as sourcing rates.

Of 1,640,023 eligible filings across countries, most [counsel and office](correspondence.md) clues on matched mainland filings recur on other keys (24,985/25,089 counsel, 18,475/18,593 offices, 4,020/36,647 signs). Among uniquely mapped applicants with explicit consolidation, 906 of 2,405,951 US–foreign LEI pairs share an ultimate. Common groups occur on 307/2,227 pairs sharing attorney text, 152/2,117 sharing street and ZIP, 3/199 sharing marks and 201/339 sharing the first six legal-name characters. Without that prefix, sharing both counsel and office produced 65/811 against 126/1,291 with counsel alone. The clues concentrate related firms in this subset but mostly collide. Only two mainland entities were eligible and neither shared a clue with the US side. No mainland calibration.

### Combining a name prefix and counsel

In a follow-up using the [published tables](mark_results.json), we asked whether two clues together would shorten the review list. The denominator is the 911 US and 2,641 foreign applicants mapped to unique legal entity identifiers with a reported ultimate consolidator, giving 2,405,951 cross-border pairs. We counted each pair once. We summed `linked_groups` across the two office flags to compare the first six normalized legal-name characters and exact attorney text after trimming and uppercasing. The clues can come from different filings for the same pair.

| Matched fields | Common ultimate parent | Pairs | Share |
| --- | ---: | ---: | ---: |
| Counsel without prefix | 191 | 2,102 | 9.1% |
| Prefix without counsel | 85 | 214 | 39.7% |
| Both | 116 | 125 | 92.8% |

**The combined screen misses 790 of 906 related pairs.** It is useful for choosing which records to check first in this sample. Only two mainland Chinese applicants entered this comparison and neither supplied a match. We cannot transfer this rate to China. The same names helped identify companies in the registry. Large portfolios create more chances to match and the pairs are dependent. These are retrospective comparisons against the recorded accounting group, with no test of state direction.

One group supplied 44 of the 116 matches across 43 recorded parents. Removing every pair involving that group on either side left 72 matches in 74 pairs. Reproduce the concentration check against the rebuilt `study.duckdb` using the [matched pairs](mark_peers.sql) and [applicant groups](mark_paths.sql).

```sql
WITH matches AS (
  SELECT overseas, domestic FROM cross_pairs GROUP BY 1, 2
  HAVING bool_or(kind = 'prefix') AND bool_or(kind = 'counsel')
), links AS (
  SELECT a.parent AS u, b.parent AS v FROM matches
  JOIN applicants a ON a.lei = overseas AND a.co <> 'US'
  JOIN applicants b ON b.lei = domestic AND b.co = 'US'
), biggest AS (
  SELECT u AS id FROM links WHERE u = v GROUP BY u ORDER BY count(*) DESC, u LIMIT 1
)
SELECT count(*), countif(u = v), count(DISTINCT u) FILTER (u = v),
       countif(u = id AND v = id), countif(u <> id AND v <> id),
       countif(u = v AND u <> id) FROM links CROSS JOIN biggest;
```

### Dates that break a match

- The [Lexmark sale](https://www.sec.gov/Archives/edgar/data/1770450/000119312525155007/d91487d8k.htm) splits 183 positive actions mentioning Lexmark. We found 77 inside the [investor period](../production-graph/periods.json) and excluded two on 1 July 2025. Afterward, 104 actions across 103 awards would be misdated by carrying that ownership forward.
- Twenty-one FlipChip reports naming Huatian collapse to one award–number pair on 11 December 2013. [Completion was 1 April 2015](https://www.prnewswire.com/news-releases/tianshui-huatian-technology-company-ltd-announce-the-acquisition-of-flipchip-international-llc-300075294.html). Reject all 21 for that ownership period.
- US registrant → later mainland owner → US prime name produced two name pairs, four serials, three seller IDs. Besides Yaham, the [2005 corrective filing, pp. 3–4](https://assignmentcenter.uspto.gov/ipas/search/api/v3/public/download/trademark/3096/0600) identifies Hong Kong and an undivided half for MARKSMAN and MAPSTAR (74509049, 75415464). The [2025 Navy order](https://www.usaspending.gov/award/CONT_AWD_N6426725FG101_9700_GS07F9617S_4730) names a different product. The corresponding subcontract search found 22 serials. LOREX (86710837) passed to Dahua in 2018 (6336/0783) and back to a Canadian holder in 2022 (7929/0453). The six reports matching the former US registrant ended in May 2016.

## Search limits

Searched the local library first. PubMed `full-pubmed26n1767-e21942ab6af869c6` covers 41,559,710 records with 29,746,049 abstracts. Abstract scope, no date filter, newest five, AND within each line below. All six returned zero.

```text
"trademark*" "defense procurement"
"trademark*" "beneficial ownership"
"trademark*" "supply chain" China
"China" "military procurement"
"entity resolution" procurement
"trademark*" "corporate ownership"
```

Also zero on 167,600 local physics records and the wider arXiv snapshot `64afbfa92b18789ab91e5f6cb84543202187d49a` (1,730,536 IDs, 1990–2026, title and abstract substrings without the asterisk). Trademark alone returned 105. Poor coverage of law and business. Online follow-up used serial numbers, award keys, claimant and subsidiary names in US, Canadian, mainland, Hong Kong and European records. The [earlier brand](../production-graph/brands.md), [distribution](../production-graph/distribution.md), [supplier](../leverage/companies.md) and [chain](../trade-stop/chains.md) studies supply comparisons. No attribution from trade concentration. The December PUB LOG file index does not establish approved sources. DLA’s bid site returned only a consent screen for SPE7L019RX059 and SPE7L720RX001. Lower tiers, licenses, contract changes and end users remain incomplete.
