# How far can we trace a software purchase?

**The US recorded custom programming output in 356 industries in 2017.** Only 43.02% of the positive output value fell in the industry called custom computer programming. A customer whose business represented a hypothetical 1% of that same pool could get anywhere from **none to all** of it from that industry. Pooling every industry into a national share is useful for an initial guess. It cannot identify a supplier.

## Which graph answers which question?

- **Company.** The [December 2026 GLEIF collection](../../data/collections/gleif-v1.json) contains 3,535,322 entity records and 495,890 relationship records. See [the reader](../../data/collections/gleif.py). Parent reporting, legal identity and the [contract evidence](procurement.md) answer different questions. They exclude many businesses, internal projects and private transactions.
- **Process.** The [physical inventory and reviewed designs](README.md) include alternative components and unrelated clusters. In the [hidden-input test](inputs.md) the pooled model retrieved 102 of 539 recorded links in five suggestions per product against 101 for industry frequency. Ninety-eight were outside its vocabulary. Keep statistical leads separate from records. A good network-wide fit can coexist with a poor match for one buyer.
- **Industry.** [The new query](inputmap.py) follows purchases to commodities to possible producing industries. The three 402 by 402 tables have 44,274 positive purchases, 5,080 positive supplies and 149,828 positive total requirements. A requirement already includes upstream rounds. Chaining those coefficients recursively would count much of the economy repeatedly.
- **Evidence.** The [research graph](../../frontier/knowledge.md) traces these claims to reports, assumptions, code and proofs. Counting its links as economic transactions would count citations as well.

## Following one purchase

In the US [2017 BEA detailed tables](https://apps.bea.gov/industry/iTables%20Static%20Files/AllTablesSUP.zip), follow the industry column 541511 on the Use sheet to 518200, data processing, hosting and related services. The intersection is **384 million dollars**. Follow commodity 518200 on the Supply sheet to nine columns with positive output, including the hosting industry at 56.89%, management consulting at 22.16% and publishers at 13.29%. These are national output shares. The 384 is one purchase total repeated for reference across alternative paths. No supplier receives an identified amount.

The query returns 101 positive input categories and 1,490 possible producing-industry links for custom programming. For hosting it returns 175 and 2,401. Each has one positive input without a positive producer in these columns. Keep that input unresolved. The graph counts only positive values. It leaves 113,631 blank purchase cells distinct from 3,692 numeric zeros and seven negatives. See the [table definitions](https://bea.gov/resources/guide-interactive-industry-input-output-accounts-tables) for prices and imports. We use only the industry block for domestic supply. Imports, trade margins, own-use output, geographic eligibility and contract dates preclude identifying a buyer's allocation by matching dollar totals across sheets.

## When a prior says little

Imagine sampling one dollar of positive domestic commodity output uniformly from the 2017 Supply industry block. Let p be a source industry's share, b the share in a proposed group and x the overlap. The four cells x, p−x, b−x and 1−p−b+x must be nonnegative and suffice to construct a table. For b positive, the exact interval for the producer share in this group is

    max(0, p + b − 1) / b ≤ x / b ≤ min(p, b) / b.

Independence would set x/b = p. With the custom programming commodity, p = 116107/269868. At b = 1% every fraction is feasible. The group is an accounting slice. We have no evidence that any named customer accounts for 1%, or that all this output is for sale. At b = 100% the interval collapses to p. The same exercise applies to quantities only after the two margins refer to the same good, unit, period and population. A national share of tonnes and a customer's share of revenue do not qualify.

[InputShift.feasible_iff and any_share](../../proofs/ResearchLab/Economics/InputShift.lean) prove these statements. [SoftwareInputs.programming](../../proofs/Studies/SoftwareInputs.lean) checks the 1% example. The proof does not infer a probability distribution over feasible assignments. To shrink the interval, collect a dated transaction in common units, an exclusion or a capacity limit. Recompute before training a model.

## Replacing some programming with hosting

This is a deliberately separate **constant-price accounting experiment**. Suppose the same accepted work can be purchased with half the original custom programming demand and an added one eighth as much hosting demand, both in the original unit of final demand. The new total is 0.625. Keep the BEA 2017 production structure fixed. The quantities of these two bundles are choices. The experiment uses neither current cloud prices nor an estimate of which programmers AI replaces. It leaves operation of the shipped application unchanged.

Let P and H denote one input industry's [total requirements](https://www.bea.gov/help/glossary/total-requirements-table) per dollar of final demand for programming and hosting, respectively. For a reduction d in programming and an addition a in hosting, the change is aH − dP. The sign switches at a/d = P/H when d and H are positive. The existing hosting inside remaining programming is already counted. [InputShift.increase_iff](../../proofs/ResearchLab/Economics/InputShift.lean) proves the comparison and [SoftwareInputs.power](../../proofs/Studies/SoftwareInputs.lean) checks the first row.

| Input industry | P | H | Equalizing a/d | Change at d = 0.5 and a = 0.125 |
|---|---:|---:|---:|---:|
| Electric power, 221100 | 0.0025855 | 0.0130739 | 0.19776 | +13.21% |
| Grain farming, 1111B0 | 0.0000851 | 0.0002708 | 0.31425 | −10.22% |
| Semiconductors and related devices, 334413 | 0.0017781 | 0.0017049 | 1.04294 | −38.01% |

At the chosen ratio of 0.25, the electricity sector's gross output requirement rises while the other two fall. If accepted volume also rises by more than 851/764 − 1, about 11.39%, the grain result changes sign. This is a small **business supply-chain** entry. It tells us nothing about an engineer eating less. [Household spending](https://apps.bea.gov/regional/rims/rimsii/faq.aspx) needs its own income and spending rule. The earlier [cost study](../productive-capacity/scarce180.md) held the bundle fixed and changed one element of its cost.

These amounts describe industry output at benchmark prices. They cannot establish changes in kWh, chips or grain tonnage. In particular the host's investment in new servers is a separate capital purchase. A data center in 2026 could run a very different mix of equipment. A price cut alone need not remove any physical work. Do not add these coefficients to a direct machine measurement.

## Replay

Run `just verify-inputmap` with [saved aggregates](inputmap.json), [five tests](test_inputmap.py) and no private data. Run `just verify-inputmap-data .local` to reproduce the aggregates from the two [production-v1 archives](../../data/collections/production-v1.json) in `.local/collections/`. The [reader](../../data/collections/inputs.py) selects the 2017 sheets of Use_SUT_Framework_2017_DET, Supply_2017_DET and IxI_TR_2017_PRO_DET. [Lean checks](../../proofs/CheckSoftwareInputs.lean) and [dependencies](../../frontier/lineage/inputmap.json).

```sh
PYTHONPATH=. uv run --locked --offline python research/production-graph/inputmap.py --root .local --industry 541511 --commodity 518200
PYTHONPATH=. uv run --locked --offline python research/production-graph/inputmap.py --root .local --commodity 541511 --group 1/100 --limit 5
```

On 27 December 2026 the local PubMed full-pubmed26n1767-e21942ab6af869c6 and arXiv reading-04566c8439fd6f69 indexes had no title or abstract match for the exact conjunction of “input-output”, “software” and “household”. The broader abstract pair “production networks” and “reconstruction” returned five, including [cross-country transfer](https://arxiv.org/abs/2612.01820). “Rebound”, “artificial intelligence” and “electricity” gave two including [a sector-level scenario study](https://arxiv.org/abs/2607.04016). These are research leads. Neither supplies our coefficients, paired hours and energy for an accepted change, or a validation set for the nine candidate industries.

[Release inputmap-v1](../../releases/inputmap-v1.json) pins this calculation. Run `just replay inputmap-v1 inputmap`, `just replay inputmap-v1 inputmap-data`, `just replay inputmap-v1 cached-inputmap proofs/.lake/packages` and `just replay inputmap-v1 knowledge` with the pinned environment and inputs.
