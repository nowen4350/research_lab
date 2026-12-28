# Which clock does a better information system change?

A Russian message entered the US end of the hotline at 7:59 a.m. on June 5, 1967. The initial reading was ready at 8:05. President Johnson received the message at 8:15 and approved a substantive reply at 8:47. The US sent it at 8:57. The final English translation arrived at **10:08**, over an hour after dispatch. See the notes on [Kosygin’s message](https://history.state.gov/historicaldocuments/frus1964-68v19/d156) and [Johnson’s reply](https://history.state.gov/historicaldocuments/frus1964-68v19/d159).

A simulation that requires a final document before a decision would invent over an hour of delay in this one exchange. It would then credit instant translation with removing a constraint that had already been bypassed.

## Replaying the first wartime hotline exchanges

I took all 114 numbered records in [chapter II of Foreign Relations of the United States, volume XIX](https://history.state.gov/historicaldocuments/frus1964-68v19/ch2), June 5–10, 1967. The code finds twenty messages with terminal times in Johnson Library source notes. Nine are incoming. All nine have a US terminal receipt, an initial sight translation and presidential receipt. Six give the final translation time. The other three all fall on June 10.

The clock uses the paired times in each note as a common timeline. Place names in datelines identify senders. Treating Moscow and Washington datelines as separate local clocks would destroy the recorded sequence. The dispatch times below are the sender's terminal times. They differ from presidential approval, receipt by the other government, and the time a leader understood the message.

I read the messages to assign the following candidate replies by subject. Each duration is in minutes. The last column is measured from the Soviet transmission to the US transmission.

| June | Incoming → US reply | Transit | To first translation | To president from translation | To approval from president | To dispatch from approval | Total |
|---:|---|---:|---:|---:|---:|---:|---:|
| 5 | [156](https://history.state.gov/historicaldocuments/frus1964-68v19/d156) → [159](https://history.state.gov/historicaldocuments/frus1964-68v19/d159) | 12 | 6 | 10 | 32 | 10 | 70 |
| 6 | [173](https://history.state.gov/historicaldocuments/frus1964-68v19/d173) → [175](https://history.state.gov/historicaldocuments/frus1964-68v19/d175) | 9 | 7 | 0 | 253 | 18 | 287 |
| 6 | [182](https://history.state.gov/historicaldocuments/frus1964-68v19/d182) → [183](https://history.state.gov/historicaldocuments/frus1964-68v19/d183) | 3 | 2 | 3 | 90 | 38 | 136 |
| 7 | [188](https://history.state.gov/historicaldocuments/frus1964-68v19/d188) → [193](https://history.state.gov/historicaldocuments/frus1964-68v19/d193) | 5 | 6 | 5 | 146 | 18 | 180 |
| 8 | [209](https://history.state.gov/historicaldocuments/frus1964-68v19/d209) → [213](https://history.state.gov/historicaldocuments/frus1964-68v19/d213) | 27 | 13 | 3 | 64 | 26 | 133 |
| 8 | [216](https://history.state.gov/historicaldocuments/frus1964-68v19/d216) → [220](https://history.state.gov/historicaldocuments/frus1964-68v19/d220) | 3 | 2 | 5 | 186 | 22 | 218 |
| 10 | [243](https://history.state.gov/historicaldocuments/frus1964-68v19/d243) → [246](https://history.state.gov/historicaldocuments/frus1964-68v19/d246) | 4 | 8 | 5 | 25 | 9 | 51 |
| 10 | [247](https://history.state.gov/historicaldocuments/frus1964-68v19/d247) → [252](https://history.state.gov/historicaldocuments/frus1964-68v19/d252) | 8 | 8 | 5 | 45 | 8 | 74 |
| 10 | [254](https://history.state.gov/historicaldocuments/frus1964-68v19/d254) → [255](https://history.state.gov/historicaldocuments/frus1964-68v19/d255) | 3 | 6 | 3 | 11 | 4 | 27 |
| Median | | 5 | 6 | 5 | 64 | 18 | 133 |

The middle row of each sorted column can come from a different exchange. The median Soviet transmission to US presidential receipt was 16 minutes. Presidential receipt preceded final translation in six of six documented comparisons, by a median of 45.5 minutes. For 156 and 209, the US also sent a substantive response before final translation. The evidence concerns recorded milestones. Presidential receipt does not prove the president read, believed or acted on the contents at that instant.

**Chronology alone chose a different message twice.** The first outbound after 156, [the White House relay](https://history.state.gov/historicaldocuments/frus1964-68v19/d157), repeated an earlier State Department message. The first after 209, [a notice about USS Liberty](https://history.state.gov/historicaldocuments/frus1964-68v19/d212), opened a different subject. The next Soviet message, [216](https://history.state.gov/historicaldocuments/frus1964-68v19/d216), explicitly acknowledged the Liberty notice. [213](https://history.state.gov/historicaldocuments/frus1964-68v19/d213) addressed the cease-fire. Document 213 is filed under NSC Histories. Searching only the folder labeled as the hotline exchange missed it.

Taking the next outbound message gives 1,090 summed minutes. The substantive links give 1,176. The 86-minute difference exceeds the entire 58-minute interval from US terminal receipt to initial translation summed across all nine records. The link choices are judgments. For instance a later participant called 212 a reply. The 182–183 and 188–193 exchanges also involved simultaneous UN diplomacy. The diplomatic conversations can overlap and the totals are summed intervals across pairs. They cannot measure the duration of the war.

## How much time can translation save?

Let an initial translation take `r` minutes from terminal receipt. Another prerequisite takes `s` minutes in parallel. Hold later durations fixed and let `d` be a reduction from zero through `r`. The reduction in readiness time is

```text
max(r, s) − max(r − d, s) = min(d, max(0, r − s)).
```

The lab's [DeliveryWindow.ready_shift](../../proofs/ResearchLab/Economics/DeliveryWindow.lean) proves this for natural numbers. I reused the [delivery study](../delivery-frontier/timing.md#what-two-real-projects-identify) with minutes as units. The [replay](decision_records.py) checks nonnegative elapsed times and exercises the formula on actual intervals.

- With `s = 0`, deleting the entire wait for a first translation saves at most **58 of 1,176 minutes, or 4.93%**, across the chosen pairs. The largest individual saving is 13 minutes. The step may include queuing and recording alongside translation.
- With a hypothetical five-minute independent prerequisite after each arrival, the sum falls to **19 minutes**. For each scenario the residual between readiness and dispatch is the reported elapsed time less that scenario's original wait. Hold that residual fixed within the comparison.
- The 852 minutes between presidential receipt and approval include meetings, other business, negotiations and deliberate waiting. They cannot be assigned to drafting from these documents. An agent changing the decision rule, the people consulted or the information available changes the model. A small time gain could matter greatly at a deadline.

These are mechanical bounds under a fixed process. None estimates the causal effect of AI on a war. The exercise is retrospective, has one crisis and no independent sample of leaders.

## What strategists understood

The earlier [RAND and NATO review](world-check.md#what-the-cold-war-records-change) separates three ideas. An announced capability may fail in execution. The other party can interpret an intended action differently. A government may deliberately make its response difficult to predict. [NATO's 1957 text, paragraph 20](https://www.nato.int/content/dam/nato/webready/documents/Archives/stratdoc/eng/a570523a.pdf#page=15) discusses uncertain sponsorship. [The strategy adopted in 1967, paragraph 16](https://www.nato.int/content/dam/nato/webready/documents/Archives/stratdoc/eng/a680116a.pdf#page=14) explicitly values flexibility in the eyes of the other side. Neither document supplies a probability for a branch.

[Thompson’s 1968 recollection](https://history.state.gov/historicaldocuments/frus1964-68v19/d245) gives two examples of how a game changes inside another game.

1. **Who binds whom?** On June 6 the Soviet premier pressed for a cease-fire with withdrawal while the ambassadors in New York had agreed to a shorter formula. The US had to decide which understanding to pursue. Compare [the Soviet request](https://history.state.gov/historicaldocuments/frus1964-68v19/d182) with [the US answer](https://history.state.gov/historicaldocuments/frus1964-68v19/d183). Represent the ambassador separately from the government and allow the mandate to arrive late. Thompson's account of Soviet preferences is an inference.
2. **What arrives while leaders deliberate?** Thompson remembered a televised Security Council report reaching the US deliberations on June 10. [The sent message](https://history.state.gov/historicaldocuments/frus1964-68v19/d252) includes the new information. A faster first draft could have omitted it. We lack a precisely timed earlier draft, so the effect of earlier dispatch remains open.

In the [encounter model](world_kernel.md), a rule can choose to wait and receive the next observation. An agent's authority constrains what it can commit to. Archive copies, intermediate reports and later recollections are separate observations of a possible event. Score a replay only on information available at that turn.

## Games we can reconstruct

| Episode | What is in the record | What to vary or hold back |
|---|---|---|
| World War II | At [Opana in 1941](https://www.nps.gov/perl/learn/historyculture/opana-mobile-radar-site.htm), a radar contact was detected at 7:02. The recipient associated it with expected B-17s. In Tehran, [360](https://history.state.gov/historicaldocuments/frus1943CairoTehran/d360) and [361](https://history.state.gov/historicaldocuments/frus1943CairoTehran/d361) are minutes of one meeting. | Separate detection from classification. Test whether an automated historian mistakes two accounts for two meetings. |
| Korea | A [relayed October 3 warning](https://history.state.gov/historicaldocuments/frus1950v07/d589) distinguished who crossed the parallel. MacArthur assessed intervention as unlikely [on October 15](https://history.state.gov/historicaldocuments/frus1950v07/d680). A [November 1 memo](https://history.state.gov/historicaldocuments/frus1950v07/d730) recorded confirmation of Chinese forces. | Freeze each participant's information. The relay does not establish that MacArthur saw it. Score presence, scale and timing separately. |
| Cuba | [Dobrynin’s Soviet account, p. 2](https://nsarchive.gwu.edu/sites/default/files/documents/6552419/National-Security-Archive-Doc-01-Anatoly.pdf#page=2) reports a four-to-five-month period regarding Turkey. [Kennedy’s US memo](https://history.state.gov/historicaldocuments/frus1961-63v11/d96) rejects an explicit bargain. Its editors identify a struck sentence with the same time interval. | Distinguish public commitment, private assurance and audience. A crossed-out passage is consequential evidence. Do not infer a formal treaty from the matching interval. |
| Vietnam | The [August 4, 1964 chronology](https://history.state.gov/historicaldocuments/frus1964-68v01/d276) puts a report expressing doubt at 1:27 p.m. and gives an estimated additional 90–120 minutes to reach the command center. | Replay a decision before and after receipt of the doubt. Preserve the time range and the retrospective origin of the chronology. |

## A mineral supply chain inside a diplomatic exchange

[Stalin’s January 30, 1950 message, p. 2](https://www.commonprogram.science/documents/112136.pdf#page=2) discusses willingness to meet Kim Il Sung and asks for at least **25,000 tons of lead annually**. [Shtykov's report the next day](https://www.wilsoncenter.org/sites/default/files/media/documents/publication/ACF1A6.pdf#page=7) records a promise to work out measures in 10–15 days. These two subjects in one cable do not establish an exchange of one for the other.

In [document 60, February 1951](https://www.wilsoncenter.org/sites/default/files/media/documents/publication/ACF1A6.pdf#page=29), Stalin reported scarcity and proposed assistance restoring mines, concentration and processing. [Document 75, June 1951](https://www.wilsoncenter.org/sites/default/files/media/documents/publication/ACF1A6.pdf#page=34) reports 8,379 tons against a 7,000-ton plan, including 7,239 transferred to Chinese territory. It also lists concentrate and enriched ore separately. A transfer into China does not establish Soviet receipt. We lack assay, double-counting checks and a bridge between the shorter plan and the original annual request.

The June 26 letter's copy arrived by diplomatic post on July 30. The editor also records telegraphic transmission. Using the 34-day postal gap as the delay before Moscow learned of the report would be unwarranted. A useful graph separates requests, promises, material forms, border crossings, receipts and records of those events.

## What transfers from computers and the internet?

The crucial forecast is who can answer a hard question locally. Cheap computation can make local judgment easier. Cheap communication can make central approval easier. AI can do both.

- [Bloom, Garicano, Sadun and Van Reenen, revised 2013, p. 2](https://cep.lse.ac.uk/pubs/download/dp0927.pdf#page=2) associate enterprise software and computer-aided manufacturing with greater autonomy at different levels of manufacturers. Internal data networks were associated with less autonomy. This comparison does not identify a universal organizational law.
- [Akerman, Gaarder and Mogstad, 2013, p. 3](https://docs.iza.org/dp7762.pdf#page=3) exploit the rollout of broadband in Norway. They estimate increased relative productivity of skilled workers. The design relies on the rollout supplying credible variation.
- [Brynjolfsson, Li and Raymond, November 2024 version, pp. 1 and 34](https://arxiv.org/pdf/2304.11771#page=1) study 5,172 support agents. Issues resolved per hour rose 15% on average with larger gains for less experienced workers. Customers requested managerial help less often. Actual escalations were unobserved. Different settings, occupations and outcomes limit direct comparison.

**A test worth running.** Take team-level decisions with dated arrivals, authority to act, recorded escalations and accepted outcomes. Compare local AI assistance, faster central review, both, and neither. Hold the incoming task mix and review standard fixed. Measure correct decisions per paid hour, reversals, time to correction and share decided locally. A system that shortens queues while concentrating authority and one that eliminates the need for review imply different responses to an outage. Estimate one setting and predict another before reading the outcome. No such holdout was used here.

## Archive and checks

Run `just verify-decision-records` from Git for the [timing table](decision-results.json) and [tests](test_decision_records.py). Run `just verify-decision-records-data .local` to verify and rescan the [sixteen pinned inputs](decision-inputs.json) under `.local/decision-records/v1/`. Search privately from the repository root with

```sh
PYTHONPATH=. uv run --locked --offline python research/capital-worlds/decision_records.py --root .local --find 'concentrating mills'
```

The [frozen release](../../releases/decision-records-v1.json) pins all three replays. Run `just replay decision-records-v1 decision-records`, `just replay decision-records-v1 decision-records-data` and `just replay decision-records-v1 knowledge` with the saved files on the lab host.

The search uses case-insensitive normalized phrases and includes editorial notes. Results identify numbered documents or PDF pages, with no ranking. The seven US volumes contain 4,461 numbered records, including memoranda, enclosures and editorial material. The parser counts numbered HTML members in the EPUBs. Indexing does not mean all records were read.

| US diplomatic volume | Numbered records |
|---|---:|
| [1941 Far East](https://static.history.state.gov/frus/frus1941v04/ebook/frus1941v04.epub) | 859 |
| [Cairo and Tehran](https://static.history.state.gov/frus/frus1943CairoTehran/ebook/frus1943CairoTehran.epub) | 576 |
| [Malta and Yalta](https://static.history.state.gov/frus/frus1945Malta/ebook/frus1945Malta.epub) | 512 |
| [Korea 1950](https://static.history.state.gov/frus/frus1950v07/ebook/frus1950v07.epub) | 1103 |
| [Cuba 1962](https://static.history.state.gov/frus/frus1961-63v11/ebook/frus1961-63v11.epub) | 390 |
| [Vietnam 1964](https://static.history.state.gov/frus/frus1964-68v01/ebook/frus1964-68v01.epub) | 479 |
| [Arab-Israeli crisis 1967](https://static.history.state.gov/frus/frus1964-68v19/ebook/frus1964-68v19.epub) | 542 |

The Soviet records are translations from archival collections. Coverage is asymmetric. Publication selection, inconsistent clocks, transcription and strategic reporting remain live risks. We have no representative denominator of all crises. This extends the [composition question](../../frontier/questions.md) without resolving it.

The local search preceded the archive search. Snapshots were `full-pubmed26n1767-e21942ab6af869c6` and `reading-04566c8439fd6f69`, abstract scope, all years, newest first, four results per query. These queries returned 0, 0, 0, 0, 0, 0, 1, 8 and 8 records respectively.

```text
"Cold War" "war games" RAND
"Cuban Missile Crisis" hotline
"Pearl Harbor" warning radar
"Korean War" "Stalin" "Kim Il Sung"
"Gulf of Tonkin" "August"
"Army" "digitization" "Force XXI"
"internet" "procurement" "Indonesia"
"computers" "productivity" "organization"
"generative AI" "customer support"
```

The last three title screens covered PubMed 39666666, then 26878764, 24830373, 28518687 and 12040769, then arXiv 2609.13856, 2608.20393, 2601.02389 and 2510.08005. No screened title supplied an estimate. Primary archives and the targeted economic papers above supplied the cases.
