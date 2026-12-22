# How much does a shared address tell us?

The [2023 imaging mark](https://tsdr.uspto.gov/#caseNumber=98183607&caseSearchType=US_APPLICATION&caseType=DEFAULT&searchType=statusSearch) shares a correspondence key with filings spanning **1,803 distinct applicant names**. The key ranks 33rd by distinct names (ties share a rank) with 3,612 filings including 174 with chip terms. An address this common gives little reason to infer affiliation. A mail service or a shared representative could explain the overlap.

## Exploratory screen

[Mark lookup](mark.sql) separates serial 98183607 from the 1988 homonym 73734059. Keep the original applicant separate from subsequent roles. The imaging applicant has entity code 99 and drops out of the earlier strict screen.

[SQL](correspondence.sql) uses the [trademark snapshot](../../data/collections/trademarks-v1.json), original applicant role 10, both address and reported nationality CN, nonblank name, and 2020–25 filing dates inclusive. The strict codes are 03, 09, 10, 11 and 16. Broad adds 99 (other), which does not establish incorporation. Name counts trim whitespace and uppercase only. Each filing counts once per eligible screen.

| Screen | Filings | Attorney named | Located | Street and ZIP keys | Keys with ≥10 names | Filings on those keys |
|---|---:|---:|---:|---:|---:|---:|
| Broad | 506,125 | 404,120 | 301,234 | 2,835 | 738 | 294,978 |
| Strict | 74,267 | 57,460 | 41,121 | 1,650 | 341 | 37,334 |

Located requires a named attorney and one qualifying US correspondence row. We collapse spaces and case in numeric street line two and extract ZIP5 from line three. Other layouts and ambiguous matches drop out. Suites and punctuation can split offices. The attorney's actual workplace is unknown. There is no non-CN control yet, so we cannot infer specialization.

Goods and services mentioning integrated circuits, semiconductors, microcontrollers or microprocessors (singular or plural) appear in 5,393 broad filings. Of these 3,319 locate and 3,098 share a key at the cutoff. These terms can include resellers. The 174 filings at the lead address say nothing about which chips the imaging product contains.

## Independent evidence

[Atlas HS92 heading 8542](chips.sql) records $2,060,200,024 of $32,342,328,286 in US imports with mainland China as partner in 2024 (6.370%). Hong Kong is separate. Partner totals agree with the national series to the dollar in all five years from 2020 through 2024. This establishes aggregate trade exposure. It identifies neither a fabrication site nor a particular buyer, owner or defense contract.

A separate civilian example has a stronger identifier. A [US distributor](https://www.adafruit.com/about/) announced the [DevKitC-02 board in December 2021](https://blog.adafruit.com/?p=502170). Its ESP32-C3-WROOM-02 module matches the exact model on a [certificate naming a Shanghai company](https://www.espressif.com/sites/default/files/ESP32-C3-WROOM-02%20CE%20Certification.pdf). The [catalog entry](https://www.adafruit.com/product/5337) now describes a different revision. Record the historical US offering, not a completed sale, manufacturing location, direct purchase or military use. This example was found manually and is independent of the trademark sample.

The [product page](https://thermalmaster.com/products/thermal-master-p2) and [shipping terms](https://thermalmaster.com/policies/shipping-policy) describe retail availability. A [Russian marketplace listing](https://www.ozon.ru/product/thermal-master-teplovizor-dlya-smartfona-p2-ik-kamera-512x384-x-tochnost-1-5c-tolko-dlya-android-6149741522/) is a lead only. Direct sales to Russia remain unverified. Require a dated transaction, seller identifier and destination, and distinguish resellers. These mutable web leads are outside the offline replay.

## Replay

From the repository root with the environment active, use the trademark cache and its two ZIPs for the first two commands. The screen checks shard hashes and uses RAM-backed /dev/shm on Linux. Keep lookup results private. The last command needs both Atlas collections.

```sh
python research/company-evidence/correspondence.py .local/collections | diff - research/company-evidence/correspondence.json
just collections sql --collection trademarks-v1 < research/company-evidence/mark.sql
just collections sql --collection atlas-bilateral-v1 --attach core=atlas-v1 < research/company-evidence/chips.sql
```

Only [aggregates](correspondence.json) belong in Git. For local review redirect the first script with `--private-addresses` into a private file under .local with umask 077. Rows give street, ZIP5, name count, filing count, chip filing count and lead flag.
