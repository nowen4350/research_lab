# Research

[Open questions and results](../frontier/questions.md) · [How we would evaluate an investigation](../concepts/frontier.md)

| Question | Experiment | Inputs |
| --- | --- | --- |
| Which departures deserve a live update? | In [transit](transit/), checking the closest calls beat choosing by predicted savings. The latter beat random overall but won in only two destinations. | Eight unseen destinations, 6,856 scheduled flights in a later month |
| With seven checks, which results deserve another look? | In [replication forecasts](replication/), a rule based on predicted value beat choosing the most uncertain questions but trailed random selection and stopping. | 28 comparisons from Many Labs 2, hypothetical reading costs |
| How much can a tiny machine tell us? | [Micromachines](micromachines/) separates tracking from delivery in the bile duct. A [timing example](micromachines/measurement.md) shows how selective recording creates apparent motion. | Six linked studies and an exact three-state model |
| Which detail is worth a reading slot? | [Clinical search](question-search/) compares a summary, the question being asked, citations and a working diagnosis. [Try the same search on new cases](question-search/transfer.md) or [plan the review](question-search/review.md). | Local PubMed, 60 NIST topics and a separate 30-case test |
| When does an earlier warning help? | [Early warning](early-warning/) compares clinical endpoints, checks cohort overlap in Lean and Prolog, and prices a second observation in an invented logistics example. | Published aggregate counts, ClinicalTrials.gov, PubMed, simulated shipments |
| Can an agent check a claim that two papers are connected? | [A language for research agents](agent-language/) replays searches from two dates and tests which claims survive a wider search. | PubMed, Crossref, synthetic examples |
| Which paper, case detail or full-text passage is worth reading next? | [Evidence frontier](evidence-frontier/) compares search strategies, trial relationships, Bayesian borrowing and forecasts. | PubMed, ClinicalTrials.gov, NIST Precision Medicine, Evidence Inference 2.0 |
| When should an investigator pay to learn more? | [Value of information](value-of-information/) compares exact, greedy, and learned policies. | Three synthetic investigations, including [supply chain](../data/supply-chain/) |
| Which results deserve a closer read? | [Statistical checks](statistical-checks/) looks for adjacent estimates, intervals, and p-values to verify. | Local [PubMed](../data/pubmed/) database |
| How does the choice of search terms change a literature sample? | [Cholangiocarcinoma](cholangiocarcinoma/) separates direct terms from broader biliary terms. [Trace a shared estimate](cholangiocarcinoma/shared-data.md) through five papers. | Topic database, 11 reviewed reports and a published table |

The literature searches produce candidates. The planner needs an explicit model of the possible answers, their costs, and what a decision is worth. [Connecting those steps](../concepts/evidence-selection.md) is an open research question.

Default to a compact research record. Start with the [local paper search](../papers/), record [directed paper links](../frontier/#connect-papers) in SQLite and export reviewed JSON for Git. Build a screen only when requested. Keep patient details and raw text private.

For a new study, record the question, the data version or synthetic assumptions, a command that reproduces the analysis, and how you would check the result. Put shared inputs under [data](../data/) and reusable reasoning under [concepts](../concepts/).
