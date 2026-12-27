# Who currently pays the United States for software?

27 December 2026 UTC. Freeze the accounting comparison before reading the BEA software trade amounts. The data are public. I have read aggregate US service totals, some US software investment and price tables, Chinese industry headlines, and the schema, lines, dates and legend in the Canada file. I used the Canada file to identify columns and did not inspect its amounts. No economic forecast is being made.

## Units and population

Use the [BEA international services release](https://www.bea.gov/data/intl-trade-investment/international-services-expanded), [table 2.3](https://apps.bea.gov/iTable/tb_download.html?pid=144), July 7, 2026 vintage, calendar 2025, current millions of US dollars. One full CSV archive. Verify selected files against the standalone CSVs where available. Use the published `All countries`, `China`, `Japan`, `India`, `Affiliated` and `Unaffiliated` columns or tables. Keep Hong Kong and Taiwan separate. The worldwide series includes US transactions with counterparties elsewhere. Treat affiliate transactions across borders separately from foreign affiliates' local sales.

- S is software. Combine end-user software and customization (line 56) with reproduction or distribution rights (44). For imports add 103 to each line number. Each is its own subcategory. Exclude sales of other rights, other computer services and general IT services.
- C is cloud computing and data storage (57 and 160). This is an imperfect proxy for paid execution. It also includes other uses and leaves out many other ways to run code.
- Net means US receipts less US payments. Positive means the US is the net seller. Exports alone are gross receipts.

Allow half a million on either side of every nonzero integer displayed, exactly zero for a published zero and ±0.5 million for the small-transaction symbol. No truncation at zero. Suppression, unavailable or inapplicable inputs leave that question open. No recovery of suppressed cells. A judgment passes if the full interval satisfies the strict comparison, fails if all of it contradicts it, and otherwise stays open. Denominators must be positive across their intervals. No changes in thresholds, rerouting assumptions or alternative series for these calls.

## Judgments

1. The US is a net seller of S worldwide.
2. It is also a net seller of S to China.
3. Net S with China is below 5% of worldwide net S. A negative Chinese balance counts as below the line.
4. Worldwide net receipts on line 44 exceed those on line 56.
5. More than half of worldwide **gross** US S receipts are affiliated. Compare the affiliated and unaffiliated subtotals.
6. The US is a net seller of C worldwide.
7. Doubling worldwide net C at constant margin would be insufficient in receipts to replace 99.9% of worldwide net S. Require both worldwide balances positive for this comparison.
8. US net S with Japan exceeds US net S with India.

The 5% line is my materiality judgment. The distinction between copying and running motivates the seventh comparison. Prices, scope, quantity, tax residence and response can all change. Even if every sign is correct, this cannot identify rent, welfare, physical productive capital, beneficiaries or the full loss under free creation. No joint significance or calibration claim.

## Exploratory checks

Inspect the time series for 2015–25 where comparable. Report how conclusions move when counting only one of the software categories, when treating cloud separately or when changing quantities. Compare official Chinese and US concepts, and aggregate affiliate shares with country concentration without allocating one from the other. Preserve the distinction between cross-border payments, own-account investment and a year's sector revenue. The [capital question](../../frontier/questions.md#worlds-capital) also needs a physical comparison.
