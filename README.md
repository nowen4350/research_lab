# Research Lab

**Which missing observation would most improve a decision, and is it worth the cost of finding out?**

A radiologist has time to revisit ten films. A manufacturer can check one supplier before committing to a schedule. An agent has a budget to read five papers. In each case we want to predict, before seeing the answer, which check will change what happens next.

[Research studies](research/) · [Open questions](frontier/questions.md) · [Papers and proofs](frontier/knowledge-index.md) · [Lean library](proofs/) · [Data catalog](data/) · [Paper search](papers/)

## Pick up an investigation

| Goal | Where to start |
| --- | --- |
| Decide what to test next | See the [industrial research plan](frontier/industrial.md) or [results awaiting independent checks](research/#what-needs-an-independent-check). |
| Study who gains when software gets cheaper | Follow [a supplier's competing choices](research/advantage/offers.md), [three leverage thresholds](research/advantage/power.md) and [a test in approved watts](research/advantage/permits.md). |
| Check how often imports were replaced | See [five predictions about 10,388 tariff lines](research/reallocation/), [alternative origins](research/reallocation/alternatives.md) and [why value can rise while quantity falls](research/reallocation/values.md). |
| Test a US–China trade stop | Compare [replacement equipment by deadline](research/trade-stop/cooling.md), [economy-wide order rules](research/trade-stop/economy.md) and [observed adaptation during the Iran disruption](research/trade-stop/#how-did-the-world-adapt-to-the-iran-disruption). |
| Check whether a backup can deliver | [Sixteen tests](research/continuity/) cover winning suppliers, [critical materials](research/continuity/minerals.md), civil continuity and [effective capital](research/continuity/science.md). |
| Trace economic leverage | Start with [Defense supply records and cooling](research/leverage/) or compare [Taiwan forecasts](research/leverage/taiwan.md) and [model releases](research/leverage/roster.md). |
| Compare two economies | Separate [production, payments and ownership](research/constraint-tests/) and check where a change of calendar or reporting boundary reverses the result. |
| Test whether software reached users | Compare [five clear leads in reported completions](research/remedy-time/) with [what could have been done after filing](research/remedy-time/#how-much-changed-after-filing). Recheck the [six comparisons in Lean](proofs/CheckRemedy.lean). |
| Trace a number | Follow the [six-turbine shortfall](research/delivery-frontier/hours.md) to its assumptions with `just knowledge why claim:delivery-hours-shortfall --kind assumption`. |
| Revisit a premise | Run `just knowledge impact assumption:delivery-hours-limits --kind claim` to find the estimates that rely on simultaneous turbine output. [How to review the results](frontier/knowledge.md) |
| Recover the lab | [Rebuild the graph and check the saved evidence](releases/#check-a-restored-archive). [Private notebook history](frontier/#keep-personal-work-separate) needs its own backup. |

## Try a decision

A shipment is late. You can check tracking, call the supplier, or act immediately. Which do you do first?

Run this from the repository root with Python 3.12–3.14. The example uses the standard library and [three invented shipment scenarios](data/supply-chain/).

```sh
python3 research/value-of-information supply --trace
```

| Checks allowed | Best first move | Expected cost of checks | Expected net utility |
|---:|---|---:|---:|
| 0 | Wait | 0.00 | 0.00 |
| 1 | Call the supplier | 1.00 | 1.00 |
| 2 | Check tracking | 0.90 | 3.10 |

**Permission to ask two questions makes the investigation cheaper.** Tracking costs 0.50. In 60% of scenarios the scan is current and you can stop. In the remaining 40% you spend 1.00 on a call. That gives an expected cost of 0.50 + 0.40 × 1.00 = 0.90.

[Compare exact planning, one-step lookahead and reinforcement learning](research/value-of-information/) or [work through the decision by hand](concepts/when-to-ask.md).

## What happens in larger systems?

A faster step can move work into somebody else's queue. The lab connects small models, proves what follows from their assumptions, then tests predictions against observations. The difference between these kinds of evidence matters.

**Who benefits from cheaper software?** Start with [which plant can finish more units](research/productive-capacity/capital.md). Then [follow the payment](research/productive-capacity/income.md) at unchanged output. [Chinese and US exports](research/export-entry/breadth.md) illustrate how much remains unknown about usable capacity.

| Question | What we learned | Evidence |
|---|---|---|
| [Can a data center run on a year’s worth of wind and solar?](research/data-centers/hourly.md) | Even with four hours of storage, a constant load needed 9.4–9.5% of its energy from backup when wind and solar matched annual consumption. | Hourly simulation with three years of US generation data |
| [Does cheaper coding deliver more working systems?](research/productive-capacity/worlds.md) | Free coding produced 40 additional configurations. A four-day parts outage held installations to 112 with or without free coding. | Ten-day simulation |
| [When can automation help one team and hurt the organization?](proofs/#incentives-across-teams) | The team saves more than the fee, but less than the fee plus the work shifted downstream. | Lean proof under explicit cost assumptions |
| [Can similar purchases tell us where work will happen?](research/procurement-locality/transfer.md) | Pooling helped on sparse groups. The advantage over a global forecast nearly disappeared after excluding one large recipient. | Retrospective test on 364 awards |
| [Which chest X-rays deserve a second look?](research/second-read/) | Selecting for disagreement and selecting for uncertainty led to only 72 shared choices in 350 rereads. The preferred rule depended on how errors were scored. | Replay of 35 readers |
| [What can two scans tell us about growth?](research/growth-feasibility/) | Two populations with the same mean and variance gave different probabilities of unusually fast growth from the same measurements. | Synthetic measurement model |

These studies grew out of a question about [earlier warnings of cancer recurrence](research/early-warning/). Finding a recurrence earlier can increase measured survival from detection even if the date of death stays the same. What evidence would show that the warning actually helped? The clinical studies here are research exercises. They offer no patient-specific guidance.

## Choose a question

The [research frontier](frontier/questions.md) records open questions, dependencies, evidence and results. Create a [private SQLite notebook](frontier/) and ask which investigations could advance a goal.

```sh
python3 frontier init
python3 frontier next --goal lab.challenge
python3 frontier next --goal worlds.ensemble
python3 frontier next --goal worlds.capital
python3 frontier show worlds.transfer
```

Follow the [working guide](AGENTS.md) to add a study. For a held-out test, record the protocol and commit a digest of predictions before scoring. Report failures, missing observations and what could change the conclusion. The [study index](research/) lists replay commands and [results that need independent checks](research/#what-needs-an-independent-check).

## How the pieces fit

- **Evidence.** [Search PubMed and arXiv](papers/), [connect papers](frontier/#connect-papers), or [trace grants to publications](research/grant-traces/).
- **Data.** The [warehouse](data/) keeps compressed inputs in private storage. [Versioned DuckDB datasets](data/marts/) and read-only views let studies reuse the same observations. Git holds code, source versions, synthetic examples and reviewed findings.
- **Models.** [Decision theory](concepts/) gives a way to compare actions. [Simulations](research/productive-capacity/) explore bottlenecks. [Lean](proofs/) checks mathematical claims and exposes the assumptions a study still needs to justify.

## Check the lab

| Command | What it checks | Requirements |
|---|---|---|
| `just verify-public` | Public questions, paper links, simulations and published counts | Python and just, no downloads |
| `just verify-proofs` | Shared Lean results and their study applications | [Lean, Lake and Mathlib setup](proofs/#run-the-checks) |
| `just verify-knowledge` | Rebuild the public graph and test dependency tracking | Git checkout and packages cached by `uv sync --locked` |
| `just releases` | Check the commands and list inputs for every release | Full Git clone and just |
| `just verify-archive` | Hash each distinct saved input in one [archive](releases/#check-a-restored-archive) | Private copies of the files named by the release manifests |
| `just qa` | Documentation, formatting, lint, Python tests and the SQL launcher | [uv](https://docs.astral.sh/uv/), just, ShellCheck and 5 GiB free for the warehouse checks |

See [named releases](releases/) to reproduce an older result. The full warehouse stays private. Public checks use synthetic inputs or published summaries.

<details>
<summary>Two more experiments you can run locally</summary>

### Try a research program

Check a citation against invented records. Change 2022 to 2023 to see the claim fail. [How the language works](research/agent-language/).

```sh
python3 research/agent-language demo --claim 'In biliary, paper 201 cited both 11 and 12 in 2022.'
```

### Try the PubMed pipeline

On Linux, install the locked dependencies and build a temporary DuckDB database from invented XML. The [PubMed demo](data/pubmed/) applies a revision and deletion, counts citations and flags a mismatched p-value.

```sh
uv sync --locked
(cd data/pubmed && uv run --locked python -m warehouse.demo)
```

</details>
