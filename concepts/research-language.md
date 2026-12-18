# What could a language for research agents check?

> Find a connection between old papers that nobody has noticed.

How would we ever check that last clause? A search can tell us what it saw. “Nobody has noticed” also quantifies over other databases, conversations, private work and people's thoughts.

A useful language would expose that ambiguity **before** spending time on the search. For example, one researcher might want a pair of papers never cited together in a particular index. A second might want a connection that would change an engineering decision. A third might want a new explanation that predicts a measurement. They need different experiments.

## What comes after ownership checking?

Try [the same claim with and without the word “could”](../research/agent-language/cohorts.md). The treatment of a missing premise changes whether the checker can endorse the sentence.

A programmer can ask whether a reference still points to live storage. A researcher can ask whether a statement still has the evidence it needs after a program transforms, combines or drops records. The common idea is to make an important relationship explicit and let a checker follow it through the computation.

For example, **may I count this evidence twice?** A [2022 systematic review](https://www.frontiersin.org/journals/transplantation/articles/10.3389/frtra.2022.879056/full) excluded four cases because the authors could not rule out overlap with an earlier report. Different publications can describe some of the same people.

Try a separate [invented example](../research/agent-language/overlap.plan). Three reports each count 10 people. Each pair shares four, including anyone who appears in all three. How many different people are there?

| Two populations consistent with those six facts | Only in each individual report | Only in each pair | In all three | Distinct people |
| --- | ---: | ---: | ---: | ---: |
| The three groups of four are different | 2 | 4 | 0 | 18 |
| The same four appear in every report | 6 | 0 | 4 | 22 |

By inclusion and exclusion the answer is `30 − 12 + t`, where `t` is the number in all three. A program can reject 30 as impossible, reject 20 as unproven, and identify the one missing count that would settle it. If `t = 2`, it can certify 20. More searching for the three pairwise counts adds nothing. This is a small example of a hidden system with several explanations and a **specific next observation**.

## English as a programming language

I would give agents freedom to suggest explanations, but require a small executable program for a claim another investigator should be able to reproduce. Here is one that [runs in this repository](../research/agent-language/).

```text
Use biliary papers through 2020.
Consider papers since 2011 with at least 3 citations each.
Exclude direct links and earlier joint citations.
Rank by titles and neighbors.
Keep 20 pairs.
Check joint citations from 2021 through 2025.
Report observed links.
```

The parser turns the first five sentences into a search. The next two authorize a comparison with later records. The search sees the publication years up to its cutoff. The checker can reject a future ranking signal, an overlapping interval, or a report of discovery. At run time it can check a sentence against both PMIDs on a named source's reference list. That still leaves the human question of whether the screen captured the intended disease.

The prototype accepts **controlled English**. It has no general English interpreter. Writing the wrong valid program remains easy. A useful agent would show two precise readings of an ambiguous request and the smallest example on which their answers differ.

## A rule for changing representations

When a paper becomes a row, a row becomes an edge, and several edges become a hypothesis, keep the source and record what each transformation loses.

| Statement | What must travel with it | If the inputs change |
| --- | --- | --- |
| A paper cited two others | Source ID, both target IDs, date, index version | Adding unrelated records preserves the witness. A correction to the source calls for rechecking it. |
| No joint citation was seen | Exact search, years, index version, missing-data rules | A larger search needs a new check. |
| Two studies support the same conclusion | Passages, comparison, outcome, units, population, time and study identity | An older cohort reported again may add no independent evidence. |
| A new measurement would distinguish two explanations | Competing predictions, uncertainty, observation process and cost | Revise the choice when the predictions, access or decision changes. |

The citation experiment implements the first two rows. For a fixed pair and unchanged records, let `W(S)` be the papers in search `S` that cite both. If `S ⊆ T`, then `W(S) ⊆ W(T)`. A witness in the smaller search survives expansion. An empty result can change. Rankings can also change when new competitors arrive. This is why the [replay](../research/agent-language/scope.json) holds the selected pairs fixed during the audit.

## What can papers tell us about a hidden system?

A biological process produces measurements. Study design determines which measurements get taken. People choose what to report. Publishers, indexers and the search determine which records we can observe. [A comparison of study protocols with published reports](https://pubmed.ncbi.nlm.nih.gov/15161896/) found differences even before the indexing step.

Consider a simpler system where the hidden event `J` is an actual joint citation and `O` means we observed one. Assuming every observed citation is real gives us

`P(O) = P(J) × P(O given J)`.

Observing 12% is consistent with 12% joint citation and perfect detection, or 40% joint citation and 30% detection. More computation on that same fraction cannot distinguish the explanations. A second source or a manual audit of a random sample of misses could help. Two databases can inherit the same omission from one publisher. Their agreement alone does not establish independence.

For a scientific question, specify two mechanisms that explain the existing records but disagree about an observable outcome. Keep the proposed measurement out of the search. Write down in advance what would count against each model. A hierarchical Bayesian model could estimate variation across settings, constraints could rule out infeasible checks, and [value of information](when-to-ask.md) could rank the rest by the decisions they might change. A result can be surprising yet worth little to someone whose best action stays the same.

## Where the ideas already exist

| Precedent | What to borrow |
| --- | --- |
| Fifth-generation languages (5GLs), [constraint logic programming](https://apice.unibo.it/bin/view/Publication/ClpPopl87) and [Japan's KL1 project](https://www.airc.aist.go.jp/aitec-icot/ICOT/Museum/IFS/abst/078.html) | Give a solver goals and constraints. KL1 is a concrete historical example of concurrent logic programming. English syntax is a separate design choice. |
| [Attempto Controlled English](https://attempto.ifi.uzh.ch/site/pubs/papers/reasoningweb2008_fuchs.pdf) and [LMQL, PLDI 2023](https://pldi23.sigplan.org/details/pldi-2023-pldi/81/Prompting-Is-Programming-A-Query-Language-for-Large-Language-Models) | Give a subset of English a formal reading, or constrain a model while it generates an answer. |
| [Workato agent skills](https://docs.workato.com/en/agentic/skills) and [confirmation settings](https://docs.workato.com/en/agentic/skills/user-confirmation) | An integration platform can expose a limited set of workflows and require a person's approval for a particular action. |
| [LLM Compiler, ACM SIGPLAN CC 2025](https://sigplan.org/OpenTOC/cc25.html) and [CoV, IEEE/ACM CGO 2026](https://corelab.or.kr/Pubs/cgo26_cov.pdf) | A learned model can propose optimizations. CoV checks transformations with static analysis, [Alive2](https://pldi21.sigplan.org/details/pldi-2021-papers/5/Alive2-Bounded-Translation-Validation-for-LLVM) and runtime checks. Test the proposal independently. |
| [Database provenance](https://www.cs.ucdavis.edu/~green/papers/pods07.pdf), [SciTrue](https://aclanthology.org/2026.eacl-demo.27/) and [Lara](https://arxiv.org/abs/2609.25421) | Trace derived rows to inputs, relate claims to sources, and track assumptions and objections. Lara is a particularly close 2026 preprint. Its formal checks concern the support encoded in an argument. |
| [Swanson, 1986](https://doi.org/10.1086/601720), [a history of literature-based discovery](https://pmc.ncbi.nlm.nih.gov/articles/PMC5771422/) and [Tshitoyan et al., 2019](https://www.nature.com/articles/s41586-019-1335-8) | Disconnected literatures can contain pieces of an argument. In materials science, patterns in older abstracts helped identify candidates that later received attention. |

## A test for the language itself

Give the same agent the same records, tasks, tools and budget in three conditions. Compare ordinary prompts, a structured form and controlled English with identical checks to the form. Include a record with the wrong date, a duplicated study, a missing reference list and a larger corpus that overturns an apparent absence. Have people specify the intended meaning before they see the results.

Measure how often the plan matches that intent, how many unsupported conclusions escape, how many useful answers are rejected, and how many independently verified leads survive per reviewer hour. Use fresh tasks and separate related reports across splits. Keep a simple popularity ranking in the comparison. The [first experiment](../research/agent-language/) measures the search and its checks. Whether this language helps people or agents do better research is still open.
