# Will service that fit the 2025 grid still fit the next summer?

27 December 2026 UTC. Transfer the [eight regions and power contract](power-plan.md), including all 2024 ceilings, unchanged after observing the 2025 scores. Use newly retrieved [July–December data](https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_BALANCE_2026_Jul_Dec.csv) plus the earlier half. Test January through November 2026, 8,016 hourly intervals on Pacific standard time. Keep the exact file vintage. Raw values may change as outages and errors are revised.

## Prior information

I have seen [EIA's October summary](https://www.eia.gov/todayinenergy/detail.php?id=68305) reporting new peaks of 162.6, 91.1 and 58.0 GW in PJM, ERCOT and SWPP and their dates, plus the old figures and some heat-wave reporting. The dates are different. Coincidence across the eight areas matters more to the new test. The first half was previously available as part of the lab's earlier energy study. I have inspected its header conventions and used early hours for 2025 calendar alignment. I have seen the July–December file size and start of the header. I have not looked at the 2026 pooled hourly series, maxima of simultaneous losses, service levels, queues or promise outcomes. This is a partially sighted retrospective transfer. No test of a specific physical interconnection is intended.

## Contract

Each area has processors drawing up to 5% of its 2024 adjusted demand peak. Clip the headroom in each area to the smaller of that amount and positive slack below the 2024 ceiling. Add the eight areas. Give no contribution to hours missing demand at a site. Include an optimistic replacement with full service for those cells after scoring. Reject duplicate timestamps or missing rows. Do not let pre-existing demand exceeding the ceiling count as negative supply. The headroom is an assumed limit on new work. No site or transmission rights are inferred.

Identical computers let jobs move between sites without delay, loss, idle draw or cost. At each hour consume the urgent portion of the promised rate immediately. Apply remaining service to waiting work oldest first, including the new batch. Whole units of the table are GW of continuous draw at fixed productivity. Repeating each hour is one GWh of work per GW. Fail if urgent demand is unmet or if end-of-hour unfinished work ever exceeds the allowed extra hours times the deferrable release. Report closing backlog, without requiring jobs still within deadline at the end of November to be finished early. Start empty. This is a necessary test through the cutoff, with no annual wrap.

## Predictions

Each promise is just below a corresponding 2025 pooled ceiling. I expect the short deadline products to fail first. A zero means at least one failure.

| GW | Urgent share | Extra hours | Call |
|---:|---:|---:|---:|
| 8 | 100% | 0 | 0 |
| 16 | 50% | 4 | 0 |
| 24 | 0% | 4 | 0 |
| 26 | 0% | 24 | 1 |

Fifth call. At least 98% of full installed electricity fits when summed across all hours, even if a promise fails. Define full electricity as installed GW times 8,016 hours.

Freeze the [five calls](carry-lock.json), data digests and protocol before scoring. Report the event dates and binding intervals, any cases that turn on missingness, and whether each product would have passed in 2025 on the same months. Comparisons of additional installations, onsite backup, revised caps or arrival rates after scoring will be exploratory.
