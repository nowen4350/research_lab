# Which company addresses locate work?

**Keep the role on the edge.** In FY2025 Defense procurement the Boeing pilot covers 12,604 actions and 29 CAGE codes. Recipient cities overlap with 19 of the 81 reported US performance cities. Neither field identifies a manufacturing process.

| Reported role | Records | Usable US city and region | Distinct city–region keys |
| --- | ---: | ---: | ---: |
| Prime recipient | 12,604 | 12,604 | 21 |
| Primary place of performance | 12,604 | 12,124 | 81 |
| Trademark owner | 1,353 | 1,340 | 9 |
| GLEIF legal address | 1 | 1 | 1 |
| GLEIF headquarters | 1 | 1 | 1 |

The two GLEIF roles resolve to the same city here. It does not overlap the other three sets. One owner city matches a recipient city, two match performance cities. A trademark address may reflect past records. No inference of headquarters from an owner filing. GLEIF's [entity fields](https://www.gleif.org/content/4_lei-data/1_access-and-use-lei-data/level-1-data-lei-cdf-3-1-format/lei-cdf_version_3.1-documentation.html) offer legal and headquarters roles. Subsidiaries require separate entity resolution.

## CAGE stability

[DLA's address guidance](https://www.dla.mil/Portals/104/Documents/InformationOperations/EBS%20Supplier%20Information/TheLink_Issue28_April.pdf#page=4) associates a CAGE code with an entity at a physical address. Across 4,490,292 actions we find 47,422 five-character codes. Of these, 36,283 map to one observed complete US address key, 7,550 to several, and 3,589 to none. Across codes, 2,449 have multiple city keys and 75 multiple reported UEIs. These counts can overlap.

The pilot has 16 codes with a single complete address key and 13 with several. Four span multiple city keys. Retain multiple observations. A change of suite, abbreviation, move, reporting discrepancy or alias can change a key. Do not merge sites or infer concurrent locations from those counts. The source is an annual transaction archive, not a dated CAGE master.

Among actions with two usable city keys, 9,948 of 12,124 pilot actions agree (82.1%). Across all recipients, 3,359,517 of 4,276,305 agree (78.6%). Repeated actions count repeatedly. A place of performance may be a customer location or a default address. Agreement cannot establish independent corroboration.

## Compare with disclosed operations

The three [city examples](city-claims.json) were selected from company descriptions. Only Renton matched these exact city and state keys in any role, on four performance records. None matched the recipient field. The [North Charleston 787 description](https://jobs.boeing.com/en/manufacturing-jobs-north-charleston) and [Renton to Everett wing transport plan](https://www.boeing.com/features/2026/07/new-737-north-line-opens-showing-boeings-1-billion-investment) show why procurement alone misses civilian activities. The latter was announced in July 2026, after the procurement year. Neither a match nor a miss tests whether wings shipped. No postal aliases or neighboring municipalities were added.

## Replay

Run `PYTHONPATH=. python research/company-evidence/places.py .local/source-cache --check` on the PN51 or `just verify-footprint` for the combined [patent history](../material-paths/history.md) and address checks. The [loader](places.py) verifies the original compressed [contracts](../../data/collections/contracts-v1.json), [trademark owner](../../data/collections/trademarks-v1.json) and [GLEIF entity](../../data/collections/gleif-v1.json) archives, unpacking one member at a time in shared memory. Allow more than 5.2 GB in /dev/shm. The database is in memory. Only [aggregates](places.json) leave the session.

Match THE BOEING COMPANY or BOEING COMPANY THE after uppercasing and replacing punctuation with spaces. This excludes joint ventures, separately named subsidiaries and spelling variants. Preserve US ZIP5 including leading zeros, normalize both address lines separately, and pair US city with two-letter region. Distinct address keys require city, region, ZIP and first street line. String matching permits both false merges and missed aliases. Legal and trademark snapshots are later than the contract year.

Next, compare dated CAGE records at the same reporting date with a separate register of civilian plants. Retain office and service locations as controls.
