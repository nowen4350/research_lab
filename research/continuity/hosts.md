# Two products can share a host in different ways

**A host link is a question about process yield.** Copper refining can produce a second valuable output. A processor can also divide a fixed feedstock between competing products. A graph with one input and two outputs fits both descriptions. The [Lean example](../../proofs/Studies/Hosts.lean) gives a factor of two difference in feasible output on that same graph.

## A small graph of possible sources

The [Federal Register table, pp. 50496–97](https://www.govinfo.gov/content/pkg/FR-2025-11-07/pdf/2025-19813.pdf#page=3) names host commodities for byproducts and co-products. The [reader](hosts.py) checks all 60 rows in order. The table treats synthetic and natural graphite differently, so the [derived graph](hosts.json) has 61 product rows. The 35 positive rows have **97 connections to 24 distinct labels**. An empty list means no such link in that table. It does not exclude other production pathways.

For example, zinc is named for arsenic, bismuth, gallium, germanium, indium, silver and tellurium. Nickel appears with seven products as well. Only three rows have a single listed label, hafnium with zirconium, indium with zinc, and synthetic graphite with needle coke. A single host label is compatible with many producers and extraction methods. These are possible routes around the world. They provide no firm, location, specification, qualification, utilization or share.

Of 162 distinct pairs with a common label, 105 are all the pairs among 15 entries with identical rare-earth wording. We keep “other rare earths” as one unresolved category and treat sands bearing titanium and zirconium as a single geological description. Removing those 15 rows leaves 57 pairs. Excluding them tests sensitivity to broad wording. It does not show that the other relationships are equally important or independent.

## A US example where two plants still need another stage

The [2025 tellurium record](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026.pdf#page=192) identifies two primary electrolytic copper refineries in the US that both recovered an intermediate. Both sent it abroad for further processing. The domestic downstream industry used imported tellurium. The chapter shows 14 tonnes of imports and 3 tonnes of exports on its named series, with domestic production, stocks and apparent consumption withheld. The intermediate, the finished feed, metal embedded in modules and material recovered from old modules are different streams. A net reliance line of `>25%` cannot quantify the fraction of final refining done in the US.

Testing this as a backup requires common-unit assay, recovery and rejection data across a complete batch, title to the intermediate and a qualified second route to the required grade. Increased extraction of host rock alone need not eliminate the processing dependency. The same reasoning applies when [two vendors buy a common intermediate](antimony.md).

## Certificate for joint production

In [JointOutput](../../proofs/ResearchLab/Economics/JointOutput.lean) choose finitely many batch recipes. Each run consumes an integer vector of inputs and supplies a vector of accepted outputs. Unused capacity and surplus product are permitted. Input constraints can include host mass, test hours or a slot at a shared processor. No dollar valuation, smooth production function or assumption of price-taking enters.

Give each input and output an arbitrary nonnegative integer weight. Check **each recipe**. If its weighted outputs do not exceed the weighted inputs, the same inequality holds for any plan, because multiplying by nonnegative batch counts and adding preserves the inequalities (`reorder`, `bound`, `certificate`). If weighted demand exceeds weighted stock, no plan works (`reject`). A feasible plan hitting this upper bound for a positive-weight bundle is optimal (`optimum`). Relaxing capacity or lowering targets preserves feasibility (`improve`).

In [Hosts.same, joint and separate](../../proofs/Studies/Hosts.lean) a bundle consists of one unit each of products A and B. A run consumes one lot. Ten lots produce exactly ten complete bundles if one run yields both, versus a maximum of five if each run makes one or the other. Weights of one for each product and either two or one for a lot certify the two maxima. These are hypothetical units.

The converse fails. If a single lot can produce two A **or** two B, every such weight test admits the target of one pair. Adding the two individual inequalities proves this. No integer plan can actually deliver the pair (`indivisible`). We need batch records, an explicit feasible plan or a discrete optimization check even when the continuous bound looks favorable. For assets or staff that appear in several branches of a [production tree](backups.md), put them once in the common input budget.
