# Which connection to China can we actually document?

**A non-Chinese origin finding can coexist with a Chinese compressor in every documented variant.** Five of seven deliberately selected non-China rulings meet that description. This establishes a mechanism and identifies records worth checking. It supplies no rate for the market. A different example follows two Indonesian export leads to a Chinese group without assigning their component origin.

[Cases](processes.json) · [Dated relationships](routes.json) · [Results](chains.json) · [Recall benchmark](recall.md) · [Previous company study](../leverage/companies.md)

## How the search works

[The reader](chains.py) accepts a country code, a dated evidence file, a cutoff date, an optional age limit in days and an entity or product identifier. A record carries a subject, relation, object, evidence date, source and scope. Separate direct disclosures about a product, the jurisdiction of its reported manufacturer or exporter and links through an identified group. Follow the reported chain until the evidence ends or repeats an entity. Return the sources and dates along each path, conflicting or other countries, and the first unsupported step. Missing input origin stays unknown.

1. An origin ruling covers a particular set of facts and purpose. Store the assembly country, final ruling and component alternatives separately. Report whether a country appears in all, some or none of the disclosed alternatives. An absent part is unobserved.
2. For corporate links allow an explicit consolidation or reported group relation, including multiple steps. Require a source for each. Keep manufacturer and exporter roles separate. Dates are dates of evidence. A mix of report dates is flagged and establishes no continuous ownership.
3. A minority holding, commercial agreement, shared lawyer, similar name, brand, patent, trademark or aggregate market share can prompt investigation. The traversal stops there. A 99% global production share would still leave room to source a small order elsewhere. To force a lower bound, show required quantity exceeds **all** verified supply of the same grade available outside the country after other commitments. See [the earlier coverage test](../continuity/capacity.md).
4. Check the result against held-out disclosures. On the [consumer recalls](recall.md), the statistical model gave a false China answer for 146 of 351 non-China notices. High-scoring names alone do not justify adding a confirmed manufacturer edge. A graph has to preserve uncertainty as well as links.

```bash
python research/trade-stop/chains.py rulings --country CN --until 2025-06-01
python research/trade-stop/chains.py DRPTHP09Y32351A --country CN
python research/trade-stop/chains.py 25-320 --country TH --lookback 730
python research/trade-stop/chains.py km --country DE
```

Replace the evidence file with `--file path.json` using the schema in [routes.json](routes.json). This method queries reviewed records. A new name in an unstructured filing needs entity resolution and verification first.

## Tests on customs rulings

These eight public US Customs and Border Protection records were selected because they discuss component facts or useful counterexamples. Dates, locators and reviewed alternatives are in [processes.json](processes.json). The offline [copies](files.json) are CustomsMobile mirrors, with date and text checks. Follow the official identifiers below when revisiting a case. Seven decisions concern trade remedies and one concerns marking. Do not apply their conclusions to a different model or year without new evidence.

| Ruling | Scope | What can be inferred |
| --- | --- | --- |
| [H320036](https://rulings.cbp.gov/ruling/H320036) | MS/COM window | Thai origin with Chinese compressor and copper/aluminium inputs |
| [H320037](https://rulings.cbp.gov/ruling/H320037) | PH/PD portable | Thai origin with Chinese compressor and materials |
| [H321787](https://rulings.cbp.gov/ruling/H321787) | X2 outdoor split | Thai origin with Chinese compressor and valve |
| [N316844](https://rulings.cbp.gov/ruling/N316844) | Hisense window | Thai origin with Chinese compressor, remote and unfinished coils |
| [N322266](https://rulings.cbp.gov/ruling/N322266) | Hisense window platforms | Thai origin with Chinese compressor and motor |
| [N348913](https://rulings.cbp.gov/ruling/N348913) | Heat pumps | Indian origin in three cases, assembly in China or India, compressor origin varies, Chinese controls |
| [N352739](https://rulings.cbp.gov/ruling/N352739) | Thai rooftop units | Thai origin with two Korean compressors or one Korean and one Chinese |
| [N350773](https://rulings.cbp.gov/ruling/N350773) | GDHP820035DR1 | Korean assembly, Chinese origin for marking |

The first six non-Chinese cases name at least one Chinese input in every reviewed version. The seventh allows a version without a named Chinese input. Some decisions concern related companies or products. They cannot establish a minimum fraction of [current Thai sales](factories.md). A ruling describes the facts presented, which can predate or differ from actual production.

## From an Indonesian export lead to a corporate report

US counts from Indonesia rose by 810,066 in [January–October](cooling.md). In 2024 [Midea announced plans](https://www.midea.com/id-en/news/2024/target-produksi-pabrik) to make window units in Indonesia for US export. A [certificate entry for PT Jaya Refrigeration Equipment](https://qdos.equalassurance.com/Public/ClientDetails.aspx?jobNumber=JRQQ01) covers manufacture of household air conditioners. The [March 2026 Midea filing, p. 5](https://disc.static.szse.cn/disc/disk03/finalpage/2026-03-31/c16dd52f-5c61-4318-8654-95db7606690e.PDF#page=5) lists PT Jaya at 100% in Indonesia and separately lists Midea America. [Daikin](https://www.daikin.com/press/2025/20250520) also reported Indonesian manufacturing. Neither the national increase nor the whole US supply is assignable to any one of them.

Two May 2026 rows of a [commercial preview](https://www.tradeint.com/search/united-states/import-data/hs-code/841510/) named PT Jaya as exporter and Indonesia as origin. The importers were hidden. On December 25 the displayed rows for DRPTHP09Y32351A and DRPTHP12Y32351A showed 95 counts each. Only readings and locators are saved. The mutable preview lacks independently archived manifests. Treat both paths as leads.

| Model suffix | kg per displayed count | Sheet net kg | Sheet shipping kg | R32 kg if 95 complete |
| --- | ---: | ---: | ---: | ---: |
| 09Y32351A | 47.66 | 47.49 | 51.48 | 60.87 |
| 12Y32351A | 49.22 | 49.99 | 53.98 | 72.18 |

[The calculation](chains.py) uses 0.45359237 kg/lb and the [Durastar sheet, pp. 1 and 4](https://fergusonprod.a.bigcontent.io/v1/static/10207068_c8ac5a51-e1cf-4d81-8ff9-ae3180f99749_specification#page=4). Both masses are within 1.6% of net but more than 7% below listed shipping weight. The count interpretation is plausible and unresolved. The conditional charge is about 133 kg of R32. No reported buyer, refrigerant origin, confirmed plant shipment or share of national volume follows. These packaged terminal models cannot verify the announced window-machine plan.

The [Indonesian announcement](https://www.midea.com/id/news/2026/government-visit-rac-factory) and its [English version](https://www.midea.com/id-en/news/2026/government-visit-rac-factory) report three million total units yet enumerate 2.25 million air conditioners, one million refrigerators and 367,500 washers. The listed items sum to 3.6175 million. The discrepancy survives translation. Keep it out of a capacity estimate pending reconciliation of dates and coverage.

## Controls from the existing graph

Recheck the US KUKA company's direct German and ultimate Chinese group reports, the separate US consolidated group `cc`, and the GD manufacturer in [the prior cooling study](../leverage/cooling.md). Recall 25-320 names China and Thailand at group-of-models level. The group graph also contains a minority investment and an agreement. Neither licenses assignment of all variants to one buyer. [Reviewed counsel records](../leverage/companies.md) show exact matches with widely varying breadth. [The prior registry](../leverage/companies.json) and [reviewed roles](../leverage/relationships.json) are checked on replay.

A useful falsification would replace the preview with matched shipment and plant records, then compare compressor part numbers and manufacturer declarations with the ruling variants. New evidence of a change should age out the old claim and leave the older report in the graph.
