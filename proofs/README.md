# Shared Lean proofs

Use this Lake project for results that several studies could apply. It pins [Lean](lean-toolchain) and [Mathlib](https://github.com/leanprover-community/mathlib4/tree/0df444a360eaa60ab8c11dca51a86af692955474) at 4.33.1. The [manifest](lake-manifest.json) records exact Git revisions. Earlier proofs about [warning times](../research/early-warning/Warning.lean), [queues](../research/productive-capacity/Worlds.lean) and [pooling](../research/procurement-locality/Pooling.lean) use only Std and keep their own replay commands.

## Run the checks

With [Elan](https://lean-lang.org/install/) installed, run from the repository root. Initial setup needs network access. Fetch the [compiled cache](https://github.com/leanprover-community/mathlib4/blob/v4.33.1/Cache/README.md) for the imports and their dependencies.

```sh
(cd proofs && lake exe cache get Mathlib.Algebra.Order.BigOperators.Group.Finset Mathlib.Data.Finset.Max Mathlib.Data.Real.Basic Mathlib.Logic.Function.Basic Mathlib.Algebra.BigOperators.Group.Finset.Basic Mathlib.Tactic.NormNum Mathlib.Tactic.Linarith Mathlib.Tactic.Ring)
just verify-proofs
```

For a warm checkout run only `just verify-proofs`. It builds [ResearchLab](ResearchLab.lean) and [Studies](Studies.lean) and runs the [axiom checks](Audit.lean). The separate Python QA suite does not install Lean. Keep .lake local. Change the toolchain, dependency revision and manifest together on a deliberate upgrade.

The [coupled repair study](../research/trade-stop/coupled-reserve.md) uses [CoupledWork](ResearchLab/Economics/CoupledWork.lean) for a lower bound over all allowed paths. [WorkClock](ResearchLab/Economics/WorkClock.lean) relates path cost to the timed ODE. [WorkResponse](ResearchLab/Economics/WorkResponse.lean) gives an optimal schedule, [WorkSignal](ResearchLab/Economics/WorkSignal.lean) prices bounded errors and [WorkBand](ResearchLab/Economics/WorkBand.lean) localizes the [WorkGate](ResearchLab/Economics/WorkGate.lean) inspection proof. The [example](Studies/CoupledReserve.lean) gives the numbers. A [counterexample](Studies/ReserveChallenge.lean) tests the assumed shape. Run `just verify-coupled-reserve` to check the independent calculations.

For [sensor timing](../research/trade-stop/filter-clock.md), also fetch `Mathlib.Analysis.ODE.ExistUnique`. [FilterFlow](ResearchLab/Economics/FilterFlow.lean) and [FilterExistence](ResearchLab/Economics/FilterExistence.lean) cover the solution. [FilterSeries](ResearchLab/Economics/FilterSeries.lean) and [FilterRamp](ResearchLab/Economics/FilterRamp.lean) turn an integer polynomial into a bound at every time. [FilterSchedule](ResearchLab/Economics/FilterSchedule.lean) solves the flexible clock. The [application](Studies/FilterClock.lean) proves the two grid cutoffs, the missed peak and the flexible minimum. Use `just verify-filter-clock` to check the generator against the embedded coefficients.

For the [inventory paper](../research/trade-stop/stock-fit.md), include `Mathlib.Analysis.ODE.Gronwall Mathlib.Analysis.SpecialFunctions.ExpDeriv Mathlib.Analysis.Calculus.Deriv.Pow Mathlib.Analysis.Calculus.Deriv.Inv` in the cache command above. The [path comparison](ResearchLab/Economics/Stock.lean) and [least-squares application](Studies/StockFit.lean) compare every point of the trajectory with two rational functions.

For [inventory and pricing](../research/trade-stop/clearing.md), [Decay](ResearchLab/Economics/Decay.lean) composes exact solutions across deliveries. [KitMarket](ResearchLab/Economics/KitMarket.lean) classifies all price equilibria, and [Clearing](Studies/Clearing.lean) proves the allocation chosen before delivery timing resolves. [Converter](Studies/Converter.lean) proves the continuous operating and geometry bounds for the [buck–boost candidate](../research/capital-worlds/converter.md). The separate CAD checks verify the saved artifacts.

The [delivery specification](ResearchLab/Economics/TripSpec.lean) has two executable solutions. The [study and proof guide](../research/trade-stop/trips.md) covers a sharp search bound, a quotient algorithm, [guaranteed spare trips](ResearchLab/Economics/TripRange.lean) and the equivalent [Boolean clauses](ResearchLab/Economics/TripSAT.lean).

For the [sealed auction](../research/trade-stop/sealed.md#two-passes-instead-of-repeated-auctions), [SlotAuction](ResearchLab/Economics/SlotAuction.lean) checks the executable schedule, pivot payments and truthful reporting. [Sealed](Studies/Sealed.lean) shows how one losing bidder can change every winner’s bill.

## Trace and revise a proof

[Policy proofs](../research/trade-stop/policy-proof.md) compare path invariance, a deadline game and optimal exercise. The [envelope theorem](ResearchLab/Decision/ExerciseBound.lean) bounds a plan at any finite horizon using two local inequalities. `just verify-policy-proof` checks small cases independently.

For a worked example follow [the Texas report](../research/data-centers/texas.md#what-the-measured-peaks-bound) through [the graph](../frontier/lineage/peaks.json). Run `just verify-operators .local` for the nine archived sources. During `just verify-proofs`, [CheckPeak.lean](CheckPeak.lean) reads the published integer MW, hours and MWh and checks that `Studies.DataCenters.november_peak_bound` actually yields those bounds. Its input is the public aggregate. Verifying what the meters cover remains a separate task.

[Expansion](ResearchLab/Economics/Expansion.lean) derives the funding ceiling directly from the bill and solves for an optional project's price. [The two sites](Studies/Expansion.lean) show why an advantage in final output need not imply a larger response to a price drop. See [the assumptions and numerical checks](../research/productive-capacity/expansion.md).

The [proof index](../frontier/knowledge-index.md#proofs) pairs each theorem with its source line, direct lab lemmas and downstream reading. For example, `just knowledge impact lean:ResearchLab.Flow.deadline_iff` follows the calendar result into [production](../research/productive-capacity/capital.md). [Trade](../research/export-entry/breadth.md) tests whether the necessary physical inputs can be recovered from export data. [Income](../research/productive-capacity/income.md) separates who benefits from how prices are set.

For [remote remedies](../research/remedy-time/#what-lean-proves), [CheckRemedy.lean](CheckRemedy.lean) reads the six pairs and integer count bounds in the [diagnostics](../research/remedy-time/diagnostics.json). It checks the day 180 decisions, confirms the six input tuples in the study and applies `Studies.RemedyTime.all_six` over days 223 through 476. Run `just verify-remedy-time-data .local` separately to check the dated reports and the construction of those bounds.

After changing Lean run `just proof-links`, inspect the diff of [declarations.json](declarations.json) and run `just verify-proofs`. [Trace.lean](Trace.lean) reads the elaborated types and bodies. The [driver](dependencies.py) compiles standalone studies in a temporary directory, follows generated helpers and records the next named lab declarations and vendored constants. Use one declaration header per line with the name on that line. The inventory keeps anonymous examples separate. External libraries have version pins, without a separate record for every Mathlib lemma.

Link each result from its companion paper in [the graph](../frontier/knowledge.md). Add measured inputs and interpretation to the **application**. The proof can remain valid when a proposed application fails.

## Where a proof belongs

Use one Lake project for new work. The [shared library](ResearchLab.lean) defines reusable results. The [applications](Studies.lean) specialize those results for individual studies. Each study keeps its data, interpretation, runnable model and empirical tests in [research](../research/). Existing standalone Std proofs retain their original commands so old releases remain reproducible.

| Layer | Example | What belongs here |
|---|---|---|
| General decision theory | [Information](ResearchLab/Information.lean) | Definitions and theorems with explicit hypotheses, independent of any dataset |
| A reusable extension | [Opportunity cost](ResearchLab/Information/OpportunityCost.lean) | The cost of displacing future work, shared by two applications |
| Adaptive measurement | [Measurement](ResearchLab/Information/Measurement.lean) and [Meter](Studies/Meter.lean) | Bound the best plan between two error rates and derive a [joint price and error cutoff](../research/observability/graph.md#when-price-and-error-change-together) |
| Economics | [Incentives](ResearchLab/Incentives.lean) and [Capacity](ResearchLab/Economics/Capacity.lean) | Preference comparisons and spending under capacity constraints |
| A study application | [SecondRead](Studies/SecondRead.lean), [Supply](Studies/Supply.lean) and [Production](Studies/Production.lean) | Domain assumptions, units, parameter choices and a conclusion the study can use |
| External source | [Economics pins](#economics-source-pins) | Unchanged upstream files, provenance, licenses and checksums |

### Add a result

1. Search for the statement in Lean and Mathlib first. For reusable work, add a focused module under `ResearchLab/<Topic>/` and use a matching namespace. For an application, use `Studies/<Study>.lean` and `namespace Studies.<Study>`. Import the narrowest shared modules. A study may have several independent files. Factor common dependencies into the shared library.
2. Import each new file directly from the corresponding entry point. Keep both entry points as import lists. Shared modules cannot import studies. Study modules cannot import each other. This lets two studies share a result without acquiring each other's assumptions.
3. In the study README link the exact declaration, state units and hypotheses, and distinguish derived conclusions from measured inputs. Test the connection to the executable model. Preserve a published statement by giving a materially different theorem a new name. Pin releases to the tested Git commit.
4. Run `just verify-proofs`. The [audit](Audit.lean) checks direct registration, dependency direction and transitive axioms of compiled declarations from both trees. It allows only `propext`, `Classical.choice` and `Quot.sound`. It fails on empty libraries. [Small fixtures](test-audit.sh) check that an omitted file, a postulate, an unfinished proof, an empty study library and a forbidden import all fail. For a quick edit, run `lake build Studies.Supply` inside `proofs/`.

### One theorem, two questions

In [slot_threshold](ResearchLab/Information/OpportunityCost.lean), using a slot is strictly worthwhile when the immediate reduction in expected loss exceeds the fee plus the increase in optimal future loss. Use the same units throughout. Future losses exclude the immediate action and fee to avoid counting them twice.

- [Second reads](../research/second-read/decisions.md). `Studies.SecondRead.displaced_review` identifies when a locally helpful review fails to improve the whole queue. A tie does not give a strict improvement.
- [Late shipments](../data/supply-chain/). `Studies.Supply.delay_budget` uses the [planning example](../research/value-of-information/). With no future queue, the extra delay charge must be below 2.10 utility units for the two-check allowance to remain strictly better. Lean takes 3.10 and 1.00 as inputs, scaled by ten. Run `python3 research/value-of-information supply --trace` from the repository root to check those inputs.

## Reuse a result

The [information module](ResearchLab/Information.lean) extends the [two-scenario calculation](../research/productive-capacity/worlds.md) to finite sets, real-valued losses and arbitrary observable signals.

| Result | Hypothesis to check in a study | Conclusion |
|---|---|---|
| `ResearchLab.oracle_bound` | Nonnegative weights and an oracle at least as good in every state | The oracle's weighted loss is a lower bound. |
| `ResearchLab.free_information` | A nonempty finite action set and a finite menu containing every constant rule | Some rule using the signal does at least as well as every fixed action before fees. |
| `ResearchLab.fee_threshold` | Before and after losses and the fee share units | The new option strictly improves loss exactly when the fee is smaller than the reduction. |

For expected loss use nonnegative weights summing to one. A noisy observation can be represented by states that include both the underlying condition and the observed signal. The rule sees only the signal. In a radiology workflow a mandatory review may delay every decision, including one that ignores the suggestion. Price that delay separately or change the feasible menu. The theorem does not promise a gain for a particular human or algorithm.

Inside this project use `import ResearchLab.Information`. Search by type with [Loogle](https://loogle.lean-lang.org/) and inspect hypotheses with `#check` and `#print`. We reuse `Finset.sum_le_sum` to aggregate inequalities and `Finset.exists_min_image` to select a minimizing rule. For source search try `rg 'exists_min_image' proofs/.lake/packages/mathlib/Mathlib`.

## Evidence and assumptions

1. **Compiled theorem.** Import it, check the exact statement, and prove the application satisfies its hypotheses. The audit checks each registered module automatically.
2. **Published mathematical argument.** Cite the edition, theorem or page, variables and assumptions. If the result has no compatible formalization, pass its statement as an explicit hypothesis to a conditional theorem. Label the conclusion conditional. A citation does not discharge a Lean proof obligation.
3. **Empirical premise.** Link the data release, calibration and sensitivity check. A theorem can establish what follows from a demand curve without establishing that the curve fits.

## Incentives across teams

[When a quality check pays](../research/productive-capacity/validation.md) connects the results below to the [binary rule](ResearchLab/Information/Binary.lean) and [a worked example](Studies/Validation.lean) with a range of rework rates.

[Incentives.lean](ResearchLab/Incentives.lean) imports both economics libraries together with our information module. It checks three statements.

- **Best response.** Fix everybody else's choices. If a decision maker was already playing a best response and their payoff at every possible profile is unchanged, no unilateral switch becomes strictly preferred. We apply EconCSLib’s `IsBestResponse.congr_payoff` and use Econlib’s `preferenceOfUtilityIn_lt_iff` to translate the result to preferences. This says nothing about a new equilibrium after other people change their actions.
- **Cost threshold.** Let S be the chooser’s gross saving, F the automation fee and R the extra work shifted to others. Private cost falls while total cost rises exactly when **F < S < F + R**. The fee is an external expense paid once. Costs are in common units.
- **Preference reversal.** When utility equals negative cost, those same strict inequalities characterize opposite preferences over manual and automated work. Ties at either endpoint are excluded.

For example, a team cuts its cost from 100 to 70 and pays 10 for automation. The team saves 20. If downstream verification adds 25, the organization spends 105. These are invented costs. Measuring displaced work is necessary before applying the result to a real workflow.

## Material flows

[Stocks](ResearchLab/Economics/Stocks.lean) gives a balance over time, a cumulative bound under an annual ceiling and a feasibility condition when returns arrive after use. [Robotics](Studies/Robotics.lean) applies the bound in kilograms to a hypothetical fleet. Check the [timing assumptions, scope and numerical inputs](../research/production-graph/#what-the-proofs-establish) before reusing the result.

[Components](ResearchLab/Economics/Components.lean) proves the whole-unit capacity bound for a fixed design. [RobotParts](Studies/RobotParts.lean) applies it to three simultaneous semiconductor budgets. The [parts study](../research/production-graph/components.md#cost-and-throughput) separates the observed requirements from the hypothetical available counts.

[Buffer](ResearchLab/Economics/Buffer.lean) characterizes feasible lossless storage and bounds partially observed installed stock. [Cohorts](ResearchLab/Economics/Cohorts.lean) relates annual growth to successive groups with a common age profile. [DataCenters](Studies/DataCenters.lean) applies both results and bounds coincident electricity demand from individual peaks. See the [study assumptions and checks](../research/data-centers/#proven-statements).

## Supply relationships and leverage

[AccessPrice](ResearchLab/Economics/AccessPrice.lean) combines the factory with a buyer's alternative. [PriceFloor](ResearchLab/Economics/PriceFloor.lean) separates receipts from the benchmark. [Exposure](ResearchLab/Economics/Exposure.lean) checks which allocations are unavoidable and what survives a censored table. See [the study applications](../research/leverage/) and the [numerical checks](CheckLeverage.lean).

[Crisis](ResearchLab/Economics/Crisis.lean) and [SupportRisk](ResearchLab/Economics/SupportRisk.lean) compare observed and uncertain support in [the Taiwan games](../research/leverage/taiwan.md). [Relief](ResearchLab/Economics/Relief.lean) and [its Strait application](Studies/Strait.lean) distinguish observed losses from incentives to change policy in [the sanctions study](../research/leverage/pressure.md). [RateComparison](ResearchLab/Economics/RateComparison.lean) checks [how much selective missing documentation could change the comparison](../research/leverage/roster.md#did-the-documentation-rate-fall). [Distribution](ResearchLab/Economics/Distribution.lean) derives [publisher responses](../research/leverage/weights.md). [CountTail](ResearchLab/Economics/CountTail.lean) gives the exact [probability range](../research/leverage/roster.md#how-confident-can-we-be-without-independence) from a count mean alone.

## Service, alternatives and effective capital

[Workstream](ResearchLab/Economics/Workstream.lean) and [Standby](ResearchLab/Economics/Standby.lean) give a reverse target calculation and a [limit to portfolio guarantees](../research/continuity/backups.md). [JointOutput](ResearchLab/Economics/JointOutput.lean) covers joint batches. [Claimants](ResearchLab/Economics/Claimants.lean), [OrderStatus](ResearchLab/Economics/OrderStatus.lean), [Reconciliation](ResearchLab/Economics/Reconciliation.lean) and [BundledCounts](ResearchLab/Economics/BundledCounts.lean) distinguish committed mass, units due, customs discrepancies and [repeated purchases](../research/continuity/vehicles.md).

[Participation](ResearchLab/Economics/Participation.lean) and [Standing](ResearchLab/Economics/Standing.lean) separate [voluntary agreements](../research/continuity/conflict.md) from continuing membership. [WarningTest](ResearchLab/Economics/WarningTest.lean) bounds paired probability losses even with missing labels. [CapitalService](ResearchLab/Economics/CapitalService.lean) and [Serving](ResearchLab/Economics/Serving.lean) give [stage capacity](../research/continuity/science.md) and [active session](../research/continuity/serving.md) thresholds.

[ReportedShares](ResearchLab/Economics/ReportedShares.lean) computes the smallest error compatible with one denominator across several reported percentages. [ShareAudit](Studies/ShareAudit.lean) applies this to [recovered germanium](../research/continuity/recycling.md).

[CheckContinuity](CheckContinuity.lean) verifies selected constants from 13 aggregate files against nine numerical applications. See [the replay](../research/continuity/#replay) for the observations, illustrative inputs and coverage limits.

## Trade interruptions and replacement

The [trade study](../research/trade-stop/) separates what was bought, what could be redirected and what was received by the deadline. [CheckTradeStop](CheckTradeStop.lean) compares selected exact numbers with the application modules. The [offline rebuilds](../research/trade-stop/#replay) check the data and numerical witnesses.

- [First visits](ResearchLab/Economics/FirstVisit.lean) trace purchases without counting loops twice. [Price bounds](ResearchLab/Economics/Rationing.lean) give an [explicit separation between scenarios](Studies/TradeSpread.lean). [Fixed orders](ResearchLab/Economics/FixedOrders.lean) and [production priority](ResearchLab/Economics/Priority.lean) give [different outcomes after the same loss](Studies/OrderRules.lean).
- [Order requirements](ResearchLab/Economics/OrderFloor.lean) and [their applications](Studies/OrderLimits.lean) bound expansion even with surplus imports or a missing domestic industry. [Replacement](ResearchLab/Economics/Replacement.lean) and [pooling](ResearchLab/Economics/Pooling.lean) apply to [monthly imports](Studies/ImportCalendar.lean). [Two dates](ResearchLab/Economics/TwoDates.lean) and [matching covers](ResearchLab/Economics/MatchCover.lean) constrain [Thai deliveries](Studies/ThaiClock.lean).
- [Component combinations](ResearchLab/Economics/Combinations.lean) and [atom balances](ResearchLab/Economics/MaterialBalance.lean) constrain [cooling equipment](Studies/CoolingMix.lean). [Stock accounting](ResearchLab/Economics/Adjustment.lean) supports the [oil, gas and export comparisons](Studies/EnergyChanges.lean). [Reservation](ResearchLab/Economics/Reservation.lean) asks [who invests before pressure starts](Studies/CapacityChoice.lean).

### Import replacement by product

The [tariff-line comparison](../research/reallocation/) uses [two years of origin quantities](ResearchLab/Economics/Simultaneous.lean), the [threshold for replacement](ResearchLab/Economics/Offset.lean), [incidence and missing records](ResearchLab/Economics/FailureRate.lean), [origin concentration](ResearchLab/Economics/OriginShares.lean) and [unit values](ResearchLab/Economics/UnitValues.lean). Its [applications](Studies/Reallocation.lean) separate a conditional majority after a large decline from a majority of exposed products. [CheckReallocation](CheckReallocation.lean) reads the empirical inputs, including the two previously studied cooling products. Run `just verify-reallocation` for the public checks and `just verify-reallocation-data` to rerun the Census reader.

## Physical capital and bargaining

[Who gains power when software gets cheaper?](../research/advantage/) tests links between three kinds of evidence. [CheckAdvantage](CheckAdvantage.lean) matches nine city inputs, production and trade quantities, incentive examples and the starting continuation games. See [the replay](../research/advantage/#replay) for the independent raw data checks.

- [Capital per team](ResearchLab/Economics/CapitalLead.lean) and [stage accounting](ResearchLab/Economics/StageShare.lean) separate output growth from share changes. [Refusal](ResearchLab/Economics/Refusal.lean) bounds output permitting both a share gain and deterrence. [The example](Studies/CapitalShift.lean) connects qualification to [policy choices](../research/advantage/power.md) and separates those from the income calculation.
- [Exclusive offers](ResearchLab/Economics/ExclusiveOffer.lean) price the best competing use. [The project menu](Studies/BackupMenu.lean) reuses the earlier pressure game to check [who pays a premium](../research/advantage/offers.md).
- [Qualification time](ResearchLab/Economics/QualificationWait.lean) prices a commitment before the first cash shortfall. [Divisible durations](ResearchLab/Economics/ContinuousCover.lean) test the role of a whole period. [Survival](Studies/Survival.lean) applies both to [the timing example](../research/advantage/timing.md).
- [PermitPilot](Studies/PermitPilot.lean) compares [equal-city and prior-watt weights](../research/advantage/permits.md). [SolarPower](Studies/SolarPower.lean) checks [stage constraints](../research/advantage/factories.md) and a [discrepancy across sources](../research/advantage/origin.md).
- [Daily supply](ResearchLab/Economics/DatedSupply.lean) gives the optimal service and simultaneous minima for opening stock and storage space. [GasCalendar](Studies/GasCalendar.lean) joins both calendars to a common incentive threshold. [CheckSummer](CheckSummer.lean) checks 22 aggregates, and `just verify-summer-lean .local` evaluates the definitions on [24 private calendars](../research/advantage/finland.md#proofs-and-replay).

## Economics source pins

The [Lake configuration](lakefile.toml) builds three unchanged source modules against our existing Mathlib pin. This keeps one Lean environment and avoids importing the projects’ incompatible toolchain pins. Other modules have not been tested.

| Source and exact revision | Imported files | Upstream Lean |
|---|---|---|
| [Econlib](https://github.com/danlyng/Econlib/tree/d7bd9477476cade1c6695c8891746048ceddc52f) | [Preferences.Basic](vendor/Econlib/Econlib/Preferences/Basic.lean), [license](vendor/Econlib/LICENSE) | 4.29.0 |
| [EconCSLib](https://github.com/gametheoryinlean/EconCSLib/tree/343df1d29c8339bb51f633c035992c53131f04cf) | [StrategicGame.Basic](vendor/EconCSLib/EconCSLib/GameTheory/StrategicGame/Basic.lean), [BestResponse](vendor/EconCSLib/EconCSLib/GameTheory/StrategicGame/BestResponse.lean), [license](vendor/EconCSLib/LICENSE), [notice](vendor/EconCSLib/NOTICE) | 4.36.0 |

Both use Apache 2.0. The two deprecation warnings about `Set.mem_setOf_eq` come from the unchanged Econlib file. To update, copy the original paths and license files from a reviewed revision into its library directory under vendor. Compare with upstream, update the revision above and regenerate [SHA256SUMS](vendor/SHA256SUMS). Run `just verify-proofs` with GNU sha256sum, Lake and the pinned toolchain. It checks the files, builds the library and audits our results. The upstream repositories are unnecessary for replay.
