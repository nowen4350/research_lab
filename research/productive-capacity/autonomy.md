# What can the next machine make?

**Give everyone the ability to describe an outcome and have the software, integration and maintenance happen instantly, for free.** The buyer can still pay for operation. Let the AI run a warehouse, teach its robots, repair them and build a better line. The first question is whether the line can also supply what its next copy needs.

| Grant the machine this ability | Which observation becomes valuable? |
|---|---|
| Create any application and deliver acceptable creative work | [How much the supplier keeps from actual use](adobe.md). In an example it wins every job, volume rises 60% and contribution falls. |
| Create training environments and policies | [Which winner succeeds on hardware](sim-choice.md). On one robot the benefit of specializing switches sign with the scoring method. |
| Diagnose and fix errors autonomously | [Minutes recovered per scheduled line hour](robotics.md). Fixing a second kind of fault can reverse the best choice again. |
| Run fast physical simulations | [What the simulator is entitled to predict](simulation.md). Saving work, moving a launch date and improving health are different outcomes. |
| Reproduce productive equipment | How fast the *whole set* of needed inputs can grow. Even identical early growth can support opposite investment decisions. |

## A factory that can copy itself

Start with one self-maintaining productive unit. In one round each unit can build at most one more. Every addition needs one complete kit. Full orders attempt to double at every date. No maintenance loss, financing limit, integration work, or competing consumption. The three alternatives differ only in kit supply.

| Supply available before each build | Start | Round 1 | 2 | 3 | 4 | 10 |
|---|---:|---:|---:|---:|---:|---:|
| Seven kits in stock, no replacement | 1 | 2 | 4 | 8 | 8 | 8 |
| Four each round, unused kits expire | 1 | 2 | 4 | 8 | 12 | 36 |
| One kit per active unit each round | 1 | 2 | 4 | 8 | 16 | 1,024 |

**No experiment that varies only orders for the first three rounds can tell these worlds apart from deliveries.** Even the largest possible starting count in round three is four. Every supplier can still support that many additions. Adaptive orders based only on identical histories face the same problem.

An estimate based on this information has to be the same across the three worlds. After full orders its worst absolute error at round ten is at least **508 units**. Forecasting 516 attains that bound. The early evidence admits a 128-fold range. No probabilities have been assigned. Observing remaining kits, utilization or upstream commitments could separate them immediately.

If orders are our only instrument, buy 1, 2 and 4 additions first. Then order **five** more. Ending capacities of 8, 12 and 13 distinguish the three. A fourth order of four still confounds the flow and scalable cases. A supplier that anticipates this test could borrow just one kit, so verify conservation across sites and repeat beyond a replenishment cycle.

The model counts productive capital. Spending every available input building factories need not provide any consumption this round. Shortening the round, reducing material per unit or making new kits changes the model itself. Nothing here maps ten rounds to ten years. A ten-year forecast needs a calendar, demand, ownership, distribution and a way to measure improvements in the technology.

## What could be reproduced?

The [RepRap study, pp. 12–13](https://adrianbowyer.com/Publications/robotica-reprap-paper.pdf#page=12) describes a parent printer helping make a child and the child making a part. By part count the device made 48% of itself excluding fasteners and 13% including them. Motors and measuring tools raise other questions. Neither count gives the time to an independent second line. Identify the missing items by **time to replace at the next scale**, including who can withhold them.

[Von Neumann, p. 3](https://competitionandappropriation.econ.ucla.edu/wp-content/uploads/sites/95/2017/08/VonNeumannGrowthFixedPoint.pdf#page=3) studies goods produced from other goods and states strong assumptions on scale and expandable inputs. [Trammell and Korinek, March 2026](https://philiptrammell.com/static/egtai_new.pdf#page=1) distinguish automation of production and research. [Davidson and colleagues, May 2026](https://thomas-houlden.com/assets/DHHK_May2026.pdf#page=1) ask when investment and innovation can overcome diminishing returns. The three paths are our smaller examples. They grant each machine the same capability and leave the supply response open.

The immediate test for the US and China is to match the same service and quality, ask what extra orders each could deliver, and verify which outside suppliers could scale alongside the line. [A US and China installation comparison](../mandate-comparison/README.md#factories-and-domestic-suppliers) measures additions. [Pricing and ownership](income.md) determine who can reinvest the proceeds. [The cost of refusal](scarce180.md) can change even when physical output does not.

## A real price collapse

[Fouquet and Pearson, Table 2, p. 13](https://www.lse.ac.uk/granthaminstitute/wp-content/uploads/2014/06/DemLigEEEP2012.pdf#page=13) reconstruct lighting prices and consumption in the transition from England to the UK. The endpoints use constant 2000 pounds per million lumen-hours and thousands of lumen-hours per person. Price falls from 8,000 in 1800 to 250 in 1900 to 2.5 in 2000. Use rises from 1.1 to 255 to 13,000.

| Period | Factor cheaper | Use per person | Price × use index |
|---|---:|---:|---:|
| 1800–1900 | 32× | 231.82× | 7.244× |
| 1900–2000 | 100× | 50.98× | 0.510× |

Even given the actual later price, carrying forward the first century’s log quantity response would predict **27.25 times** the second century’s observed endpoint. The calculation is `255 × 100^(log(255/1.1) / log(32)) / 13000`. Income, infrastructure, quality, coverage, aggregation and uses changed. The product of the two indices need not equal measured household expenditure. This is a retrospective illustration of model risk. It supplies no elasticity for software.

## Checks

The [autonomy-v1 release](../../releases/autonomy-v1.json) pins 33 documents including one excerpt, four checks and the tested commit. Run `just replay autonomy-v1 autonomy` there or `just verify-autonomy` from Git here for the [code](autonomy.py), [comparisons](autonomy.json) and [tests](test_autonomy.py). Run `just verify-autonomy-data .local` for archived evidence. The [joint source ledger](autonomy-files.json) records 91 local searches, exclusions and 15 documents shared with [the simulation study](simulation.md). These are exploratory comparisons except where a protocol explicitly froze decisions.

Run `just verify-proofs`. In [ResearchLab.Autonomy](../../proofs/ResearchLab/Economics/Autonomy.lean), `active` counts units. `ceiling` proves the doubling bound, `same_start` proves equal histories when the feasible additions agree at all reachable sizes and `miss` gives the two-endpoint error bound. [Studies.Autonomy](../../proofs/Studies/Autonomy.lean) instantiates `inventory`, `flow`, `scalable` and `full`. Theorems `identical`, `test_size`, `ten` and `unavoidable` cover the first three rounds under any common orders, the smallest distinguishing fourth order, the three round-ten totals and any common whole-unit estimate respectively. The [compiled reader](../../proofs/CheckAutonomy.lean) matches ten named comparisons including prices, latency and scores. [Dependencies and ways to overturn the results](../../frontier/lineage/autonomy.json).
