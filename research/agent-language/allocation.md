# Which reference lists should we check first?

This check grew out of the [2020 audit](coverage.md). All 15 extra direct matches in that audit came from citing papers whose records lacked reference PMIDs. A cheap policy might spend its first checks on those gaps. It could miss links when a nonempty list is incomplete.

The following comparison was written before querying the additional Crossref records. The 2015 search and its later joint citations have already been examined. The held-out outcomes here are **direct DOI references** in different papers. This is a retrospective test on related topics.

- Start with the union of the 2015 selections across methods, topics and reuse rules. Remove pairs touching any paper in the 2020 selection. Require two distinct DOIs. Verify that neither DOI appeared in the 2020 audit. Keep the original PubMed dates. An article may cite earlier or same-year articles.
- One check buys the Crossref metadata for one possible citing paper, including references to all its possible partners. Charge even for missing records. Count the cost in requested DOI records, independently of HTTP batching. Count distinct directed matches to the designated partners. Missing records remain unresolved.
- **Primary comparison** at 50 checks. Order empty PubMed reference lists first, then by decreasing number of possible targets. Compare with decreasing number of targets alone and the exact expectation under uniform sampling of source DOIs. Resolve ties with ascending SHA-256 of the lowercase source DOI. Also show 20 checks, 100 checks and the full pool.
- There are 347 distinct 2015 pairs before filtering. Removing shared papers leaves 230 pairs, 210 of which have both DOIs. The 239 possible directions involve 181 distinct source papers, 114 with empty reference lists. These denominators were inspected before querying.
- Query all 181 for evaluation. Only the offline replay restricts how many answers each policy sees. An additional match changes whether a pair is worth inspecting as a possible unlinked pair. Its scientific usefulness and any savings in human reading time remain unmeasured.
