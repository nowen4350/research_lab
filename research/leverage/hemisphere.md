# What did Washington get in four trade agreements?

**The agreements provide different ways to influence technology purchasing.** In the texts reviewed, Guatemala gives the United States an explicit consultation role in identifying suppliers that cannot meet the security standards. El Salvador specifies bilateral consultation on the standards. Those are different points in a purchasing decision. Neither text proves a US veto or that a vendor was removed.

## A check on the CRS summary

The [May 26, 2026 Congressional Research Service report R48960](https://www.everycrsreport.com/reports/R48960.html) describes competition with China and Russia alongside trade, migration, counternarcotics and political engagement. Its critical infrastructure section, notes 40–41, identifies four agreements with investment security provisions and a subset of three with communications supplier language. We checked those four US Trade Representative texts. This is a targeted review of the report's examples. It does not estimate the fraction of all US agreements with similar provisions.

| Country | Investment provision | What the specific technology provisions add |
|---|---|---|
| [Argentina, p. 6](https://ustr.gov/sites/default/files/files/Press/Releases/2026/US%20Argentina%20ARTI%20English%20Final%20February%202026.pdf#page=6) | Explore an inbound investment review mechanism. | [Annex III, art. 3.2](https://ustr.gov/sites/default/files/files/Press/Releases/2026/US%20Argentina%20ARTI%20English%20Final%20February%202026.pdf#page=35) addresses communications suppliers, screening equipment and technical cooperation at foreign-operated space facilities. |
| [Ecuador, p. 7](https://ustr.gov/sites/default/files/files/Press/Releases/2026/Ecuador%20Agreement.pdf#page=7) | Use existing mechanisms to address investment risk and explore an inbound review mechanism. | No match for the particular cable or port platform language in this screen. Other security commitments remain. |
| [El Salvador, p. 6](https://ustr.gov/sites/default/files/files/Press/Releases/2026/El%20Salvador%20Agreement%201.29%20FINAL.pdf#page=6) | Cooperate on investment security. | [Annex III, art. 3.3](https://ustr.gov/sites/default/files/files/Press/Releases/2026/El%20Salvador%20Agreement%201.29%20FINAL.pdf#page=158) adds consultation on standards and security specifications, equipment suppliers and safeguards for digital logistics at ports. |
| [Guatemala, p. 7](https://ustr.gov/sites/default/files/files/Press/Releases/2026/Guatemala%20ART%201.30%20for%20posting%20CLEAN.pdf#page=7) | Share information about third-country investments. | [Annex III, art. 3.2](https://ustr.gov/sites/default/files/files/Press/Releases/2026/Guatemala%20ART%201.30%20for%20posting%20CLEAN.pdf#page=166) covers digital port logistics and consultation on suppliers that fail the standards. |

The four provisions do not commit all four states to the same investment review system. The relevant telecom language addresses supplier security. Inferring a blanket exclusion of every Chinese vendor from this language alone would overstate it. We did not determine domestic implementation, ratification, entry into force, waivers, prior commitments or completed transactions.

## What to observe

For the [earlier work on implementation](truces.md), the next distinction is between a government shaping eligibility and a buyer changing equipment. A terminal could keep its operator while changing logistics software, data access rights or the vendor of a security scanner. A change in the owner could also leave the technical supplier untouched. In the graph, record the contracting authority, operator, software supplier, data access and ability to switch separately.

**Competing explanations.** Security consultation might narrow the set of eligible suppliers. Alternatively, the texts might codify existing standards or select countries that already procure differently. Both can generate favorable public announcements. Even after a procurement change, a loss of local service capacity could leave the buyer more dependent on a third country.

**Test.** Within each country, date the first operative procurement measure separately from signature. For covered tenders with a prior and successor award, record the published eligibility rule, all disclosed bidders, reason for exclusion, ultimate owner, supplier of record and evidence of installed service. Match comparable uncovered tenders by buyer and year. Missing bids or deployment records stay unknown. A changed eligibility rule with the same incumbent on the ground is evidence about access to future orders. Score physical displacement only after acceptance or decommissioning. Evidence of other simultaneous restrictions would weaken attribution.

## Replay

The [frozen release](../../releases/hemisphere-v1.json) pins the source tree and input hashes. Run `just replay hemisphere-v1 hemisphere` from Git and `just replay hemisphere-v1 hemisphere-data` with the archive.

Run `just verify-hemisphere` for the [saved passages and search log](hemisphere-inputs.json). Use `just verify-hemisphere-data .local` to check five inputs under `.local/hemisphere/v1/`. The [script](hemisphere.py) reads 400 PDF pages including schedules. It normalizes whitespace, case and Unicode and searches within pages. The four phrase checks find three agreements mentioning undersea cables, two mentioning digital logistics platforms, one mentioning consultation on identifying suppliers and one specifying consultation on standards and security specifications. These overlapping counts are retrieval checks. Synonyms, split pages and missing OCR can defeat exact matching. The table rests on reading the clauses.

Four searches in the local PubMed and arXiv snapshots returned no records. We used the supplied report and USTR's four English agreement texts. This exploratory reading is conditional on the archived versions. [Evidence graph](../../frontier/lineage/hemisphere.json).
