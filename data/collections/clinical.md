# Imaging, cases and medical supply chains

The [collection commands](README.md#rebuild-or-query) restore compressed source archives and rebuild local DuckDB files. The public repository contains recipes, identifiers, digests and aggregate checks. Keep clinical text, images, individual labels and database files private. Respect each provider's terms and cite the original sources. Data availability does not establish clinical validity.

## Check the links

Run these [eight aggregate checks](clinical_checks.sql) with the seven named caches built.

```sh
just collections sql --collection medicaid-v1 --attach mc=medcases-v1 \
  --attach pmc=pmc-biliary-v1 --attach imgs=lidc-sample-v1 --attach lidc=lidc-v1 \
  --attach fund=global-fund-v1 --attach nih=chest-v1 < data/collections/clinical_checks.sql
```

For a local diagnostic retrieval experiment, query only the case prompt. Keep the held-out split separate. Titles, reasoning, article text and linked papers can reveal the answer.

```sh
just collections sql --collection medcases-v1 -c "SELECT pmcid, case_prompt FROM base.train
  WHERE case_prompt ILIKE '%jaundice%' ORDER BY pmcid LIMIT 3"
```

## Imaging and cases

| Lock | Coverage and interpretation |
| --- | --- |
| [medcases-v1](medcases-v1.json) | [Stanford MedCaseReasoning](https://huggingface.co/datasets/zou-lab/MedCaseReasoning) has 14,489 distinct published case identifiers. The original train, val and test tables have 13,092, 500 and 897 rows. Questions and reasoning are derived from publications. |
| [pmc-biliary-v1](pmc-biliary-v1.json) | 193 [PMC](https://pmc.ncbi.nlm.nih.gov/tools/openftlist/) articles and 983 top-level text sections. The [selection](biliary-selection.json) pins the title query, years 2015–25, article versions, checksums and CC BY or CC0 status. Three PMCIDs also occur in MedCaseReasoning. A case series can describe several people. |
| [chest-v1](chest-v1.json) | [NIH ChestX-ray14](https://docs.cloud.google.com/healthcare-api/docs/resources/public-datasets/nih-chest) via a [pinned mirror](https://huggingface.co/datasets/alkzar90/NIH-Chest-X-ray-dataset/tree/e1cf4efdf2b75a8ac7bbed039a90efd04873716b/data). 112,120 image records for 30,805 patient identifiers. All 984 boxes match metadata for 880 images. Report-derived labels are imperfect. Pixels and the separate form-gated expert panel are excluded. |
| [lidc-v1](lidc-v1.json) | [TCIA LIDC-IDRI](https://www.cancerimagingarchive.net/collection/lidc-idri/) has 1,308 series for 1,010 subjects. All 1,319 XML documents join by series UID. The release includes 1,036 second-round CT documents and 283 radiograph documents, with 5,206 reading sessions and 44,903 marks including non-nodules. Multiple documents may cover the same series. The separate NBIA collection index lists 157 names. |
| [lidc-sample-v1](lidc-sample-v1.json) | Two CT series (65 and 87 slices), six CR and six DX series, all from LIDC. We chose the smallest series by published bytes within each modality, then UID. This biases the sample. All 14 match the expected image counts. Thirteen have associated XML. Across the full catalog, 14 radiograph series have no linked XML. |

The DICOM ZIPs contain pixels and license files. Tables ct0, ct1, cr0–cr5 and dx0–dx5 index members by series and instance UID. Use the source SHA-256 plus `.zip` to locate the private archive. We checked archive integrity, DICOM headers and series counts. We did not score image quality. Join sessions to reports on document, then marks on document and ordinal. Session ordinals are local to a document. The XML retains original regions and coordinates. These second-round CT annotations cannot identify how an individual reader changed an initial opinion. Cite [Armato et al. and TCIA](https://doi.org/10.7937/K9/TCIA.2015.LO9QL9SX) under the collection's CC BY 3.0 terms.

## Products, prices and purchases

| Lock | Coverage and interpretation |
| --- | --- |
| [drugs-v1](drugs-v1.json) | [openFDA NDC](https://open.fda.gov/apis/drug/ndc/download/) has 139,050 products and 257,753 package rows. The [Orange Book](https://www.fda.gov/drugs/drug-approvals-and-databases/orange-book-data-files) adds 49,166 products, 22,833 patent rows and 2,480 exclusivity rows. Keep application type, number and product number together. Labelers can differ from manufacturers. |
| [medicaid-v1](medicaid-v1.json) | [Weekly NADAC](https://www.medicaid.gov/medicaid/nadac) and [state drug utilization](https://www.medicaid.gov/medicaid/prescription-drugs/state-drug-utilization-data) for 2024–25. There are 31,654 shared 11-digit NDCs in 2025. Align units and dates before comparing prices with reimbursement. Preserve suppression, geography and program. Never sum national and state totals together. |
| [gudid-v1](gudid-v1.json) | [AccessGUDID](https://accessgudid.nlm.nih.gov/download/delimited) December 1, 2026 full delimited archive. The four projected tables link 5,295,312 devices to identifiers, product codes and submissions by PrimaryDI. One device can have several codes. |
| [device-registry-v1](device-registry-v1.json) | Nine [FDA registration and listing files](https://www.fda.gov/medical-devices/medical-device-establishment-registration-device-registration-and-listing/establishment-registration-and-medical-device-listing-files-download) include 45,329 establishment rows and 339,607 listing links. Use REG_KEY and KEY_VAL with role information. Two rows have ambiguous delimiters. The projection leaves their name and street fields empty. The ZIP preserves both raw rows. Registration does not establish sales volume. |
| [global-fund-v1](global-fund-v1.json) | The [Global Fund transaction summary](https://www.theglobalfund.org/en/sourcing-management/price-quality-reporting/) has 99,591 distinct primary keys and 298,773 measure rows. Each key has three measures covering packs, pack price and total product cost. Filter by measure before aggregating. Preserve status, dates and currency. |

## Economic context

| Lock | Coverage and interpretation |
| --- | --- |
| [m3-v1](m3-v1.json) | [Census M3](https://www.census.gov/manufacturing/m3/historical/timeseries.html) monthly shipments, new orders, unfilled orders and inventories. The 291,096 cells include blanks. Preserve adjustment flags in series codes. |
| [qcew-v1](qcew-v1.json) | [BLS QCEW](https://www.bls.gov/cew/downloadable-data-files.htm) complete 2024 annual single file, 3,664,909 rows. Filter by geography, ownership and aggregation level before summing. |
| [employment-v1](employment-v1.json) | Ten 2025 annual QCEW industry extracts including pharmaceuticals, medical equipment, hospitals and logistics. 18,147 rows with disclosure flags. |
| [medical-imports-v1](medical-imports-v1.json) | [UN Comtrade](https://comtradeplus.un.org/) 2024 US imports, 704 partner rows across HS 3002, 3004–06, 9018–19, 9021–22 and 9402, plus 310 partner reference rows. Partner 0 represents world totals. Do not add them to partner amounts. This annual four-digit selection cannot recover monthly ten-digit Census flows. |

## Replay and refresh

Use a published lock for exact replay. Live releases can change, especially the FDA listings, the Global Fund report and revised Medicaid files. A refresh belongs in a separate candidate file. The Comtrade preview can rate-limit requests. A response at its 500-row cap fails the import. AccessGUDID's archived delimited ZIP matches the published MD5. The bounded image sample stores the series UIDs explicitly. For a new PMC selection, use health_pmc.select with the query stored in the selection file and save under a new version. Retain the old pinned article versions for replay.
