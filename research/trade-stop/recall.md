# Does a known manufacturer reveal Chinese manufacture?

**A named manufacturer with a stated location helps. Its recall history adds almost nothing.** On 1,295 US recalls from 2024 to 2026, manufacturer evidence raised balanced accuracy for Chinese manufacture from 0.718 to 0.751. The gain was 0.033, with a 95% percentile interval of 0.013 to 0.054 from 2,000 firm-cluster bootstrap draws. The stated role and location supplied 0.033 when added alone. History added alone supplied 0.002.

The [protocol](recall_protocol.md) and [digest of predictions](recall_lock.json) were committed before scoring, in `e3efcbf` and `7f0415b`. The [results](recall_results.json) hold aggregates only. The test is retrospective, since public labels and inputs arrive in one file.

## What was tested

The [CPSC recall API](https://www.cpsc.gov/Recalls/CPSC-Recalls-Application-Program-Interface-API-Information) returned 10,144 notices through 17 December 2026. Fitting stopped at the end of 2023. The test holds all 1,301 later notices. Five have no reported country and one could not be parsed.

China appears in 944 of the 1,295 labels. It is the only country in 910 and shares the label in 34. Labels come from CPSC's `ManufacturerCountries` field and stay out of the inputs for the notice being tested. They describe the country of manufacture, with no information on ownership or upstream parts.

| Method | Correct, of all | Recall | Precision | False positives, of 351 | Coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| Always answer China | 0.729 | 1.000 | 0.729 | 351 | 1.000 |
| Firm address, with any US address meaning US | 0.557 | 0.403 | 0.992 | 3 | 0.952 |
| Historical firm and brand links | 0.187 | 0.146 | 0.802 | 34 | 0.228 |
| Estimate without manufacturer evidence | 0.790 | 0.875 | 0.843 | 154 | 1.000 |
| Same estimate with manufacturer history | 0.792 | 0.876 | 0.844 | 153 | 1.000 |
| Same estimate with history and location | 0.828 | 0.918 | 0.856 | 146 | 1.000 |

Unknown answers count against *correct* and *recall*. The same code can target any country with at least 50 earlier labelled notices.

## What the comparison shows

- **Manufacturer evidence matters where it exists.** CPSC names a manufacturer in 322 test notices, 25% of the total. Balanced accuracy there rose from 0.711 to 0.889, and false positives fell from 30 to 7 of 166.
- **Location is close to the label.** The [disclosure rule, paragraph (h)](https://www.ecfr.gov/current/title-16/section-1115.27) requires both manufacturer identification, including importers, and the country of manufacture. A Chinese manufacturer address agreed with a China label in 121 of 122 test notices. CPSC reports both facts, so this measures disclosure. In the 1,127 notices without a foreign manufacturer address, manufacturer history changed balanced accuracy by 0.0006.
- **Links lose the full comparison on coverage.** The link rule classified 37 percentage points fewer notices correctly than the address rule, with an interval of 33 to 41 points. Of 1,295 notices, 954 involve no firm or brand seen from 2012 to 2023.
- **Links help when they apply.** In an exploratory look at the 295 linked notices, links classified 82% correctly and addresses 48%. Links called China wrongly in 34 of 138 linked notices without a China label. Vietnam was the reported country in 10 of those and the United States in five.
- **US addresses say little about origin.** The address rule answered United States 791 times and was right 139 times. It gave a different country for 509 China-labelled notices and abstained on another 55.
- **Importer disclosure carries origin information.** For a foreign-made product the same paragraph calls for identifying the US importer. Removing importer and distributor roles and locations worsened the Brier score by 0.013. It raised balanced accuracy by 0.020, so the 0.5 cutoff is poorly placed.

## Use in a wider supply chain study

1. Record a stated foreign manufacturer address in [its own evidence field](chains.md). Use it as a strong lead for manufacture. Require separate evidence for the plant, ownership and components.
2. Treat a US firm address as evidence about the seller. Leave manufacture unknown.
3. Use earlier links next, with their date and the share of linked notices that agree. Sourcing changes make old links wrong.
4. Report the prior separately. Always answering China scores 0.729 here because recalled products are a selected group.

An exploratory rule in this order, falling back to the address rule, classified 63.4% of notices correctly. The address rule reached 55.7%. The combined rule had 35 false positives and the address rule had three. This order was chosen after scoring and needs a fresh test.

## Limits

- Recalls are selected by hazard, enforcement and reporting. These rates do not estimate the Chinese share of US goods.
- The forced estimate has a false positive rate of 0.416. Requiring a probability of at least 0.8 for China or at most 0.2 against it lowers coverage to 0.568. False positives fall from 146 to 25, which is 15% of the non-Chinese notices that still receive a call.
- Calibration is weak in the middle. Notices given 30–40% were Chinese 60% of the time. Notices given 60–70% were Chinese 43% of the time.
- Transfer to smaller countries is poor. The full estimate found 1 of 45 products from Vietnam, 2 of 19 from India and 11 of 38 from Taiwan.
- For novel firms and brands, balanced accuracy was 0.694 with a false positive rate of 0.539.
- Appliances and electrical goods reached 0.792 and furniture 0.591. Product families are keyword groups.
- Name matching is exact after removing legal suffixes. It misses renamed firms and subsidiaries and can join unrelated firms with the same name.
- The API gives the current text of old notices. Earlier versions were unavailable.
- Secondary intervals have no multiplicity adjustment.

## Reproduce it

Use any environment with Python 3.12 or later. Only the tests need `pytest`. With the saved raw file, no network is used.

```bash
D=.local/trade-stop/v1
python -m pytest -q research/trade-stop/test_recall_benchmark.py
python research/trade-stop/recall_benchmark.py replay "$D"
```

The replay splits the raw file in a temporary directory, applies the [frozen parameters](recall_parameters.json) and checks the locked prediction digest and the result table. It then removes **all** test-period labels and regenerates the predictions. All 1,301 frozen estimates agree. The two rolling comparisons can use earlier labels and are excluded from that check. This catches computational leakage through the country field. The common disclosure mechanism remains.

The code digest refers to `7f0415b`. Subsequent changes sped up intervals, added exploratory summaries and made replay read-only on the archive. The repository holds the protocol, lock and aggregates. The only raw file needed here is the first row. The other rows are private intermediates.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `recall-cpsc-all.json` | 28,025,312 | `a963c1bf96862f1c46688ff6ad44cc2332e655d41f24a0751aae6a6aeefaa43a` |
| `recall-inputs.json` | 4,028,007 | `94f6075e482cfa66f4b7b257e0a363c4f60a030ebe57c657321a665c6a3230e2` |
| `recall-labels.json` | 633,484 | `29d7297e581b5c01ddcafbcb33979ea8a1279cd3e27dccde8a4156ce5fd4d7d5` |
| `recall-predictions.json` | 2,381,945 | `4bb59f914721c62025e8bf21b556b32c200e8ff20140523d4c025a22283d7aa6` |

[Files](files.json) records the request, digest and rule as of 2 December 2024. [Search](search.json) records the queries and coverage. Records are keyed by CPSC `RecallID`. Running `fetch` in a new, empty directory creates a different input version.

## Literature checked

The local library held PubMed snapshot `full-pubmed26n1767` and arXiv snapshot `reading-04566c8439fd6f69`. Fourteen queries on titles and abstracts, without date filters, covered recalls, country of origin, supplier identification, link prediction and firm linkage. The first eight hits per query were screened by title. No screened title described a benchmark for manufacturing origin.

Two abstracts use the same recall source for other questions. [RECALL-MM](https://arxiv.org/abs/2503.23213) studies hazards in CPSC recalls. [Restrepo and Abrahams](https://doi.org/10.1136/ip-2026-046171) (PMID 42498514) trace relisting of 79 recalled toys from CPSC and the EU Safety Gate. Neither supplies a number used here.

## Failures and next check

- The first link rule broke ties alphabetically, which favoured China. It was replaced before the protocol was fixed. The rule now returns every country above the share.
- CPSC product types are blank in many notices, so the model uses product names.
- The API returns no manufacturer or importer identifiers in notices from 2012 to 2023, which forced matching on names.

The next useful test is a second public source with reported origin and a different selection process, such as EU Safety Gate alerts. Freeze this model and the exploratory order before reading its labels.
