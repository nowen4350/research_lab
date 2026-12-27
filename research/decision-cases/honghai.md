# Who supplies Midea in Thailand?

**Wuhan Honghai Technology reports selling air conditioner components through its Thai subsidiary.** The strongest match to the [Frigidaire shipping lead](suppliers.md#the-current-lead) is the legal customer name in the AC connecting pipe disclosure. The disclosures establish a supplier relationship. They leave open which factory built the US machines, whose compressors went inside and whether the pipes fit that particular design.

## What the Chinese filings establish

| Connection | Evidence and scope |
|---|---|
| Wuhan Honghai Technology → HongHai Technology (Thailand) | The [2025 annual report, p. 159](https://pdf.dfcfw.com/pdf/H2_AN202604241821571179_1.pdf#page=159) and [2026 interim report, pp. 148–149](https://pdf.dfcfw.com/pdf/H2_AN202608261828496496_1.pdf#page=148) give 99% direct ownership and 1% indirect. The interim report also describes a second phase under construction on p. 11. |
| Thai Honghai → Midea in Thailand | [Honghai’s exchange response, p. 34](https://www.bse.cn/disclosure/2026/2026-06-23/61ca1d77dba94e779964505516701ccf.pdf#page=34) says the Thai plant entered full production during 2025 and supplied AC structural components, heat exchangers and plastic parts. That statement covers the Thai customer business broadly. |
| Honghai → Midea Refrigeration Equipment (Thailand) Co., Ltd. | [Pages 16 and 19](https://www.bse.cn/disclosure/2026/2026-06-23/61ca1d77dba94e779964505516701ccf.pdf#page=19) identify AC connecting pipe sales and name this legal customer. Page 14 also groups three distinct Midea companies for molded parts. We cannot assign the group total to this one customer. |
| Equipment suppliers → Thai Honghai | [Page 93](https://www.bse.cn/disclosure/2026/2026-06-23/61ca1d77dba94e779964505516701ccf.pdf#page=93) lists January 2026 deliveries from Haitian Huayuan (Singapore) for injection molding equipment, Wuhan Weisu Automation for manipulators and Hubei Daliang Century for controls and color dosing. An AAB Engineering entry covers a February retrofit. This is a table of large prepayments. It cannot establish exclusive suppliers, manufacturing origin or current service needs. |

**Why the distinction matters for a trade stop.** A machine installed before a cutoff can keep working. Its next repair could require an imported control unit, an interchangeable locally held spare or only local labor. A Chinese parent does not tell us which applies. Likewise, a customer that buys AC connecting pipes could be using them for an entirely different design. Keep this supplier on the list for verification and leave its assigned number of US window units unknown.

## The denominator trap

The [June 23 reply, pp. 66–67](https://www.bse.cn/disclosure/2026/2026-06-23/61ca1d77dba94e779964505516701ccf.pdf#page=66) gives a rare view of raw materials reserved for new orders at the Thai subsidiary. Summing fourteen entries gives the following accounting amounts.

| Order category | CNY millions |
|---|---:|
| Midea Group sheet metal | 4.0362 |
| Midea Group heat exchangers | 5.2011 |
| Midea Group molded plastic | 9.0792 |
| Midea Group subtotal | 18.3165 |
| All listed customers | 21.6411 |

Midea Group represents **84.64% of this reserve by value**. That measures the supplier’s exposure to a customer. Estimating Midea’s exposure to this supplier would require Midea’s total qualified purchases of each part. The quantity heading mixes pieces and kilograms. There is no common unit or consumption rate for calculating days of cover. [Page 35](https://www.bse.cn/disclosure/2026/2026-06-23/61ca1d77dba94e779964505516701ccf.pdf#page=35) also describes different accounting for domestic and overseas processing. A comparison of gross sales can misstate the movement in physical output.

The [accountant’s response, pp. 16, 22, 44 and 62](https://pdf.dfcfw.com/pdf/H2_AN202606231823773555_1.pdf#page=44) repeats the customer and equipment links and the fourteen amounts. Both filings draw on the same business records. The second copy checks transcription. It adds no independent count of machines.

## What would change the decision

Ask for the approved part list by model revision and factory, then match dated purchase orders and material receipts. If the part is present, check stock in physical units and the time to qualify a replacement. A second approved supplier with the same upstream source might fail at the same time. For the equipment link, the discriminating record is the service and spares log. A supplier with an incentive to retain the contract may report only qualified alternatives. Independently check recent successful deliveries and rejected lots.

The [nine links](honghai.json) are reviewed translations from Chinese documents. No company is assigned any share of the [March delivery threshold](suppliers.md#what-timing-costs).

## Checks

Run `just verify-honghai` to check the public arithmetic and evidence locations. Run `just verify-honghai-data .local` with the four PDFs in `.local/window-trace/company/` for 44 text checks and 28 amount matches across the two copies. The [reader](honghai.py) uses integer hundreds of yuan. The [source ledger](honghai.json) records the literature search, hashes, translations and page numbers. The [dependency graph](../../frontier/lineage/honghai.json) separates ownership, equipment, customer and inventory claims.

[Release honghai-v1](../../releases/honghai-v1.json) preserves the reviewed files and their hashes. Run `just replay honghai-v1 honghai`, `just replay honghai-v1 honghai-data` and `just replay honghai-v1 knowledge` with the archive and locked tools.
