# What goes into the same software change with and without AI?

**We bound developer time per passing logging change at 113.68–120.32 minutes without AI versus 95.59–102.08 with AI assigned.** This uses Google's overall mean for all 96 starters and charges the three unfinished attempts to their own groups. Counting the measured window as labor assumes one occupied developer throughout. Use this pair for creation only. The trial measured neither release acceptance nor operation.

## Count every attempt

[Paradis et al., pp. 3–5](https://arxiv.org/pdf/2410.12944#page=4) randomized Google engineers in 2024. Each started from the same ten files and had to add a logging service, update build, data and test files, and pass all tests. Engineers could edit tests. The clock ran from workspace creation to last IDE interaction, including search, debugging and any retries inside that window. Instructions called for enabling or disabling code completion, Smart Paste and natural language to code. Actual use and call counts by pass are unknown.

| Logging service | Without AI | With AI assigned |
|---|---:|---:|
| Passes / starters | 46 / 48 | 47 / 48 |
| Mean minutes among finishers | 114 | 96 |
| Minutes per pass charging all attempts within the observed range | 113.68–126.29 | 95.59–102.27 |
| Minutes per pass also requiring the overall mean | 113.68–120.32 | 95.59–102.08 |

The [earlier comparison](../productive-capacity/scarce180.md#what-reached-users) stopped at finishers. [Section VI, pp. 7–8](https://arxiv.org/pdf/2410.12944#page=7) gives the full range of 4.4–271.1 minutes. For each arm multiply its pass count by its finisher mean and add one time in that range per nonpass. Divide by passes. Allow ±0.5 minute on whole means and ±0.05 on tenths. The last line also requires the two arm totals to sum to 96 × (104.4 ± 0.05), reading the mean as covering all starters.

**The resulting saving is 11.61–24.72 minutes per pass.** The bounds cover allocation and rounding in this sample. The adjusted 95% interval for the log-time coefficient spans zero in [Table III, model 2](https://arxiv.org/pdf/2410.12944#page=8). The printed log means also run opposite the prose. We use the stated arithmetic means and counts.

**Would a reviewer accept the work?** Suppose all 46 control passes survive blind review. Keep all recorded time, exclude reviewer time and allow no repairs. Divide each arm's total by the number surviving. In the last row, AI still saves time if at least **43 of 47** survive. It costs more time per accepted change if **1–37** survive. In between, either ranking fits. Separately, if every pass survives, an extra 25 minutes of review or repair per AI pass erases even the largest saving. Neither scenario was observed.

## Hold the tests fixed

[Peng et al., pp. 3–5](https://arxiv.org/pdf/2302.06590#page=3) randomized 95 freelancers in 2022. Each JavaScript HTTP server had to pass 12 visible, locked tests. Elapsed minutes from repository creation through the first pass, including retries, averaged **160.89 → 71.17** among finishers. We count those completing both task and survey as passes, giving 35/50 and 35/45. Telemetry confirmed suggestion acceptance for 40 of 45 assigned Copilot. At most five passers could fall outside those 40, so **30–35 of 35** passers accepted a suggestion. Usage volume and identities of those passers are unknown.

The 25 other assignments have no reported mean duration. Charging zero to the 15 control nonpasses, an average **314.02 minutes** on the other ten erases the advantage at the printed means. This is a sensitivity test. Neither arm has a finite upper bound from the finisher means alone.

## Counterexample in active minutes

We rematched [METR's early 2025 issues](https://github.com/METR/Measuring-Early-2025-AI-on-Exp-OSS-Devs/tree/7ff2d7670235f531dff77eff58355bd77392f396) with the [continuity study's](../continuity/software.md) [loader](../continuity/coding.py). Of 246 completed issues, 230 had revision entries. Group them by developer and exact estimate of unaided minutes made before randomization. Keep groups with both assignments. This leaves 60 and 71 issues in 38 groups across 12 developers. Weight each arm mean by the smaller arm count in its group, giving each side 5,885 forecast minutes.

Per **60 forecast minutes** of completed work, self-reported author minutes rose from **56.20 to 58.21**. Initial work was 51.06 → 51.72 and revisions 5.14 → 6.49. Omitting one developer at a time gives differences from −1.53 to +9.00. Eleven of twelve remain slower. This proxy matches expected effort only. It cannot establish identical changes or merges.

[Becker et al., pp. 25–26](https://metr.org/Early_2025_AI_Experienced_OS_Devs_Study-paper.pdf#page=25) found AI use in 3 of 54 labeled control recordings. They report dropped issues and 27 unreviewed issues. The file lacks individual usage and merge flags. A [zero revision entry](https://metr.org/Early_2025_AI_Experienced_OS_Devs_Study-paper.pdf#page=40) can mean no review. Keep reviewer labor and queue time separate. The next test needs locked checks, blind acceptance, active time for every contributor and a common defect follow-up on all assignments.

## Replay

Exploratory, selected after reading the studies. [Searches and five sources](taskinputs-files.json) give the arXiv snapshot, filters, locators, hashes and coverage. [Results](taskinputs.json) use those filenames as source keys. Arm pairs run without then with access. Bounds run low to high. Keep the three settings separate. [Dependencies](../../frontier/lineage/taskinputs.json).

Run the [calculation](taskinputs.py) from Git first. The last command checks five objects in `.local/taskinputs/v1/`, verifies passages, reads the numeric PDF results and rebuilds the matches. The two counts written in words in Peng are transcribed and checked against the text.

```sh
export UV_OFFLINE=1 PYTHONPATH=.
uv run --locked --offline python research/production-graph/taskinputs.py
uv run --locked --offline python -m pytest -q research/production-graph/test_taskinputs.py
uv run --locked --offline python research/production-graph/taskinputs.py --root .local
```

[Release workpaths-v1](../../releases/workpaths-v1.json) pins the code and inputs. Run `just replay workpaths-v1 taskinputs`, `just replay workpaths-v1 workpaths-data` and `just replay workpaths-v1 knowledge`.
