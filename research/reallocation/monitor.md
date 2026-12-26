# Could a Vietnamese monitor still need a Chinese factory?

**Yes, even with accurate declarations.** The [earlier ceiling of 25.1%](diversion.md#two-routes) covers a finished monitor passing through unchanged. It puts no ceiling on the share assembled using Chinese components. In a documented design the origin decision and the physical dependence follow different branches of the same product.

## A documented path

[US Customs ruling N349107, June 11, 2025](https://rulings.cbp.gov/ruling/N349107) ([archived text mirror](https://www.customsmobile.com/rulings/docview?doc_id=NY%20N349107)) describes an Acer Vero B7 monitor. For the Vietnam configuration the applicant described these steps.

```text
China     LCD open cell ────┐
Unknown   backlight ────────┴─► display module in Vietnam ────┐
Vietnam   main board, power board and keyboard board ────────┴─► monitor
```

Customs relied on the main board for origin marking in this particular case. The ruling describes a proposed process. It does not verify a factory, assign the open cell a trade code, establish a purchase or imply misconduct. The Thailand configuration differs. A genuine Vietnamese monitor could have a Chinese input and be correctly marked. A buyer who cares about uninterrupted delivery needs to ask how long the cell inventory lasts and which alternative has passed qualification.

The [machine-readable graph](monitor.json) keeps design requirements, candidate trade classes and observed flows separate. As in the [product graph](../production-graph/components.md), a part in a design need not identify its actual supplier. No customs shipment has been matched to this design.

## What the counts permit

We selected monitors after the [previous comparison](diversion.md). US imports of Vietnamese-origin computer monitors grew by **6,986,901** in 2025. We queried [UN Comtrade](https://comtradeplus.un.org/) for annual Chinese exports to Vietnam, original HS 2022 codes, reported counts and unestimated net module weights. The two LCD classes include other sizes and uses. Neither is assigned to Acer. Counts are units, including for the monitor cross-check.

| Chinese exports to Vietnam | 2024 | 2025 | 2025 net kg |
| --- | ---: | ---: | ---: |
| Finished monitors, 852852 | 1,264,235 | 1,757,147 | unused |
| LCD modules with drivers or control circuits, 852491 | 91,402,041 | 148,584,884 | 95,919,925 |
| LCD modules without them, 852411 | 17,411,246 | 23,488,526 | 562,786 |

For a one-module scenario the US increase would require **4.70%** of the with-driver count, or **12.22%** of its annual increase alone. This is a required allocation. Even perfect aggregate records allow zero to all of the US increase to use that pool if compatibility and other destinations are unconstrained. One allocation sends the modules elsewhere and uses other sources for the monitors. Another assigns 6,986,901 compatible modules to the increase and leaves the rest for other uses. Neither is a probability. The annual change is a net difference, so there is no identified set of extra serial numbers.

Weight can reject some stories that counts admit. The other class averages **23.96 grams** per unit. Try a **hypothetical** 500 g minimum for a usable input. Even allocating every gram to eligible units gives at most **1,125,572** of those modules. The larger class still passes both tests for the full gain. Replace 500 g with measured lower limits by model before using this to rule out actual shipments. A broad class average cannot stand in for a specific screen.

For a gain G, pool U, net grams W and strictly positive minimum mass m, let O count units reserved elsewhere, E be gain units excluded from this route and C be confirmed matches. With accurate reports the relaxed interval is

```text
C ≤ attributed units ≤ min(G − E, U − O, floor(W / m)).
```

This deliberately allows all mass to serve the matched subset. The [test](test_monitor.py) enumerates 4,096 small cases including contradictions. The screen sets O, E and C to zero. Do not add route ceilings. A monitor occupies one final unit and an imported finished monitor cannot also count as a Vietnamese assembly. Different modules may be alternatives or stages in a single display. Shared inventory needs a single balance.

## When evidence is strategic

Separate three questions for each lot. Was origin reported accurately? Which inputs came from China? Which deliveries would fail after a cutoff? An audit can answer the first and leave the others open.

Consider a one-period inspection game **only for a supplier with an opportunity to make a false claim**. Honest reporting gives zero incremental payoff. A false claim gives net private gain b before any sanction. A check costs the buyer k, detects a false claim with probability d and then imposes loss F on the supplier and avoids loss L for the buyer. Assume risk neutrality, simultaneous choices, no false alarms and positive parameters. These are illustrative assumptions with no firm-specific estimates.

- At check probability a, the false claim pays b − a d F. At false-claim probability p, the buyer's incremental return to checking is p d L − k.
- If 0 < b < d F and 0 < k < d L, mutual indifference gives a = b/(d F) and p = k/(d L). Outside that interior region these formulas need not be probabilities. If checks copy the original declaration, d can be zero and the check has no deterrent value.
- Under those assumptions lowering the cost of an independent check reduces equilibrium misreporting. Raising the sanction alone can reduce how often the buyer checks while leaving the interior misreporting rate unchanged. A buyer who commits to an inspection rate in advance changes the game. These expressions do not estimate how much trade was misreported.

Record who generated each observation. Two databases repeating one invoice count as one report. If credible undercount limits for units and mass are available, widen U and W by those allowances before applying the upper bound. If reports can be fabricated without limit, drop those constraints. If the US gain is also unreliable, even the target needs independent reconciliation. Missing records alone cannot diagnose deception.

## Next check

Sample US deliveries across manufacturers and months, including a random subset outside any risk screen. Seek independent serial or lot matches to dated panel receipts, teardown identifiers, inventory movements, line output and shipments to other destinations. Record the sample frame, refusals, shared data sources and discrepancies before drawing a rate from inspections. Reconcile opening stocks plus receipts against use, scrap and closing stocks. Mark a missing join unknown. Use qualified alternatives and stock exhaustion dates to test deliverability. Until then the [factory question](../../frontier/questions.md#capacity-diversion) stays open.

## Replay

[Lean checks](monitor-proof.md) now cover the assembly path and what the two aggregate pools allow.

Run `just verify-monitor` for the graph and bounds and `just verify-monitor-data` with the three files listed in [the manifest](monitor.json) under `.local/reallocation/monitor/`. The [previous replay](diversion.md#replay) supplies the US counts. The two UN responses repeat the earlier finished monitor series as a consistency check. They share a reporter. The ruling is preserved via CustomsMobile because the direct endpoint denied automated access.

Exploratory follow-up. PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69` returned no results for `Vietnam monitor assembly`, `tariff evasion` or `customs misreporting` in abstract scope, no year restriction, limit five per query. This is a case study and an illustrative game, with no prevalence inference.
