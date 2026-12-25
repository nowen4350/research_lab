# Cross-check other published import weights against exporters

**Prediction.** A strict majority of the other evaluable leading partner flows agree within 10% by net kg.

We have already seen the [Belgian antimony discrepancy](mirror-protocol.md), the monthly series for that direction, and US imports and rankings for the 26 HS6 forms. The 2025 annual exporter requests here have not been run. We could know related flows from earlier studies or news. The comparison is selected on the US side, which could favor a high observation on that side. It does not estimate an error rate for any country.

## Locked check

For each code in [the US results](imports.json) whose 2025 primary net-weight screen passed, except 282580, take the nonworld partner with the most net kg (include ties). There are 22 other codes. Use one annual 2025 all-partners export preview per code and leading partner, matching on [UN Comtrade reporter number](https://comtradeplus.un.org/en/reference-tables?table=reporter), with the US as partner of interest. Use the same scope and validation as the [mirror check](mirror-protocol.md), allowing an empty export response to count as unavailable. Require a positive, unestimated net weight on each direction and both world totals. A missing partner is unknown. No substitution of a different field or runner-up.

Count agreement if ten times the absolute kg gap is no greater than US imports. Leave open if fewer than ten flows can be scored, else pass if more than half agree, fail otherwise. Report both raw directions, coverage, gaps and count of leading shares above one half with weight agreement. Examine flags for aggregated records. A customs mirror can corroborate a shipment magnitude. It cannot confirm origin of upstream inputs, contractual dependence or common ownership.

Separately test every other US antimony oxide partner above one million imported kg. Compare any available FOB values only as a mismatch diagnostic. Exclude these eight supplemental checks from the score. Apply no retrospective corrections to the US weights.
