# The Finnish gas buyer that said no

[Study guide](README.md) · [Game](power.md#when-both-can-happen) · [Frozen comparison](summer-plan.md) · [Numbers](summer-result.json) · [Sources](summer-files.json)

**A smaller summer supply plan would have covered all 92 days of Finnish gas use in 2022. A larger one would have missed every day of July.** The difference was timing. Neither plan describes actual deliveries. The operator changed the calendar, consumption had already fallen and a regional supply route remained open.

This case has an observable demand, refusal and costly follow-through. It tests the physical part of an argument about bargaining power. It cannot say why the buyer refused, what the sender would have done after acceptance or how software changes political decisions.

## The dispute and the dates

| Date | Evidence |
| --- | --- |
| April 2022 | Gazprom Export asked Finland's Gasum to change from euro payments to a ruble procedure. Minimum purchase obligations were also disputed. [Gasum, financial review p. 58](https://www.gasum.com/globalassets/files/pdf/reporting/2022/gasum-financialreport-2022.pdf#page=58). |
| 16 May | [Gasgrid published two calendars](https://gasgrid.fi/tiedotteet/the-supplementary-document-on-technical-capacity-of-balticconnector-interconnection-point-in-the-summer-2022/) for Balticconnector, the route from Estonia. One assumed scheduled maintenance. Another described rearranging operations if imports from third countries stopped. |
| 17 May | [Gasum](https://www.gasum.com/en/news-and-customer-stories/news-and-press-releases/2022/gasum-takes-its-natural-gas-supply-contract-to-arbitration/) rejected the payment change and took the disputes to arbitration. [Contemporaneous reporting](https://yle.fi/a/3-12449447) identifies the buyer as state-owned. A firm's contract decision alone does not establish a government's political objective. |
| 21 May | [Gasgrid confirmed the halt](https://gasgrid.fi/en/bulletins/gas-supplies-through-the-imatra-entry-point-have-been-stopped/) at Imatra. The operator reported a balanced system using Balticconnector. Imatra showed positive physical entry on 20 of 20 days from 1 May, including 33.77 GWh on 20 May, then zero on all 103 days through August. |
| 2 June | [An updated bulletin](https://gasgrid.fi/en/bulletins/the-supplementary-document-on-technical-capacity-of-balticconnector-interconnection-point-in-the-summer-2022-4/) raised the July figure from 12 to 65.4 GWh per day under specified regional conditions. It still showed 40.56 GWh per day in the case without Imatra, Värska or Luhamaa. The proposed floating terminal was a future project. |
| Later | [Gasgrid, annual report p. 23](https://gasgrid.fi/wp-content/uploads/Gasgrid_Finland_Annual-Report_2022.pdf#page=23) dates the Hamina LNG connection to October. [Gasum, p. 58](https://www.gasum.com/globalassets/files/pdf/reporting/2022/gasum-financialreport-2022.pdf#page=58) describes the November award and continuing negotiations. The [subsequent termination](https://www.gasum.com/en/news-and-customer-stories/news-and-press-releases/2023/gasum-has-terminated-its-pipeline-natural-gas-supply-contract-with-gazprom-export/) concerned the pipeline contract. No later asset or legal outcome is counted as summer supply. |

## Three tests fixed before opening the daily records

[Commit 6f90721](https://github.com/nowen4350/research_lab/commit/6f907216e1a97d5709e326f5ce161350f282fa26) fixed the [protocol](summer-plan.md), [scorer](summer.py) and [digest](summer-lock.json) before fetching the load workbook or operating series. We knew the historical sequence and the operator's statement on the day. The three decisions share evidence. Their count has no statistical significance.

The order is the same reported gas use on each date, in GWh on a gross calorific basis. Take the route's maximum inflow to be available for that entire order, with no storage or other supply. Unserved demand expires each day. The 16 May schedule P offers 65.4 per day for 19 days, 45.6 for 11, 12 for July and 65.4 for August. Even 12 in July required flow from Russia through Värska during scheduled maintenance. Plan S offers 40.56 each day. It assumes regional cooperation and changes to operations.

| Test | Finding |
| --- | --- |
| S covers 2022 but fails at least once in 2021 | **Passed.** Peak daily use was 31.5 in 2022 and 65.0 in 2021. Applying the same rate to 2021 misses 82 days. |
| P exceeds total use yet misses more demand than S | **Passed.** P offers 4,143.60 versus 3,731.52 for S. The order totals 2,253.5. July alone requires 735.9. Every July day exceeds 12, leaving **363.9** unserved under P. S misses zero. |
| Actual Finnish entry exceeds 12 on at least one July day | **Passed.** [Gasgrid's physical series](https://transparency.entsog.eu/api/v1/operationaldatas?pointDirection=FI-TSO-0003ITP-00550entry&from=2022-07-01&to=2022-08-01&indicator=Physical%20Flow&periodType=day&timeZone=CET&limit=99) exceeds 12 on 31 of 31 days, ranging from 19.25 to 27.38. The series is provisional. Estonia's confirmed exit exceeds 12 on all 31 dates too. The two sides of a pipe measure related flows. |

The third observation is consistent with the revised calendar. [Firm technical rates](https://transparency.entsog.eu/api/v1/operationaldatas.csv?pointDirection=FI-TSO-0003ITP-00550entry&from=2022-05-01&to=2022-09-02&indicator=Firm%20Technical&periodType=day&timeZone=CET&limit=155) for July range from 43.2 to 65.4. The archived rates incorporate later updates. Neither the observed imports nor the final technical series establishes which terms were guaranteed on 17 May. All 92 recorded summer inflows fit the corresponding technical rate. Summer entry totaled 2,255.82 GWh, 2.32 above reported consumption. Metering, rounding, linepack, domestic inputs and the scope of use require separate reconciliation.

## Gas use fell before the cutoff

Compare the [daily workbook](https://gasgrid.fi/wp-content/uploads/2026/12/Gas-consumption-in-Finland-7.12.2026-1.xlsx) with the same dates a year earlier. This timing check is exploratory.

| Dates | 2021 GWh | 2022 GWh | Change |
| --- | ---: | ---: | ---: |
| January through March | 10,518.8 | 4,906.2 | −53.4% |
| April through 20 May | 2,607.7 | 1,367.0 | −47.6% |
| 21–31 May | 364.8 | 289.7 | −20.6% |
| June through August | 4,260.9 | 2,253.5 | −47.1% |

Gas use had already almost halved before the cut. The [annual report, p. 23](https://gasgrid.fi/wp-content/uploads/Gasgrid_Finland_Annual-Report_2022.pdf#page=23) cites high prices, uncertainty, reduced use and fuel switching. Reported annual Imatra imports fell from 18.8 to 4.7 TWh while Balticconnector imports rose from 6.3 to 7.4. The sums of the workbook's daily use round to the same annual 25.1 and 11.9 TWh as the report. They are two presentations by the same operator. Calendar-year changes cannot isolate the May intervention. A working network can coexist with expensive adaptation and lost production.

## How much storage would bridge the gap?

Each row holds the order fixed and tries a calendar. The last two columns are simultaneous minima for full coverage in a hypothetical store measured in GWh. Opening gas must be present on 1 June. Capacity is the most the store must ever hold.

| Load · calendar | Missed days with no storage | Unserved GWh | Opening GWh | Capacity GWh |
| --- | ---: | ---: | ---: | ---: |
| 2022 · P | 31 | 363.90 | 0 | 363.90 |
| 2022 · P with no July supply | 31 | 735.90 | 0 | 735.90 |
| 2022 · S | 0 | 0 | 0 | 0 |
| 2021 · P | 37 | 1,071.30 | 622.80 | 1,062.70 |
| 2021 · S | 82 | 573.78 | 529.38 | 572.46 |
| 2021 · later 2022 technical rates | 11 | 32.50 | 0 | 13.50 |

Under P in 2022, June can fill an initially empty store before July. Under S in 2021, even unlimited space cannot eliminate the need for opening stock. The table assumes adjustable supply up to each limit, an interchangeable good, no loss, no charging or withdrawal rate constraints and no end reserve. Actual storage access and delivery rights require contracts and a feasible path to the user.

**Five additional summers.** Applying S without storage to every June–August in the workbook gives 92, 82, 0, 2, 3, 0 and 1 missed days from 2020 through 2026. The smallest summer total was 2,035.3 GWh in 2026. Its first day still needed 43.5 GWh. Having storage space alone cannot solve a shortfall on day one. These are tests of one fixed schedule on different loads. The schedule was never claimed to operate in all seven years.

## Did a different route mean different gas?

The dates put limits on what can be inferred about origin. This exercise was added after scoring. None of it changes the three decisions.

- Finland recorded **727.541 GWh** entering in July. Estonia's [exit record](https://transparency.entsog.eu/api/v1/operationaldatas.csv?pointDirection=EE-TSO-0001ITP-00550exit&from=2022-05-01&to=2022-09-02&indicator=Physical%20Flow&periodType=day&timeZone=CET&limit=155) gives 728.633. The monthly difference is 1.091 GWh before rounding. Summing daily absolute differences gives 6.167. Do not add the two sides together.
- [Värska](https://transparency.entsog.eu/api/v1/operationaldatas.csv?pointDirection=EE-TSO-0001ITP-00187entry&from=2022-05-01&to=2022-09-02&indicator=Physical%20Flow&periodType=day&timeZone=CET&limit=155) records zero entry each day. Every [Elering Luhamaa row](https://transparency.entsog.eu/api/v1/operationaldatas.csv?pointDirection=EE-TSO-0001ITP-00493entry&from=2022-05-01&to=2022-09-02&indicator=Physical%20Flow&periodType=day&timeZone=CET&limit=155) has a missing value and refers readers to Conexus. [The reporting operator](https://transparency.entsog.eu/api/v1/operationaldatas.csv?pointDirection=LV-TSO-0001ITP-00493entry&from=2022-05-01&to=2022-09-02&indicator=Physical%20Flow&periodType=day&timeZone=CET&limit=155) shows 910.215 GWh of July entry and zero [reverse flow](https://transparency.entsog.eu/api/v1/operationaldatas.csv?pointDirection=LV-TSO-0001ITP-00493exit&from=2022-05-01&to=2022-09-02&indicator=Physical%20Flow&periodType=day&timeZone=CET&limit=155). [Conexus, annual assessment p. 13](https://conexus.lv/uploads/filedir/Zinojumi/ENG_2022_TSO_annual_assessment_report_FINAL.pdf#page=13) identifies the Russian connection. Other regional supply, including flows through Lithuania and withdrawals from storage, was possible.
- Give that single entry point every advantage. Allow all its gas to serve Finland immediately and ignore other customers, transit losses and downstream restrictions. Matching daily entries without inventory can explain at most **348.711 GWh** of Finland's 727.541. Despite the larger monthly total, the upstream record falls short on 16 dates. With unlimited carry starting empty on 1 July, it could explain up to **525.012**. Full matching under those assumptions requires 202.529 already in stock and space for 327.372 in total.

These are upper bounds under specified timing constraints. The 202.529 GWh gap could include deliveries from source gas stored before July. No positive amount of Finnish gas is assigned a Russian origin by these data. The routes also do not establish independence. The [June bulletin](https://gasgrid.fi/en/bulletins/the-supplementary-document-on-technical-capacity-of-balticconnector-interconnection-point-in-the-summer-2022-4/) identifies distinct conditions for losing Imatra alone and losing all three entries.

The operator files use different clock labels. Match by reported gas date. Shifting the upstream dates one day in either direction moves the opening requirement to 163.777 or 219.994 GWh. Substituting Estonia's exit on reported dates gives 203.228. Identify the commercial origin with nominations, storage vintages, alternative inputs, contractual priority, network balances and timing. A monthly concentration ratio cannot replace those records.

## What follows for bargaining

Keep the [original bargaining assumptions](power.md#when-both-can-happen), including credible relief, a sender that would prolong against resistance and a cutoff for starting. Suppose unmet units are the only avoidable loss and each has the same cost. Express the effective tolerance `r` in units of missed service. **A switch from P to S deters an attempt that would have begun under P exactly when the shortfall under S is at most r and the shortfall under P exceeds r.** In the 2022 comparison without storage this gives `0 ≤ r < 363.9 GWh`. If both plans have enough inventory, that distinction disappears.

No observed political tolerance is used. The demand was actually made and deliveries actually stopped. That rules out interpreting this as an example of deterrence. If the summer order were known and fully secured in advance under S, the cutoff rule would predict no attempt. The observed sequence contradicts that joint interpretation. We cannot infer which premise to reject, including the restriction to a single summer. The original negotiation involved different firms, disputed obligations, uncertain supply arrangements and other objectives.

For an industrial purchase, the equivalent observation is a qualified, independent input by each due date. To connect cheaper software, hold the orders fixed and move the entrant's qualification date. Test whether any of the missed dates changes. Measure the price and credit response separately. This case estimates no software effect or conflict probability.

## Proofs and replay

For a day with usable inflow limit `a` and order `d`, work backward from a final requirement of zero. If the next day needs `w` on opening, today needs `max(0,d+w−a)`. The largest requirement is the minimum storage capacity. For a given store, serve current orders first and keep the remaining supply up to capacity. One extra unit carried forward saves at most one later unit. That is why withholding a deliverable unit cannot improve total service. Different priorities, decay or later penalties change the problem.

[DatedSupply](../../proofs/ResearchLab/Economics/DatedSupply.lean) proves `marginal`, `attained`, `optimal`, `within`, `peak`, `full`, `feasible`, `tight` and `deterrence`. [GasCalendar](../../proofs/Studies/GasCalendar.lean) proves `same_date`, `threshold`, `switch`, `calendars`, `application`, `earlier_decline` and `july_entry`. The [existing buffer result](../../proofs/ResearchLab/Economics/Buffer.lean) fixes net inflows. Here surplus deliveries can be declined. [Earlier waiting jobs](../../proofs/ResearchLab/Economics/Flow.lean) have no storage limit.

Run from the repository root. The [release](../../releases/summer-v1.json) fixes the [tested source](https://github.com/nowen4350/research_lab/commit/3d6f8221803e1f5d15da4af118c86771b4703ca4) and 21 digests. [Four checks](../../releases/#factories-and-suppliers) replay in a clean tree. The joint check below uses both private inputs and the package cache.

| Check | Contents |
| --- | --- |
| `just verify-summer` | [Public aggregates](summer-result.json), prediction digests, 19 tests and a [search](daily_cover.py) over 7,290 small inventory problems. Daily inputs are private. |
| `just verify-summer-data .local` | [Rebuild](summer_report.py) from 21 files under `.local/advantage/finland/v1/`. Check 37 passages, both calendar tables, consumption and flow records. |
| `just verify-proofs` | Compile the library, audit the declarations and [check 22 numerical inputs](../../proofs/CheckSummer.lean). |
| `just verify-summer-lean .local` | With the Lean package cache, pass all 24 calendars privately through the Lean functions. Compare 1,842 daily supply and load pairs across scenarios. Repeated dates are shared observations. |

**Rounding check.** The [second read](summer_audit.py) extracts the 644 summer dates directly from workbook XML. Some stored decimals differ slightly from an exact tenth. Apply the frozen rounding to kWh first. Moving each day's use by up to 0.05 GWh in either direction preserves both plans' missed-day counts in all seven summers. This addresses numerical resolution only. Separate SQL window calculations reproduce the two July storage comparisons from the operating records.

The [reader](gas_series.py) checks operator IDs, direction, units, status and gas dates against [ENTSOG](https://transparency.entsog.eu/) and the [API manual, pp. 14–15](https://transparency.entsog.eu/api/archiveDirectories/8/api-manual/ENTSOG_TP_API_UserManual_v3.0.pdf#page=14). Finnish gas consumption uses cells B/C in 2020–21 and C/D afterward. Workbook labels give GWh per day. Convert to kWh before comparing and retain Wh for the cross-border exercise. Use the day starting on the stated date. Firm technical rates apply through the day before each interval ends. JSON and CSV queries overlap by design. They are the same Gasgrid series. [Local search](summer-search.json) found no direct study in twelve queries. The only hit concerned historical Polish industry. The archived reports, notices and operating records supply the evidence.
