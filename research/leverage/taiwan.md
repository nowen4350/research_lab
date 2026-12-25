# Taiwan through 2027 and the value of economic pressure

**Use about 4% for a full-scale invasion or a qualifying deployment by the end of 2027.** This is the [Metaculus crowd estimate](https://www.metaculus.com/questions/embed/11480/) at our December 24, 2026 cutoff. I would carry it unchanged as a working forecast. It is a small, material risk. The [supply evidence](cooling.md) gives no calibrated adjustment. The number says nothing directly about success, casualties, an isolated confrontation or which government would intervene.

My central political judgment is **continued pressure short of invasion**. Beijing appears to seek political unification over time, to prevent moves it considers independence, to reduce the expected value of US support to Taiwan and to preserve the option of force. It has reason to learn whether pressure and electoral change will yield concessions first. A bid to secure a particular industrial asset as the principal objective has less support in the sources reviewed. None of these judgments entails a private timetable.

## Keep the clocks and the definitions

The [resolution rules](https://www.metaculus.com/api/posts/11480/) take either of two paths. Both AP and The New York Times report a full-scale launch, or at least 1,000 PLA personnel deploy to Taiwan to put the main island under PRC sovereignty. The question runs from January 2022. Each date below is the end of the preceding calendar year in the question's time zone. The outcome is still open.

| Last day covered | Center around Jan 1, 2026 | Around July 1 | Latest, Dec 23 UTC | Forecaster count at latest point |
| --- | ---: | ---: | ---: | ---: |
| Dec 31, 2027 | 10% | 5% | **4%** | 125 |
| Dec 31, 2029 | 24.5% | 15% | **14.8%** | 146 |
| Dec 31, 2034 | 34% | 25% | **25%** | 137 |

[Extraction](forecasts.py) matches the recency-weighted histories to IDs 34363, 10880 and 10923 within post 11480, using the last point by each UTC cutoff. [Frozen results](forecasts.json) preserve the exact times. The panel changes. These are neither independent observations nor a time series of underlying truth. The first row is cumulative through 2027 from the December snapshot, including the remaining days of 2026. Do not interpret it as an annual hazard.

**What about the end of 2030?** Before January 2030 stops one year too early. If the two longer-horizon centers are treated as coherent cumulative probabilities, every intermediate figure from 14.8% through 25% is possible on a basis-point grid (`Studies.Strait.end_2030`). Spreading the additional mass evenly over five years gives 16.84% at end-2030. Constant conditional hazard in the gap gives about 16.95%. Both timings are untested illustrations. A concentration of risk in election years would change them. The envelope is conditional on the endpoints. It is **not** a confidence interval for the world.

Two live contracts recorded at about 23:07 UTC on December 24 have the same deadline at the end of 2027, US Eastern time.

| Event | Yes bid–ask | What could qualify |
| --- | ---: | --- |
| [Polymarket 1633611](https://gamma-api.polymarket.com/events/slug/will-china-invade-taiwan-by-december-31-2027) | 6–7¢ | A military offensive intended to take control of any inhabited Taiwan-administered territory, including an outlying island |
| [Polymarket 7351773](https://gamma-api.polymarket.com/events/slug/will-china-blockade-taiwan-by-in-2026) | 9–11¢ | Enforced denial of normal foreign commercial access at main-island ports or airports by threat or force for at least 24 hours. An exercise alone is insufficient. |

The quotes involve costs, liquidity, different resolution rules and potentially overlapping participants. Do not average them with the crowd estimate or subtract two prices to infer an outlying-island probability. Even **if** the midpoints were coherent marginals, the probability of both events could range from zero to 6.5% and of either event from 10% to 16.5%. [Strait](../../proofs/Studies/Strait.lean) proves `overlap` using the [two-way table](cooling.md#when-use-is-unavoidable). The [Swift Centre's 9% blockade assessment](https://swiftcentre.org/publicforecasts/china-taiwan-and-tsmc-risks-to-2027) was published November 28, **2025** for mid-2027. It is historical context on a different horizon.

## What the governments say and what it costs them to say it

| Evidence | Reading and limit |
| --- | --- |
| [Anti-Secession Law, Article 8](https://www.fmprc.gov.cn/web/ziliao_674904/zt_674979/dnzt_674981/qtzt/twwt/stflgf/202206/t20220606_10699015.html) | Describes conditions for nonpeaceful means, including perceived secession, a major event leading to it, or exhaustion of peaceful prospects. Political interpretation and timing are discretionary. |
| [2022 white paper in Chinese](https://newyork.china-consulate.gov.cn/xw/202208/t20220811_10740713.htm) and [official English](https://english.www.gov.cn/archive/whitepaper/202208/10/content_WS62f34f46c6d02e533532f0ac.html) | The same document prioritizes peaceful unification and retains force. Its language targets independence and outside interference. Count one position across two languages. |
| [Taiwan Affairs Office, Dec 23, 2026](https://www.gwytb.gov.cn/xwdt/xwfb/wyly/202612/t20261223_12833949.htm) | The pairing 反“独”促统 links opposing independence to advancing unification. Its criticism of 倚美谋独 accuses Taiwan's leaders of relying on the US to pursue independence. This is Beijing's framing. |
| [Beijing's Dec 16 account of the leaders' dinner](https://www.fmprc.gov.cn/web/wjb_673085/zzjg_673183/xws_674681/xgxw_674683/202612/t20261216_12080788.shtml) and [the reported US rebuttal](https://www.taipeitimes.com/News/taiwan/archives/2026/12/18/2003869701) | Beijing attributed a position on Taiwan's leaders to Trump. A US State Department official disputed the quote, also [reported by AP](https://apnews.com/article/c42ac54fca202e2cbcd396376d0d84ff). One account cannot establish a US commitment. |
| [Lai Ching-te's October 10 speech](https://english.president.gov.tw/News/7226) and [Taiwan's November MAC survey](https://ws.mac.gov.tw/001/Upload/297/relfile/8010/6976/365e5ddf-5983-4d82-8037-292648b8e53e.pdf) | Taipei's dialogue terms include parity and dignity. In the survey, 83.2% opposed one country, two systems. The broad status quo measure was 86.4%, including respondents with different preferred futures. Only 39.0% selected indefinite continuation. |
| [US intelligence assessment, PDF pages 2 and 22](https://archive.dni.gov/files/ODNI/documents/assessments/ATA-2026-Unclassified-Report.pdf#page=22) | Information through March 14, 2026. It assessed no then-current plan for a 2027 invasion and no fixed unification timeline. Readiness objectives allow a choice. Later decisions could change. |
| [USCC November report to Congress, chapter 9](https://www.uscc.gov/sites/default/files/2026-11/Chapter_9--Taiwan_A_Crucial_Window_for_a_Critical_Partner.pdf#page=1) | Emphasizes pressure and the 2026 and 2028 elections as information about whether concessions are possible. This is an assessment by a US commission. |

The [survey questionnaire](https://ws.mac.gov.tw/001/Upload/297/relfile/8010/6976/a0ffb705-54b1-4d51-b406-17b0d191dcb4.pdf) and [method note](https://ws.mac.gov.tw/001/Upload/295/relfile/7837/84700/d118a9b8-ecd3-4383-a7d3-b9fb00beebf8.pdf#page=2) specify a November 12–16 telephone survey of 1,074 adults aged 20 and above, conducted by National Chengchi University's Election Study Center for the Mainland Affairs Council, with reported sampling error ±2.99 percentage points at 95%. Sponsorship, question wording, nonresponse and opinions under stress are separate concerns. Opposition to a proposal is a poor measure of willingness to bear losses.

Our short translations above use the Chinese originals. A clear public directive can coordinate officials and still serve bargaining or domestic persuasion. Treat repeated statements as evidence of an objective. Seek costly conduct, implementation, counterparty confirmation and persistence across audiences before inferring resolve. The [trade timeline](trade.md) demonstrates that license policy is negotiable. The cited trade package supplies **no Taiwan quid pro quo**.

## Direct economic pressure

[The sanctions comparison](pressure.md) pairs three Chinese actions with company disclosures and a timeline of US decisions. Beijing has tied economic restrictions directly to Taiwan. Aerkomm reported losing control of two subsidiaries. One US package cleared Congress and a subsequent decision was delayed. The documents establish no trade of sanctions relief for a policy change. The [relief game](pressure.md#when-relief-is-credible) distinguishes the value of changing course from losses already common to all choices. In the following games we vary the burden that remains relevant to the decision.

## Two games in which leverage has different signs

The conceptual motivation comes from [Farrell and Newman's network account](https://www.belfercenter.org/publication/weaponized-interdependence-how-global-economic-networks-shape-state-coercion) and [Fearon's bargaining analysis](https://www.cambridge.org/core/journals/international-organization/article/abs/rationalist-explanations-for-war/E3B716A4034C11ECF8CE8732BC2F80DD). The following payoffs and response rules are ours. They are small examples, in arbitrary utility units. There is no mapping from a share of imports to a government's utility or from a model action to the Metaculus event.

### One known response

Beijing chooses to wait, seek a concession under pressure, or use force. In the continuation game Washington backs Taiwan when the surplus from support covers an economic burden `e`. On the bargaining path Taiwan holds out when its value of autonomy plus any backing increment covers the burden `p` of refusing. Ties favor backing and holding. Treat US policy as the same binary response across the two active paths. All actors know these values. Waiting yields zero. Breaking ties in order of waiting, bargaining, force is an explicit convention.

[Crisis](../../proofs/ResearchLab/Economics/Crisis.lean) proves the optimal responses at each decision, including those off the realized path (`response_best`, `policy`, `local_choice`, `equilibrium`). Given the continuation rules, `value`, `rational`, `waiting_iff`, `deal_iff` and `force_iff` compare all first choices. Let `D` be the return on trying for concessions and `F` the net payoff of force.

> Force is chosen exactly when **F > max(0,D)**. A change has to close the original gap and beat any improvement in the best peaceful option (`switch`).

Making a concession more likely, with nonnegative benefits and the cost of trying unchanged, cannot by itself switch on force (`substitute` and `local_channel`). A higher burden for the US has no effect until its response switches (`plateau`). Loss of backing increases the return to force by the assumed penalty, but **can also make concessions easier** (`support_loss`). The larger of these changes matters.

Take US resolve four, local value two, backing increment two, a concession worth eight at cost three to pursue, and a force payoff of three reduced by four with backing. Raise the US burden from four to five.

| Burden of holding out | With backing | Without backing |
| ---: | --- | --- |
| 2 | Wait | Force |
| 3 | Wait | Seek concession |
| 5 | Seek concession | Seek concession |

[Strait.three_responses and agreed_instead](../../proofs/Studies/Strait.lean) prove all entries and a reversal. In the second column of outcomes, raising the local burden from two to three replaces force with bargaining. A real government may also change resolve, face retaliation, bear costs at home, or value delay. If exposure hardens opposition, the fixed response assumption fails.

### A response learned too late

Now let Beijing choose **before** learning whether backing occurs. Let `q` be its belief that backing will occur, held the same for both options. Use expected utility, the same continuation rules, and the middle row. Without backing the concession succeeds. With backing it fails.

- Bargaining offers `5 − 8q` in expectation.
- Force offers `3 − 4q`. Waiting still gives zero.
- Force uniquely wins just for **½ < q < ¾**. At one half the tie goes to bargaining. At three quarters waiting wins.

[SupportRisk](../../proofs/ResearchLab/Economics/SupportRisk.lean) derives the reduction to two response branches, the two inequalities, and a limit on reversals (`branches`, `threshold`, `monotone`, `reversal`). With a nonnegative penalty, increasing expected backing can turn force on only if backing erodes bargaining returns by **more** than it erodes military returns. Learning the response first weakly benefits the chooser (`information`). It need not benefit anyone else. At `q = 5/8` the value of choosing before learning is 0.5. Choosing after learning yields 1.875 in expectation and force is chosen on neither branch. `Strait.values` and `middle` check the interval over the reals.

This is a counterexample to a universal direction, with no claim about real policy. **q is a probability of backing conditional on this game, never an invasion forecast.** Nor is the length of the interval a probability. [games.py](games.py) checks 11,340 belief and 11,760 known-response cases. [games.json](games.json) records the illustrative decisions. [Replay](README.md).

## What would change the assessment?

1. Look for a dated change in US commitments following specifically linked economic negotiations, corroborated by both sides. A sectoral exemption alone is evidence about trade. If the policy remains unchanged through repeated large costs, revise the claim that observed costs can change it.
2. Track whether Beijing accepts costly, sustained reciprocal arrangements, whether political conditions for dialogue change, and whether Taiwan's public accepts those terms. Stable rejection alongside persistent costs weakens the easy-concession branch.
3. Compare subsequent independent estimates on the **same** event definition. A change in assessed intent, explicit deadlines with costly commitments, or a sustained breakdown of negotiations merits a recorded reassessment. Preserve earlier forecasts for scoring. There is no estimate here of the chance of victory, and the single shock in [the customs study](trade.md) cannot establish an effect on war risk.
