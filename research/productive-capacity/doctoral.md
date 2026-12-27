# Which PhDs become more valuable when software is nearly free?

**A scarce research facility can make the facility owner wealthy while leaving the next graduate interchangeable.** The useful question for the student is whether several years in this particular program will change what other people trust them to do, what they can deliver and what access they can keep after leaving. A paid job might teach the same skills sooner.

For the lab, a useful first test is to give everyone perfect software, including integration. Double the number of workers trained by a program. What additional result can the organization now deliver? If nobody can get another hour on the instrument, the immediate answer could be zero. An expert who changes which experiment runs first or spots a misleading measurement could still raise the number of useful results per instrument hour.

## Which work might stay scarce?

These are hypotheses about tasks. The occupation data below test the credential part separately.

| When routine work becomes cheap | What to look for in a graduate | What would weaken the case |
|---|---|---|
| Many designs and simulations for one factory | Higher accepted yield, faster diagnosis and fewer failed qualification runs on unfamiliar lines | A new hire using standard tools reaches the same accepted yield after a short apprenticeship |
| Many plausible research ideas | Ability to select a decisive test and detect when the measurement or underlying assumption fails | Automated evaluation predicts results on new equipment or new populations without expert correction |
| Many complete legal, statistical or engineering drafts | Judgment under conflicting evidence, access to protected data, responsibility for a decision a client will accept | Responsibility stays with the firm, or a license and work experience suffice |
| Many competent implementations of an algorithm | New methods, evaluation against strategic behavior or savings on a genuinely scarce compute budget | Users can specify the test in advance, verify outputs cheaply and reproduce the improvement themselves |

[The grid case](queue_entry.md) shows why a perfect technical submission and usable access are different. [The claims case](intake.md) shows how scale can absorb labor savings. [The market model](../capital-worlds/incidence.md) explains why control over the remaining bottleneck matters for pay. None identifies the return to a degree.

## The first jobs differ even within technical fields

The US [2025 Survey of Earned Doctorates](https://ncses.nsf.gov/surveys/earned-doctorates/2025) counted 59,015 research doctorate recipients. Of 52,607 reporting postgraduation status, 67.2% indicated a definite employment or training commitment. The last two columns below instead use those with definite **US** plans who reported the type of plan. The time measure covers completers in the field.

| Field | Median years from doctoral program start | US plans with type | Non-postdoc industry or business | Postdoc, all sectors |
|---|---:|---:|---:|---:|
| Computer and information sciences | 5.6 | 2,008 | 54.1% | 21.3% |
| Engineering | 5.3 | 6,239 | 47.5% | 36.4% |
| Mathematics and statistics | 5.6 | 1,154 | 30.2% | 41.5% |
| Physical sciences | 5.8 | 2,780 | 30.7% | 56.8% |

Sources are NCSES [table 1-12](https://ncses.nsf.gov/pubs/nsf26326/assets/data-tables/tables/nsf26326-tab001-012.pdf), [table 2-1](https://ncses.nsf.gov/pubs/nsf26326/assets/data-tables/tables/nsf26326-tab002-001.pdf) and [table 2-6](https://ncses.nsf.gov/pubs/nsf26326/assets/data-tables/tables/nsf26326-tab002-006.pdf). Other jobs include academic, government and nonprofit work.

**Computing’s industry share fell while its implied count rose.** From 2023 to 2025, the share fell from 56.8% to 54.1%. The reporting group grew from 1,714 to 2,008. Keeping every integer consistent with rounding to a tenth of a percentage point yields **973–974 → 1,086–1,087** industry commitments. The middle year had a lower share than either endpoint.

**In physical sciences the postdoc share jumped while its implied count barely moved.** The share rose from 46.5% to 56.8% on a smaller reporting base of 3,360 then 2,780. That means **1,561–1,564 → 1,578–1,580** postdoc commitments. Industry commitments fell from **1,427–1,429 to 853–854**. These changes concern plans at the survey date. They cannot establish an AI effect, the number of jobs open, eventual employment or the premium over an alternative career.

## Is the doctorate necessary?

[O*NET 31.1](https://www.onetcenter.org/dictionary/31.1/csv/education.html) asks about the education required for an occupation. Add categories 11 and 12, doctoral degree or postdoctoral training. Keep first professional degrees separate. These are weighted responses or occupational expert assessments, not vacancy counts or the degrees actually held.

| Occupation | Doctoral or postdoctoral requirement | Respondents | Rating date |
|---|---:|---:|---|
| Physicists | 88.10% | 18 incumbents | August 2020 |
| Computer and information research scientists | 32.92% | 16 incumbents | August 2019 |
| Materials scientists | 19.05% | 21 experts | August 2024 |
| Software developers | 0.00% | 22 incumbents | August 2025 |

These small samples span several years. Zero in 22 does not rule out specialized research jobs. The [BLS physics profile](https://www.bls.gov/ooh/life-physical-and-social-science/physicists-and-astronomers.htm) distinguishes research and academic jobs from some federal entry positions. [Computing research](https://www.bls.gov/ooh/computer-and-information-technology/computer-and-information-research-scientists.htm) typically calls for at least a master’s. [Materials science](https://www.bls.gov/ooh/life-physical-and-social-science/chemists-and-materials-scientists.htm) has bachelor-level entry and roles requiring further training. A real equipment bottleneck is compatible with several routes into the work.

Do not match these occupations one-for-one to the fields above. One graduate can move into several occupations. No table here observes the same applicant taking a job instead of enrolling.

## How long must the advantage last?

Compare doctoral training with a paid job that also teaches the person to use AI. Normalize that outside income to one per year. Assume a funded student forgoes half a unit each year for six years, accounting for the stipend and costs. Over the next 15 years assume a 75% chance of obtaining the benefit and otherwise the same income as the alternative. Discount real differences at 3% annually, with payments at year end. These are illustrative choices, independent of the job shares above.

For discount factor v, duration T, annual shortfall g, chance q and retained fraction r of the initial advantage each year, the first-year premium that breaks even is

    g × sum(v^t for t = 1…T) / [q × sum(r^j v^(T+1+j) for j = 0…14)].

- At full retention the premium must be **36.1%** of the alternative income each year conditional on success.
- If the advantage shrinks 20% each year, it must start at **101.5%**. A technique that everyone can soon use is hard to justify on earnings alone.
- Halving the income shortfall lowers the constant premium needed to **18.1%**. Guaranteed access to the benefit with the original shortfall requires **27.1%**.

The advantage is incremental over an evolving alternative. The calculation leaves out personal satisfaction, social spillovers, taxes, wage growth, uncertainty in time to finish, and costs of noncompletion beyond the simplified access probability. It holds the opportunity cost constant even if AI also changes the competing job. A program can teach valuable skills and still lose this comparison.

## How to judge a program

Ask for outcomes by entering cohort and adviser. Include departures, time to degree, stipends, access to equipment and data, who led high-stakes decisions and what graduates can still do after access to the university ends. Compare with similarly qualified applicants who took relevant jobs, ideally around a funding cutoff. Match initial ability and existing access. Track whether graduates still outperform on unfamiliar tasks after both groups receive the same tools.

My strongest candidate for a weak program is one where almost all progress is measured in easily reproduced artifacts and the best available job teaches the same work. My strongest candidate for a valuable one pairs hard-to-obtain access today with judgment that travels to other settings. Both claims would weaken if comparable entrants had the same later access, outcomes and earnings.

## Replay

Exploratory on 27 December 2026. We deliberately selected contrasting occupations and fields after looking at the sources. [The public comparison](doctoral.json) includes nine occupations and 17 field rows including aggregates. Run `just verify-doctoral` for the [arithmetic](doctoral.py) and [tests](test_doctoral.py). Run `just verify-doctoral-data .local` for [four archived inputs](doctoral-files.json) under `.local/doctoral/v1/`. [Dependencies](../../frontier/lineage/doctoral.json).

Local abstract searches, both sources, all years, newest first, limit four, used PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`. The queries `"doctoral training" "artificial intelligence"`, `"generative AI" "doctoral students"`, `"labor demand" "scientists" AI` and `"automating" "research" "scientists" productivity` returned 10, 6, 0 and 2 results. [Gago, Di Tella and Shi](https://pubmed.ncbi.nlm.nih.gov/43053791/), abstract only, discuss formulating questions and assumptions. It is a perspective, with no payoff estimate used here.

[Release doctoral-v1](../../releases/doctoral-v1.json) pins this calculation. Run `just replay doctoral-v1 doctoral`, `just replay doctoral-v1 doctoral-data` and `just replay doctoral-v1 knowledge` with the pinned environment and inputs.
