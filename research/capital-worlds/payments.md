# What would the United States lose if buyers stopped paying for software?

**The US earned $80.833 billion more than it paid across borders for two kinds of software in 2025.** Direct business with mainland China explains 2.56% of that balance. The larger question is where buyers elsewhere would go if they could make their own tools. The [market test](markets.md) examines that question from the other side.

Suppose a warehouse can commission an excellent controller at zero cost. Three transactions can move separately. The customer may stop paying the old vendor. It may keep paying the same firm for remote operation. Its owners may collect more profit from the warehouse. In [a real equipment fleet](README.md), it may even buy fewer robots. Adding those changes without knowing who paid, what they owned and how many machines they used would double-count some benefits.

## Frozen comparison

[Eight calls](payments-plan.md) and [their digest](payments-lock.json) were committed at `8c7098c` before reading the amounts. I already knew other aggregates and the source layout. This retrospective exercise checks signs under the stated definitions. It cannot validate a behavioral response.

Use [BEA’s annual services release](https://www.bea.gov/data/intl-trade-investment/international-services-expanded) of 7 July 2026. In [table 2.3](https://apps.bea.gov/international/bp_web/tables/CSVNEW/IntlServ-Table2.3-CSV.zip), add line 44, rights to reproduce or distribute software, to line 56, end-user licenses and customization. Subtract the corresponding imports on lines 147 and 159. Count cloud and data storage separately on 57 and 160. [BEA’s definitions](https://bea.gov/sites/default/files/2026-09/BEA-International-Economic-Accounts-Concepts-and-Methods.pdf#page=134) include activities such as hosting. Paid execution can occur in other categories and on customer equipment. Dollars measure payments between residents of different economies. They do not measure software produced, economic profit, hours of work or the location of ultimate users.

| US counterparty or subset | Software receipts | Payments | Balance | Cloud balance |
|---|---:|---:|---:|---:|
| World | 106.859 | 26.026 | 80.833 | 6.855 |
| Affiliated | 57.197 | 18.181 | 39.016 | −2.318 |
| Unaffiliated | 49.662 | 7.845 | 41.817 | 9.173 |
| Mainland China | 2.644 | 0.578 | 2.066 | 0.132 |
| Hong Kong | 3.938 | 0.094 | 3.844 | −0.094 |
| Taiwan | 1.816 | 0.034 | 1.782 | 0.112 |
| Japan | 6.352 | 0.650 | 5.702 | −0.663 |
| India | 4.272 | 3.953 | 0.319 | −0.797 |
| Ireland | 25.636 | 3.155 | 22.481 | 0.988 |

Current US$ billions. Country and affiliation rows overlap. Net receipts with India turn to **−$15.948 billion** if the question changes to all computer services, including work outside the software definition. Distribution rights alone yield $46.499 billion worldwide and the other software category $34.334 billion. Affiliated firms account for 53.53% of gross receipts, 48.27% of the balance and 71.83% of its 2023–25 change. The worldwide software balance was $32.754 billion in 2015 and $51.162 billion in 2023.

All eight signs survive independent half-million rounding of each nonzero cell, including Japan above India and mainland China below 5%. A zero stays zero. A small-amount symbol gets a symmetric half-million range. Suppressed or unavailable cells stay missing. [The scorer](payment_calls.py) leaves a ratio comparison open if its denominator might be nonpositive. The signs share inputs. Eight is a count, with no independence or significance claim.

## Replacing receipts with execution

This is a stress case. Make creation free, then impose a **separate** assumption that fees fall 99.9%, units sold stay constant and the old mix of products survives. The software balance falls $80.752 billion a year. If both cloud flows grow by the same factor, each extra multiple adds $6.855 billion. The break-even factor is **12.780** including the original business. If only gross exports grow and cloud imports stay fixed, each extra multiple adds $17.494 billion. Break-even falls to **5.616**. For affiliated cloud trade, scaling both sides makes the balance worse.

Two counterexamples matter. At a thousandth of the price, a thousand times the old volume leaves receipts unchanged. A seller can also retain a fee on a product whose marginal development cost vanished if buyers pay for some other scarce service. See [the Adobe experiment](../productive-capacity/adobe.md) for a case where sales increase and contribution falls. We need paid usage, delivered output and cost per accepted job under each supplier before turning a trade comparison into a margin claim.

## Follow the owners

[BEA’s affiliation rule](https://bea.gov/sites/default/files/2026-09/BEA-International-Economic-Accounts-Concepts-and-Methods.pdf#page=317) uses a direct-investment relationship with a 10% voting threshold. The accounts also track [reinvested earnings](https://www.bea.gov/help/faq/166) and [direct investment income](https://bea.gov/sites/default/files/2026-09/BEA-International-Economic-Accounts-Concepts-and-Methods.pdf#page=143). An [IMF example](https://www.imf.org/-/media/files/publications/wp/2021/english/wpiea2021041-print-pdf.pdf#page=5) explains how part of a change in the trade balance may reappear in income. None gives the ultimate US share of both sides of every contract.

Take a deliberately narrow group of claimants. They receive every dollar of the US seller's residual and every saving of the US buyer, with no change in payroll, final-customer prices, taxes, volume or operating costs. They own no opposite-side claim on unaffiliated contracts. For affiliated sales let `a` be the fraction of the foreign buyer's savings they recapture. For affiliated purchases let `b` be the fraction of the foreign seller's lost income they also bear. Under cuts `d` on sales and `e` on purchases their loss in $ billions is

```text
[49.662 + (1 − a) × 57.197] d  −  [7.845 + (1 − b) × 18.181] e
```

| Opposite-side claims | Loss if both fees fall 99.9% |
|---|---:|
| None | $80.752bn |
| Only the foreign sellers | $98.915bn |
| Only the foreign buyers | $23.612bn |
| Both in full | $41.775bn |

The interval is sharp with independent fractions in the unit interval. It conditions on the displayed point values. These endpoints deliberately permit different ownership on the two legs. Constrain the shares to be equal and the interval shrinks to $41.775–80.752 billion. Cut import fees alone and the same group *gains* $26.000 billion at zero offset. The actual group could share foreign claims even on unaffiliated trades or hold only part of a US firm. No bound on US national income or welfare follows.

## The Irish connection

Of $24.170 billion received from Ireland for software distribution rights, at least $12.122 billion must be affiliated at displayed precision. All unaffiliated receipts of this kind worldwide sum to just $12.048 billion. Allow independent rounding and at least $12.121 billion remain, still more than half.

A different population in [BEA’s October 2026 release](https://apps.bea.gov/scb/issues/2026/10-october/1026-international-services.htm) gives a second constraint. Use 2024 services supplied by **majority-owned foreign affiliates of US parents**, foreign customers and services across products within each affiliate industry. [Table 4.1](https://apps.bea.gov/international/bp_web/tables/CSVNEW/IntlServ_T4.1.csv), [4.2](https://apps.bea.gov/international/bp_web/tables/CSVNEW/IntlServ_T4.2.csv) and [4.3](https://apps.bea.gov/international/bp_web/tables/CSVNEW/IntlServ_T4.3.csv) have overlapping margins. The [coverage guide](https://www.bea.gov/data/intl-trade-investment/international-services-expanded/coverage-bea-international-services-statistics) distinguishes this channel from cross-border payments. Outside the host here means sales to other foreign countries. The US is excluded.

- Information affiliates in Ireland supply $241.330 billion. All industries together supply $68.526 billion to customers in Ireland. At least $172.804 billion of Irish Information sales therefore leave the host. This exceeds half the **$342.645 billion** sold outside hosts by US-controlled Information affiliates worldwide. The floor drops to $172.803 billion with rounding.
- [Software publishers](https://www.bea.gov/sites/default/files/2022-04/NAICS-Guide-2022.pdf#page=72) are much narrower. Worldwide they supply $158.357 billion, including $59.814 billion outside hosts. Publishers in Ireland supply $38.026 billion. Among the 38 selected margins, **all of the Irish amount abroad and none abroad both fit**. Two [complete allocations](payments.json) use publishers, other Information and all other industries, each split by affiliation, destination and location. The margins are 36 world and Irish comparisons plus two Irish industry totals. They reproduce every selected nonzero figure to strictly less than half a million. Other cross-tabs could rule out a witness.
- For comparison, publishers based in mainland China under US control supply $2.066 billion in 2024. The same digits recur for a different population in the 2025 trade table. [US-based publishers classified by Chinese ultimate owner](https://apps.bea.gov/international/bp_web/tables/CSVNEW/IntlServ_T5.1.csv) supply $62 million in the inward table. Location on the outward side and ultimate ownership on the inward side are different tests. Industry classification also changes in this release. No subtraction across these quantities is justified.

The missing observation is a contract-level join of fee, supplier and buyer ownership, location of use, host revenue and margin. A duplicated license passed through a hub would otherwise count as two independent opportunities to displace a US supplier.

## Checks

Run `just verify-payments` first for the Git calculations, [payment tests](test_payments.py) and [market tests](test_markets.py). For source replay, `just verify-payments-data .local` requires the [36 payment and account inputs](payment-evidence.json) under `.local/software-rents/work/` and the [six trade inputs](market-evidence.json) under `.local/services-markets/work/`. [Extraction](payments_data.py) checks 94 table panels, 18,612 transposed cells, 198 world cells and six standalone tables. [The calculation](payments.py) rebuilds both [the accounts](accounts.md) and the witness tables. The source ledger records local paper searches, missing coverage and passage locators. No live download is needed.

`just verify-proofs` includes the [reader](../../proofs/CheckPayments.lean) for 11 payment rows and five [market rows](markets.json). The [general algebra](../../proofs/ResearchLab/Economics/CrossBorder.lean) links `accounts` to [group receipts](../../proofs/ResearchLab/Economics/Incidence.lean). `bounds`, `corners`, `replace_iff`, `no_expansion` and `nonlocal_floor` give the conditional inequalities. The [application](../../proofs/Studies/Payments.lean) checks `american`, `extremes`, `execution`, `affiliated_execution`, `share`, `rights`, `rights_rounded`, `majority` and `publishers`. The [allocation result](../../proofs/ResearchLab/Economics/Exposure.lean) supplies `interval`. Lean checks amounts supplied by the programs. The observations and the behavioral assumptions have separate failure tests.

[Release software-trade-v1](../../releases/software-trade-v1.json) pins code and inputs for all three notes. From a [restored archive](../../releases/) use `just replay software-trade-v1 payments`, `just replay software-trade-v1 payments-data`, `just replay software-trade-v1 knowledge` and `just replay software-trade-v1 cached-payments proofs/.lake/packages`.
