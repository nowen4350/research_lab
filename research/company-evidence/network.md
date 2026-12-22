# What disappears when a reported supplier leaves?

The FY2025 Defense export records 146,094 subaward reports, 1,494 prime UEIs, 20,330 subrecipient UEIs and 41,954 distinct directed pairs. Six reports list CN or CHN as the subrecipient country. Removing those five UEIs in either role leaves 41,949 pairs. Two primes lose a link and both retain other reported subrecipients. Requiring every country observation on that UEI as a subrecipient to agree gives the same result. Missing countries count against unanimity. Hong Kong and Macao remain separate.

The test measures loss of recorded relationships. A UEI identifies a registered entity or location. The country describes the reported recipient. It cannot establish ownership, origin of parts, commercial dependence or substitute capacity. The export covers a reporting window and misses unreported or deeper tiers. The low count cannot establish low exposure.

## One removal at a time

Across all countries, **323 primes had exactly one external subrecipient**. Just 313 distinct subrecipient IDs account for those links. Removing any one of those 313 in isolation leaves at least one other prime without a recorded external link. This follows directly from counting distinct outgoing neighbors. Seven self-pairs from 34 reports stay in the reconciled totals but cannot provide an external alternative. A removed prime never counts as isolated.

Use the [SQL](network.sql) table macro `impact([...])` with a list of uppercase UEIs inside a private session after calling [build](network.py). It removes incident subaward pairs once even if both endpoints disappear. The in-memory tables remain unchanged. The `edges` view also exposes separate prime and subrecipient parent claims, CAGE associations, SEC declarations and active published GLEIF consolidation links. Prefixes keep identifier systems separate. Consolidation does not imply purchases. None of those other relationships propagates a removal.

## Can we join the registries by name?

In an exploratory comparison, 768 SEC filer IDs had a syntactically usable 20-character LEI. Match by legal name alone against all GLEIF entities, then compare with the declared ID. The reference can be stale or absent from GLEIF. We deliberately keep those hard cases. All 768 had a single declared ID.

| Rule | No match | Multiple | Unique | Agrees | Differs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Trim and uppercase | 269 | 11 | 488 | 472 | 16 |
| Also normalize punctuation and spacing | 233 | 11 | 524 | 507 | 17 |

The second rule applies Unicode NFC, turns runs of nonletters and nondigits into one space and keeps legal suffixes. Both require six characters. Agreement among unique matches was 96.8% after normalization. This selected population cannot calibrate the 59,731 procurement UEIs. Across those UEIs the same change raises unique candidates from 3,815 to 5,352 and ambiguous matches from 84 to 141. Among 56,995 normalized procurement names, 1,518 mapped to multiple UEIs, with as many as 71 on one name.

Only the 749 distinct reported CIK–LEI pairs with a registry match enter the graph. The `candidates` table remains separate. No procurement UEI is merged with a registry entity by name. A false merge could silently spread an unrelated parent's geography across a network. The next test needs independent, dated cross-identifiers and should oversample collisions, missing matches and non-US registrations. Score precision and abstention before letting a candidate affect a removal.

## Replay

Run `just verify-company-network` on the PN51 to compare every [aggregate](network.json). The [synthetic tests](test_network.py) run with `uv run --locked python -m pytest -q research/company-evidence/test_network.py`. They cover ambiguous names, invalid keys, duplicate reports, a mixed-country record with a missing value, self-links and overlapping removals.

Use [contracts](../../data/collections/contracts-v1.json), [SEC filers](../../data/collections/filers-v1.json) and [GLEIF](../../data/collections/gleif-v1.json) read-only, plus the verified [subaward ZIP](../../data/collections/subawards-v1.json). The compact projection omits country. The runner expands one CSV temporarily in Linux shared memory and keeps the graph in memory with disk spill disabled. Later registry snapshots cannot establish FY2025 ownership. No live downloads or named company outputs.

## Does an address improve matching?

An exploratory [cross-role comparison](address.sql) uses the US-coded prime and subrecipient profiles in the same export. A profile is a distinct UEI, normalized name, normalized first street line and five-digit ZIP. Preserve suites on that line and leading zeroes. No separate suite field is available here. Require identical normalized names of six or more characters. Rank each prime UEI by its best address evidence, ignoring the query UEI until scoring. Award three points for matching street and ZIP unique to one prime UEI, one for ZIP alone or shared premises, otherwise zero. Abstain on ties.

| Rule | Correct UEI | Wrong UEI | Abstentions |
| --- | ---: | ---: | ---: |
| Unique name only | 532 | 163 | 19,586 |
| Break name ties by score | 744 | 195 | 19,342 |
| Require at least one point | 703 | 56 | 19,522 |
| Require three points | 532 | 25 | 19,724 |

The strict comparison was added after seeing the first three. None of these rankings adds edges. Of 20,281 query profiles, **19,448 had no corresponding prime UEI**. That group accounted for 52 of the 56 errors when requiring one point. False matches remain possible even with unique premises because uniqueness only holds inside the directory. UEI discrepancies do not prove that firms are unrelated.

Of the remaining 833, 656 had the same normalized street and ZIP somewhere under the true ID. Those fields may have been copied between reports. On those profiles requiring one point improved correct matches from 405 to 598. On the 177 with different or missing addresses, it reduced them from 127 to 105 and increased errors from two to four. The latter group has weak evidence for transfer. These are correlated profiles, with no independent holdout. Test a separate registry with dated identifiers and shared-parent controls before using this for patents or ownership.
