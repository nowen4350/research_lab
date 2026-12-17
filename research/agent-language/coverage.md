# Looking for missing direct citations

This follow-up came **after** the [primary replay](protocol.md) and the wider PubMed check. It has no role in ranking. In 181 of the 352 distinct 2020 pairs, at least one paper that could have cited its partner by year has no reference PMIDs in our extract. Both endpoints have DOIs for 336 pairs. A trial [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) request for the two example pairs returned reference data for all three papers.

## Checks chosen before scoring the full set

1. Query Crossref for the 398 distinct DOIs on the 409 selected papers. Keep only DOI matches between these papers, and whether each record has any DOI references. No title matching. A reference to an earlier or same-year partner counts in either direction. Apply the publication years in the PubMed snapshot throughout.
2. Count distinct selected pairs with such a direct reference. Separate those already known to have an earlier joint citation from those with no such witness. Among the latter, distinguish pairs that do and do not have a later joint citation in the wider scan.
3. For a comparison with links we can already see, measure how many dated, directly linked PubMed paper pairs among the same endpoints with both DOIs also occur in Crossref. Count these links by direction. They are outside the selected pairs.
4. Inspect the first direct match in the original combined rankings in screen order (biliary, breast, gastric) and then rank order. If that yields none, use the earliest match in the other lists.

These are checks on two current indexes with different coverage and potential shared inputs. A DOI reference can itself be wrongly matched. A missing reference is inconclusive. This check cannot say when a particular index first knew of a link. The original comparison stays fixed.
