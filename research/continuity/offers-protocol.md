# Can a short list of past suppliers predict thin bidding?

**Prediction.** At matched award counts, product codes with at most three prior recipients have a higher later share of awards reporting one offer.

This is a historical test using previously inspected archives. The lab knows individual supplier examples from [the leverage study](../leverage/companies.md) and the fields available. We have not run this comparison or examined its offer statistics. Freeze the prediction, bins and exclusions before computing them. Use both August 6, 2026 [Defense files](../production-graph/vintages.py) once, with no search for parameters that pass. Report aggregates only.

## Population and units

In FY2025 and FY2026 separately, use positive obligated actions from October 1 through March 31 with a four-digit numeric product or service code and a nonempty contract award key. Within a code and year count each award key once. Require the same valid twelve-character recipient UEI on all included actions for that key. Keep award keys in each code they actually occur under. Count distinct recipients before considering offers. A recipient can be a distributor. No rule identifies the factory.

Use Number of Offers Received as observed only if every included action in that code and award has the same positive integer, allowing decimal notation for an integer. An award with value one counts once. Zero, missing, conflicting and invalid entries count as unknown. An action can repeat terms of an older competition. The endpoint concerns the field on awards observed in the later period, not dates of new solicitations.

## Primary test

1. Require at least ten award keys in FY2025, then five observed offer counts in FY2026. Freeze volume bins by FY2025 award count at 10–19, 20–49, 50–99, 100–249, 250–499 and 500 or more.
2. For each eligible code compute the FY2026 fraction of observed awards with one offer. Average codes equally on each side of the three-recipient threshold within each volume bin. Drop a bin if either side is empty.
3. Average the within-bin differences (few minus many) weighted by the number of few-recipient codes in each retained bin. Pass for a strictly positive difference with at least ten retained codes per side across bins. Fail at zero or below. Less support leaves the comparison open.

Publish support, attrition, and extremes that assign all unknown offers in opposite directions on the retained population. Check whether small-business classifications, parent aggregation, reported foreign origin, prior one-offer rates and repeat awards change the interpretation. They do not enter the primary score. A small firm, a small number of firms, one offer and a technically irreplaceable input are four distinct claims. No inference about shortages or military readiness follows from the result.
