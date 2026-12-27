# Whose costs fall when office work gets cheap?

**US purchases use more of the payroll of seven office-heavy industries than Chinese purchases do. Most of it sits upstream.** For 2024, their employee compensation accounts for 10.24% of the US final order basket and 5.73% in China. Looking only at the final producers would pick up 2.94% and 1.41%. These are accounting shares under fixed sourcing. They do not measure how much work a model can perform.

The manufacturing comparison can reverse. With the same hypothetical task shock, China appears to gain a little more on its mix of manufactured purchases. Give both countries the same mixture of locally produced manufacturing industries and the US gains more. Even a single industry changes sides when we change which services qualify.

[Calculator](desk_prices.py) · [All three years](desk_prices.json) · [Assumptions and checks](#replay) · [When wages and quantities adjust](../capital-worlds/incidence.md)

## What we counted

Use the [lab’s FIGARO reconstruction](economy.md#what-the-accounts-measure) of [Eurostat’s industry-by-industry table](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/naio_10_fcp_ii4?format=TSV&compressed=true). Compare the share of each basket at its own year's basic prices. The underlying unit is a million current euros. Changing the currency unit cancels within a share. Relative prices, wages, industry mix and outsourcing still matter. No exchange rate conversion produces a physical productivity ranking.

Use employee compensation D1 wherever paid along the production chain. It includes employer contributions. A payroll measure misses self-employed labor in mixed income, software profits and royalties. An industry's code does not identify its workers' tasks. We use three nested definitions.

- **IT** includes computer programming, consulting and information services J62_63. This misses internal programmers outside those industries and parts of software publishing.
- **Four industries** add legal, accounting, head office and management consulting M69_70, architecture, engineering and testing M71, and advertising and market research M73.
- **Seven industries** add financial services, insurance and auxiliaries K64, K65 and K66. Financial intermediation requires particular caution about the valuation and allocation of services.

The **final order basket** combines household, government, nonprofit consumption and gross fixed capital formation in each destination, including imports. It omits inventory change and valuables. The **manufactured basket** keeps only final orders supplied by manufacturing. The **common basket** buys one equal basic-price amount from each of 19 manufacturing industries produced locally in each country. Suppliers further upstream can be foreign. Equal industry weights still leave different goods, production stages and prices within each code.

## Where the bill sits

Each cell gives compensation throughout the supply chain as a percentage of the specified basket in 2024. The last column is an extreme accounting reference that includes physical work.

| Orders in | IT | Four | Seven | All industries |
|---|---:|---:|---:|---:|
| US | 2.20 | 6.49 | 10.24 | 51.82 |
| China | 0.94 | 2.30 | 5.73 | 51.96 |
| US manufactures | 0.73 | 3.87 | 5.24 | 44.62 |
| China manufactures | 0.45 | 1.71 | 4.07 | 50.09 |
| US common manufacturing mix | 0.84 | 4.59 | 5.91 | 48.97 |
| China common manufacturing mix | 0.45 | 1.67 | 4.30 | 52.07 |

In 15 of the 19 domestic manufacturing industries, US output uses more of the seven industries' compensation per unit of value. The four exceptions are pharmaceuticals, computers and electronics, electrical equipment and other transport equipment. For electronics C26, the US and China show **3.77% and 5.01%**. Drop finance and insurance and the comparison becomes **3.33% and 2.37%**. The sign change holds in all three years.

## One shock, three answers

Let A be the fraction of the seven industries' compensation for tasks we can replace and B the equivalent fraction elsewhere. The shock pays 0.1% of the original task bill for every replaced task, including running and review costs. If execution costs more, substitute its actual cost. At unchanged quantities, recipes, other factor prices and absolute nonlabor margins, the cost reduction in percentage points is

    0.999 × [A × seven + B × (all − seven)].

Full pass-through would give an equal saving to buyers. Otherwise owners, workers or counterparties can keep some of the difference. A and B are task shares of payroll. They are neither shares of workers laid off nor measured adoption.

| 2024 comparison | US cost reduction | China cost reduction | B/A giving equal savings |
|---|---:|---:|---:|
| Final orders | 9.27% | 7.48% | 96.88% |
| Manufactured purchases | 6.55% | 6.63% | 17.70% |
| Common manufacturing mix | 7.25% | 6.92% | 34.22% |

The example takes **A = 50% and B = 10%** after inspecting the thresholds. The two definitions of manufacturing straddle the resulting ratio of 20%. The small Chinese lead on manufactured purchases also disappears on the 2022 table, where the crossover was 23.64%. It persists in 2023 at 18.15%. There is no robust country winner on this measure.

For a narrower expansion, keep all other compensation unchanged except within manufacturing itself. On manufactured purchases the break-even manufacturing fraction is now **54.33% of A**, or about 27.2% of manufacturing payroll if A = 50%. On the common basket China never catches up through that channel alone. The US has the higher manufacturing payroll share there as well. There is no measured reason to assume that all office jobs on a factory payroll sum to 27.2%.

## Who loses sales abroad?

A country can save on purchases and lose a wage bill it used to sell abroad. Assign compensation to the place of production. Trace it to final orders in the other 49 areas. Also trace foreign compensation to home orders. Both legs include indirect suppliers and third countries. The net below is the first-round foreign bill avoided minus the domestic labor receipts lost on foreign orders, per 100 units of home final orders, if the whole specified bill disappeared. Domestic payments cancel in this simplified quantity account.

| 2024 scope | US foreign bill | US receipts | US net | China foreign bill | China receipts | China net |
|---|---:|---:|---:|---:|---:|---:|
| IT | 0.254 | 0.192 | +0.062 | 0.166 | 0.086 | +0.081 |
| Four | 0.588 | 0.796 | −0.208 | 0.457 | 0.280 | +0.177 |
| Seven | 0.866 | 1.229 | −0.363 | 0.642 | 0.744 | −0.102 |

All six signs recur in 2022 and 2023. This **is not the software trade balance**. In particular an American platform’s foreign profits, domestic intellectual property and prices of new compute services can dominate these employee compensation flows. Workers may move into producing more goods, firms can create new varieties and the recipients of savings may spend them differently. The [two-country model](../capital-worlds/incidence.md#us-and-china) separates ownership and location. The [entry case](../productive-capacity/queue_entry.md) shows why new projects can also compete for scarce capacity.

## How the calculation works

For each year, take 50 areas times 64 industries. Let Z supply rows to user columns and g be total gross output including inventory changes. Divide each column of Z by the corresponding g to get T. Let b be selected payroll divided by g at each producing position. Set zero-output columns to zero after checking the absence of intermediate use and compensation.

    unit-cost share u = b + Tᵀ u
    required output x = y + T x
    bill attributed to final purchases y = yᵀ u = bᵀ x.

There is no repeated multiplication of total requirements. Both programs represent the same bill. We check that identity across all 50 destinations. For the full primary input vector, including taxes, operating surplus and balancing rows, the solution recovers one at each positive-output position. We use gross output here, unlike the earlier positive-sales allocation model. In 2024 five columns have intermediate costs above gross output by over 0.001 million. The largest column sum of T² is 0.76813, so the series still converges. This is cost accounting with signed primary terms, not a probability chain.

## Replay

Run `just verify-desk-prices` for the compact baskets and [six tests](test_desk_prices.py). Run `just verify-desk-prices-data .local` for the [archived file](files.json) at `.local/trade-stop/v1/io.tsv.gz`. The [reader](figaro.py) checks 11,060,700 keyed observations including primary rows with three annual columns. The rebuild checks 100 two-supplier examples, three systems of 3,200 positions, the 50 destination identities and the rounded public record. [Graph](../../frontier/lineage/desk-prices.json).

Exploratory, 27 December 2026. One reuse of the 25 December archive. The annual tables share methods and may carry estimates forward. Four local searches returned no results in abstract scope, all dates, newest first, limit four, both PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`. Queries were `"input-output" "occupation" automation`, `"input-output" "wage" automation`, `"FIGARO" "automation" labor` and `"Leontief" "artificial intelligence" labor`. The assumptions about task eligibility are ours. The next test would attach occupation-level task costs, qualifying output, supplier quotes and recurring compute bills to the same industries in both countries.

[Release desk-prices-v1](../../releases/desk-prices-v1.json) pins this calculation. Run `just replay desk-prices-v1 desk-prices`, `just replay desk-prices-v1 desk-prices-data` and `just replay desk-prices-v1 knowledge` with the pinned environment and inputs.
