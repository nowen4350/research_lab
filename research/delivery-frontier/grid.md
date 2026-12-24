# When did new TVA turbines become useful power?

**In the hours when TVA's area needed the most power, its new gas plants recorded output averaging 66% to 87% of their summer rating.** That average covers only the hours with data. These are EPA gross readings at the generator. They measure neither net power delivered to customers nor supply TVA could guarantee.

- **Peak hours.** In the top hour of 2025, Colbert and Paradise recorded 806 MW against a combined summer rating of 1,326 MW. EPA has no value for Johnsonville in that hour. For Paradise it has none in the top hour of 2024.
- **Dates.** Sixteen units took 20 to 269 days from first grid power to commercial service. The first date is a proxy from an EPA field. It fits TVA's own reports for 13 of those units. We found no such check for Colbert's three, and Colbert's service date comes from the trade press.
- **Energy.** Correct service dates and a standard output rate gave 343 GWh for Johnsonville from December 2024 through December 2025. EPA recorded 554 GWh gross. Adding TVA's reported test power would raise that to an estimated 648 GWh, but only if TVA's printed unit is wrong by a factor of 1,000.

This is a retrospective study of one utility, made on December 24, 2026 after the outcomes were known. It leaves the [frozen forecasts](../data-centers/targets-protocol.md) alone. It extends the [national power test](../data-centers/power-gate.md) with dated units, hourly output and hourly load in one balancing area.

## Was the power there at peak?

We take the 100 highest-load hours of each year in TVA's area. The first figure is average EPA gross output divided by net summer capability, over the hours with data. The range in brackets covers all 100 hours by letting each missing hour be anything from zero to the full summer rating.

| | 2024 | 2025 | January to June 2026 |
|---|---:|---:|---:|
| Average load, MW | 30,934 | 31,380 | 30,040 |
| Average net imports, MW | 3,622 | 4,314 | 3,166 |
| Colbert, 663 MW | 71% | 66% | 69% |
| Paradise, 663 MW | 87% (43% to 93%) | 85% | 75% |
| Johnsonville, 530 MW | No data | 67% (30% to 85%) | 69% |
| Hours with data, Colbert / Paradise / Johnsonville | 100 / 50 / 0 | 100 / 100 / 45 | 100 / 100 / 100 |

**The missing hours are not random.** Paradise lacks all 50 of its hours after TVA had declared it in service, and they include the 2024 peak on January 17. In 2025 Johnsonville lacks 55 hours. Of these, 39 came before its first units entered service, including the January 22 peak. The other 16 came after, while Unit 26 was not yet reporting. We need all ten units before we count an hour. No Johnsonville hour in 2024 is counted because the plant was not in service.

The averages hide low hours. Colbert was below half its rating in 18 of the 100 hours in 2025, and Paradise in 25 of the 100 in 2026. TVA imported 5,917 MW in the top hour of 2025. The files do not say whether low output meant an outage, a fuel limit, a held reserve or a cheaper source elsewhere. **They cannot show how much of each plant was firm.**

| What we varied | Effect on the averages |
|---|---|
| Move the unit clock one hour either way | Less than 3 points |
| Convert gross to net with the 98.2% ratio measured at Paradise | 1 to 2 points lower |
| Use TVA's own [654 MW](https://d18rn0p25nwr6d.cloudfront.net/CIK-0001376986/9b4ada88-d19c-4a85-abdc-06219b636865.pdf#page=55) for Paradise | About 1 point higher |

The net ratio is measured only at Paradise, where single months ran from 92.6% to 98.8%. Colbert and Johnsonville may differ. Output can pass the summer rating in cold weather, as Paradise did with 722 MW on January 27, 2026. The upper bounds above are therefore not physical limits.

## From delivery to service

We follow all 24 combustion turbines at TVA's own plants with an EPA date from June 2023 on. Eight were unfinished at our cutoff and stay in the table as open cases.

| Project | Equipment on site | First grid power, EPA proxy | Commercial service | Days between |
|---|---|---|---|---:|
| Colbert, 3 units, 663 MW | Not found | Jun 19 to Jul 5, 2023 | [Jul 25, 2023](https://www.power-eng.com/gas/turbines/new-gas-fired-units-added-at-tva-north-alabama-plant/) | 20 to 36 |
| Paradise, 3 units, 663 MW | Not found | Oct 10 to Nov 14, 2023 | [Dec 29, 2023](https://s205.q4cdn.com/318912997/files/doc_news/2024/04/1/041024-paradise.pdf) | 45 to 80 |
| Johnsonville, 10 units, 530 MW | [Six of ten received](https://www.gevernova.com/news/press-releases/ge-vernova-debuts-first-lm6000velox-package-aiming-improve-installation) in 2023, the rest expected that December. [All installed](https://s205.q4cdn.com/318912997/files/Johnsonville-Facility-Offering-Circular-Final.pdf#page=9) by October 2024 | Nov 20, 2024 to Mar 22, 2025 | [Nine on May 6, 2025 and Unit 26 on Aug 20](https://s205.q4cdn.com/318912997/files/doc_financials/2025/q4/0ad482d5-dee1-4cce-953e-32997eb607e8.pdf#page=67) | 45 to 269 |
| Cumberland, 2 turbines plus steam | [First turbine unloaded](https://mainstreetmediatn.com/articles/houstoncountyherald/the-new-tva-gas-plant-construction-is-progressing-as-they-change-from-coal-to-gas/) around November 2024 | May 29 and Jun 14, 2026 | None confirmed by Dec 24, 2026 | Over 209 and 193 |
| Allen, 6 units, 200 MW | Not found | None. EPA's date of Nov 15, 2025 passed 404 days before our cutoff | [Under construction](https://d18rn0p25nwr6d.cloudfront.net/CIK-0001376986/9b4ada88-d19c-4a85-abdc-06219b636865.pdf#page=72) | Not started |

**The first grid date is a proxy.** It comes from the "commercial operation date" in EPA's [facility files](https://api.epa.gov/easey/bulk-files/facility/facility-2026.csv). [EPA's rule](https://www.govinfo.gov/content/pkg/CFR-2010-title40-vol16/pdf/CFR-2010-title40-vol16-sec72-2.pdf#page=5) defines starting commercial operation as beginning to generate electricity for sale, "including the sale of test generation". We use the date only for units EPA marks as operating. It is consistent with other reports for 15 of those 18 units, usually to the quarter and not to the day. All ten Johnsonville dates fall in the quarters when [TVA says testing began](https://s205.q4cdn.com/318912997/files/doc_financials/2025/q4/0ad482d5-dee1-4cce-953e-32997eb607e8.pdf#page=67), and so do the three at Paradise. Both Cumberland turbines had [reached the grid](https://clarksvillenow.com/local/inside-tvas-cumberland-natural-gas-plant-as-construction-nears-completion-video/) by July 22. We found no separate check for Colbert. All three of its units share one service date, reported by a trade publication.

**A past date in that file does not prove a unit ran.** EPA still marks all six Allen units as "Future". TVA says the plant received its construction air permit in December 2025, a month after the listed date. Anyone reading the date column alone would count 200 MW that had not reached the grid.

Installed equipment was still far from service. In October 2024 every major part was in place at Johnsonville and the plant was 80 to 85 percent complete. Commercial service took seven more months for nine units and ten for the last.

## Promise against outcome

A [federal court opinion](https://www.govinfo.gov/content/pkg/USCOURTS-tnmd-3_22-cv-01054/pdf/USCOURTS-tnmd-3_22-cv-01054-1.pdf#page=7) of September 2024 recorded an expected December 2024 start for Johnsonville. The bond offering a few weeks later said April 2025. EIA's November 2024 list said July 2025. We score each calendar on the 13 months from December 2024 through December 2025.

The errors are modeled energy minus recorded or estimated output, so a negative number means the model was too low.

| Calendar for the ten units | Average date error | Modeled GWh | Error, EPA only (554 GWh) | Error, TVA unit as printed (554 GWh) | Error, unit read as GWh (648 GWh) |
|---|---:|---:|---:|---:|---:|
| Court record, December 2024 | 153 days | 571 | +17 | +17 | −77 |
| Bond offering, April 2025 | 17 days | 368 | −186 | −186 | −280 |
| EIA list, July 2025 | 67 days | 254 | −300 | −300 | −394 |
| EPA grid date plus 40 days | 77 days | 458 | −95 | −96 | −190 |
| Actual commercial dates | 0 days | 343 | −211 | −211 | −305 |

**Perfect service dates still gave a large energy error under every reading.** The calendar with the worst dates had the smallest energy error because its early start offset a low output rate. The grid-date rule did not clearly win either. Its 40 days is the median lag at Colbert and Paradise, so it leans on the unchecked Colbert dates. It also uses information that arrived up to six months after the promises.

The model runs each unit at 11.75% of its 53 MW summer rating, the first-year average at [nine other simple-cycle sites](../data-centers/ramp-output.md). TVA's plants ran harder. In the first 12 fully reported months, gross output was 13.8% of summer capability at Colbert, 36.1% at Paradise and 17.0% at Johnsonville. Single months ranged from 0.4% to 58.1%.

### Where the 648 GWh comes from

| Step | GWh |
|---|---:|
| EPA gross output, first value May 7, 2025 | 553.8 |
| Add TVA's test energy, printed as 99 "thousand kWh" and read as 99 million | +99.0 |
| Remove Unit 26 output already in EPA, July 23 to August 19, 2025 | −5.0 |
| **Estimate** | **647.8** |

Read as printed, the 99 thousand kWh is 0.099 GWh and the total stays at 553.9. **We think the printed unit is wrong.** TVA's filings do not say so.

| Quarter | TVA test energy, as printed | Independent figure, GWh |
|---|---:|---:|
| October to December 2024 | [8](https://d18rn0p25nwr6d.cloudfront.net/CIK-0001376986/2a61c40a-97a1-40b3-b547-e6ef7144ea7d.pdf#page=41) | −7, EIA |
| January to March 2025 | 51 | 56, EIA |
| April to June 2025 | [35](https://d18rn0p25nwr6d.cloudfront.net/CIK-0001376986/7715eb0a-5572-4c28-b490-4e064d14e0b1.html) | 46, EIA |
| July to September 2025 | 5 | 5.0, EPA |

The 51 and 5 are differences between TVA's cumulative totals of 8, [94](https://d18rn0p25nwr6d.cloudfront.net/CIK-0001376986/7715eb0a-5572-4c28-b490-4e064d14e0b1.html) and [99](https://s205.q4cdn.com/318912997/files/doc_financials/2025/q4/0ad482d5-dee1-4cce-953e-32997eb607e8.pdf#page=57).

- **EPA contradicts the printed unit.** Unit 26 alone recorded 4,992 MWh before its service date. That is 50 times the 99 MWh that all ten units would have made in the whole year.
- **EIA supports the larger scale but is a rough check.** Its plant total rose above the usual gap to EPA's other units by 95 to 117 GWh during testing. Using the highest or lowest single month as the baseline widens this to 74 to 185 GWh. The first quarter has the wrong sign. EIA is net and EPA is gross, and an older unit that also makes steam moves the baseline.
- **Revenue fits too.** TVA valued the test power at [$4 million](https://d18rn0p25nwr6d.cloudfront.net/CIK-0001376986/9b4ada88-d19c-4a85-abdc-06219b636865.pdf#page=96). That is about $40 per MWh with the larger unit and $40,000 with the printed one.

The estimate mixes EPA gross output with a TVA figure whose basis is not stated. It may include up to 8 GWh from late November 2024, just before the scoring window.

### Cumberland shows how a project list can go wrong

TVA planned to finish the 1,450 MW plant [by the end of 2026](https://d18rn0p25nwr6d.cloudfront.net/CIK-0001376986/9b4ada88-d19c-4a85-abdc-06219b636865.pdf#page=71), and testing began on three of its four generators that fiscal year. EIA's November 2026 list puts the first turbine in **December 2034**. The turbine had first reached the grid more than five months earlier. That entry is probably an error, and any schedule built from the list would drop the plant from this decade.

TVA prints Cumberland's test energy through September 30 as 272 thousand kWh. If that also means GWh, output averaged about 91 MW over the 125 days from the first grid date. As printed it would be 0.09 MW. A [DOE order](https://www.energy.gov/documents/202-26-55-order#page=2) puts the end of the test period in the plant's permit at November 27. That does not establish commercial service.

## Did the new units serve the new load?

We cannot assign them to it, and the totals point elsewhere. Net imports here are EIA's interchange with the sign reversed, so a plus means more power came in. Unit output is EPA gross.

| Change from a year earlier, TWh | Load | Net imports | All gas in the area | Colbert | Paradise | Johnsonville |
|---|---:|---:|---:|---:|---:|---:|
| July 2024 to June 2025 | +4.10 | +3.76 | +11.06 | unknown | unknown | unknown |
| July 2025 to June 2026 | +3.12 | −2.47 | −5.82 | −0.55 | −0.80 | unknown |

The first period is unknown for all three plants because EPA values are missing in at least one of the two years compared. Load rose in the second period while Colbert and Paradise ran less. TVA's own accounts point to nuclear plants as a likely reason, though we did not test the cause. Nuclear output fell 9.1 TWh in [fiscal 2025](https://s205.q4cdn.com/318912997/files/doc_financials/2025/q4/0ad482d5-dee1-4cce-953e-32997eb607e8.pdf#page=62) and rose 11.6 TWh in [fiscal 2026](https://d18rn0p25nwr6d.cloudfront.net/CIK-0001376986/9b4ada88-d19c-4a85-abdc-06219b636865.pdf#page=66). TVA's own gas and oil output changed by +3.6 and then −0.1 TWh. Purchased power went +5.3 and then −3.3 TWh. Total supply grew 4.8 and 4.3 TWh.

TVA names data processing and web hosting as one driver of sales growth, along with homes, small businesses and hotter weather. It gives no MWh for data centers in the filings we read. The load column covers all customers and is not adjusted for weather.

## Reporting gaps

- **EPA output starts late.** Values begin the week of commercial service for nine Johnsonville units, about six weeks after it at Paradise and four months after it at Colbert. Earlier days are blank. We keep them unknown.
- **EIA zeros can be wrong.** EIA shows zero gas output for the new Paradise units in February and March 2024. EPA shows 16.8 GWh. Over the next 30 months EIA net output is 98.2% of EPA gross.
- **Cumberland's test output is missing** from EPA through September 2026 and from EIA's plant file through October.

## What this can support

Use at least three separate inputs for a new plant, namely its first grid date, its commercial date and an output rate tied to how the system will run it. One utility, five projects and shared start dates give far fewer than 24 independent cases. A unit enters only once EPA lists a date for it, so plants cancelled earlier are absent. [Kingston](https://d18rn0p25nwr6d.cloudfront.net/CIK-0001376986/9b4ada88-d19c-4a85-abdc-06219b636865.pdf#page=72), expected by the end of 2028, is among the later projects outside the sample. We found no receipt date for each unit, no fuel contracts and no hourly reserve data.

**Next check.** Obtain TVA's hourly outage, reserve and fuel records for the same peak hours. Ask TVA to confirm the unit of its test energy.

## Which versions we used

- Capability is net summer MW from EIA's November 2026 list, and TVA reports the same 530 MW for Johnsonville. We apply it to every year.
- EPA dates come from the 2023 to 2026 facility files. No unit's date changed between them. Unit output comes from files downloaded on December 24, 2026.
- EIA hourly load uses the adjusted series and ends in June 2026. EIA-923 is final for 2023 to 2025 and preliminary for 2026.
- EIA's project lists are the November 2024, 2025 and 2026 editions.
- A promised month is scored at its midpoint and "by April" at month end.

The [hourly storage test](hours.md) keeps existing gross output fixed and asks how often four sizes of additional load would fit under a specified hourly limit.

## Rebuild and replay

```sh
# Public aggregates only
uv run --offline --locked python research/delivery-frontier/dd_grid.py
UV_NO_DEV=0 uv run --offline --locked python -m pytest -q research/delivery-frontier/test_dd_grid.py
# Verify the private extracts, documents and quoted passages
uv run --offline --locked python research/delivery-frontier/dd_grid.py --check .local/delivery-frontier/v1/grid
# Remake the 7 extracts from the 38 original files, about 40 seconds
uv run --offline --locked python research/delivery-frontier/dd_grid.py --build SOURCES --into NEW_DIR
```

To rebuild, download each file under `upstream` in the [register](grid-files.json) into one folder with the name shown there. The set is about 6 GB. The command checks every size and digest first, so a file the agency has since revised will stop it. The `recipes` entry says which originals feed each extract and how rows are chosen. We ran this rebuild on December 24, 2026. The four CSV files match a separate earlier extraction byte for byte. The three small JSON files were pinned from the rebuild itself. EPA hours start in Central Standard Time. EIA stamps the UTC end of each hour, so we subtract seven hours.

The register also pins the 14 documents. It lists one web-only source, a [TVA page](https://www.tva.com/the-powerhouse/stories/cumberland-charges-ahead-with-back-to-back-milestones_genproj_gas) giving May 29 as Cumberland's first grid date. The page refused our client and we saw its text only through a search index. No result depends on it. Ten title searches of the local paper library found nothing we used, and the register records the snapshots and queries.

[Results](grid.json) · [Unit and area aggregates](grid-inputs.json) · [Dates and figures read from filings](grid-filings.json) · [Source register](grid-files.json)
