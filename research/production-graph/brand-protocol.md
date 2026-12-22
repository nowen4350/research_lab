# Does transaction text find product mentions that a recipient search misses?

## Question and prediction

A [historical audit](procurement.md#what-an-audit-can-establish) independently names two consumer IT brands. Predict that **at least one of Lenovo and Lexmark** will have a qualifying descriptive mention under a different recorded name on at least one award in **each** period below. The brand must be the same across periods. We know some prime names, historical ownership and totals by country of origin from earlier work. This is a new test of the transaction descriptions on familiar archives. It cannot serve as a fresh sample of all procurement.

A hit identifies an award worth reviewing. Direct procurement from the manufacturer requires separate evidence. It does not establish an origin, installed base, reseller agreement, delivery, current dependence or misconduct. This comparison cannot validate private supplier relationships.

## Test population

Use the [August 6, 2026 archives](vintages.py) for Defense-awarded FY2025 and FY2026 actions. Use October through March of each fiscal year so both windows have at least four months before the common extract date. Report positive actions, missing descriptions, distinct award keys, unresolved IDs and overlap between label and description matches separately. Exclude adjustments at or below zero from the search. Treat the two periods as repeated observations. Recurring awards and recipients make an independence assumption inappropriate.

Use only rows whose product or service code begins with 70, 7A to 7E or 59. Keep ordinary PCs and printers separate from semiconductor codes. Use the transaction description only. Ignore the base description because agencies can copy it to subsequent actions. Collapse repeat actions within each award. Require a nonblank award key, the same single recipient UEI on every eligible row in that window and twelve uppercase letters or digits in each UEI. This is a format check only. Report repeated or missing transaction keys as a diagnostic.

## Fixed comparisons

- Normalize case and collapse whitespace before counting characters. Require a standalone brand and a matching product noun within 70 characters in either order. The [rule file](brand_rules.py) fixes spellings and boundaries. Drop ambiguous descriptions about support, spares, accessories, software, compatibility, alternatives or cancellations. Show the broad and narrow counts. Filter whole rows before any award-level grouping.
- Search reported prime recipient and parent labels, including raw versions, across every eligible row of each award. An additional lead requires a recipient name on at least one eligible action of the award and no match to that brand in any of those fields. Report distinct awards and IDs. Count overlap between years. A name can be an alias.
- Use Dell, Canon and Epson as comparison brands. At least one must yield a qualifying lead in each period for the primary check to be interpretable. Invented brand tokens and vague or expressly excluded synthetic cases must give zero qualifying leads. Real comparison brands are positive controls.
- Secondary question. Within codes 5961, 5962 and 5998 only, count award descriptions naming selected chip makers or their marks versus all positive awards with valid recipients. Use the same rows and a separate literal dictionary. These descriptive counts need no product-word filter. Do not turn a company label into a country. Report the number and share of awards without a selected mark, including awards with no description.
- Report aggregates across the entire extract. Keep descriptions, individual IDs and rankings private. Use only the specified searches before scoring. A zero count leaves purchase status unresolved. No estimate of recall on real purchases is possible without independently matched invoices.
