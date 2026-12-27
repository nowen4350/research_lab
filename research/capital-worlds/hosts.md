# Free weights, scarce service

**The place where a model was built is a poor guide to who can run it for a buyer.** On 27 December 2026, a public OpenRouter listing offered 50 of 66 Chinese-family open models through a US-headquartered provider within 25% of the cheapest price. Removing US providers left only 33 of those 66 versions with an affordable quote elsewhere. Removing providers listed under mainland China and Singapore instead left 51. I predicted the opposite ordering.

The remaining alternatives have to serve customers simultaneously. With all ordinary prices admitted, nearly all the measured C workload has some outside-US listing. At twice each remaining provider's observed request count, only **53.9%** fits. That is a conditional allocation on sampled counters. No national production or physical outage percentage follows from it.

| Question | Evidence or model |
|---|---|
| Can many customers switch together? | [Menus and disputed positions](host-slots.md) and [a traffic-weighted stress](workload.md) |
| Did the selection and load rules travel to a later window? | [Predictions and misses](transfer.md) |
| Does cheaper software weaken incumbents? | [Census counterfactuals and the range of possible forecasts](scope.md) |
| Who captures a surge in production? | [US and Chinese endowments in a two-service world](terms.md) |
| When can a trade bargain survive? | [Ownership, payments and verifiable delivery](settlement.md) |

## Freeze a market

The [protocol](hosts-plan.md) and [population lock](hosts-lock.json) precede retrieval of endpoint lists for these models. Public directory prices were already visible. The [models directory](https://openrouter.ai/api/v1/models) contained 496 entries and the [providers directory](https://openrouter.ai/api/v1/providers) 137 providers. Select open-weight versions with positive listed prompt and completion prices, text input and text output, and a regular identifier without a colon. Keep tool, multimodal-input and guard models. Count distinct checkpoints, with the [canonical version](https://openrouter.ai/docs/api_reference/models) as the key. Availability in this market determines the sample. It excludes freely priced listings and self-hosting.

| Family label | Fixed namespaces and counts |
|---|---|
| C | Qwen 25, DeepSeek 15, Z.ai 11, Tencent 6, Moonshot AI 5, MiniMax 4 |
| U | Google 6, Meta 3, Meta-Llama 7, NVIDIA 4, OpenAI 3 |

These labels group versions by developer family. They assign no nationality to customers, equipment or legal owners. The labels also do not describe everyone who uses the weights. [OpenRouter’s 2026 market report](https://openrouter.ai/state-of-ai/2026?trk=article-ssr-frontend-pulse_x-social-details_comments-action_comment-text) explicitly separates development from hosting. The [provider schema](https://openrouter.ai/docs/api/api-reference/providers/list-providers) distinguishes headquarters and data centers. The public directory lists Alibaba, Tencent, Moonshot AI, MiniMax and Z.AI under Singapore, among others. We therefore show the effect of including Singapore in a geographic exclusion. It is a broad sensitivity check. No assumption of uniform beneficial ownership, government control or compliance follows.

We checked the [endpoint fields](https://openrouter.ai/docs/api/api-reference/endpoints/list-endpoints) on 89 responses collected 11:57:33–11:58:35 UTC. All had response dates close to the request. Of 790 records, 664 qualified as ordinary offers from 71 providers. One lacked known headquarters. Only 211 had a provider data-center list. We require status zero, ordinary tier, a tag, positive per-token prices and room for 4,000 fresh input tokens plus 1,000 output tokens. Include any listed per-request fee. The main threshold is 125% of that version's lowest qualifying charge, at this fixed workload. No extra charge is imputed for tools, hidden reasoning, priority, execution geography or enterprise service. Fifty-two offers flag a discount and ten flag price overrides. A separate comparison excludes either flag without increasing the old ceiling.

## Six calls

| First-window prediction | Observation | Assessment |
|---|---:|---|
| More than half of C have a US-headquartered quote at any price | 58/66 | Hit |
| Under half of U have a CN or SG quote at any price | 4/23 | Hit |
| At least 90% of C keep an affordable quote outside CN | 65/66 | Hit |
| Adding SG to that exclusion costs C at least ten points | 14/66 or 21.2 points | Hit |
| More C keep an affordable quote outside US than outside CN and SG | 33 versus 51 | Miss |
| Under half of C have two affordable providers meeting both performance thresholds | 0 verified by API | Missing speed |

Four hits in five informative comparisons. The sixth passes the literal missing-as-unverified rule. The API had last-half-hour uptime for 595 ordinary offers and a usable speed for **none**. It cannot establish that no supplier could meet the speed target. A separate, later page supplement matched at least 99% earlier uptime with median throughput at least 20 tokens per second at two different affordable providers for **27/66 C and 6/23 U**. At any ordinary price the corresponding counts are 40 and 14. [OpenRouter’s throughput discussion](https://openrouter.ai/blog/insights/evaluate-llm-provider-performance/) covers the timing convention. Both measurements are snapshots.

## Check alternatives

| Screen | C outside US | C outside CN and SG | U outside US | U outside CN and SG |
|---|---:|---:|---:|---:|
| Exact cheapest | 23 | 45 | 1 | 23 |
| Within 25% | 33 | 51 | 2 | 23 |
| Within 25%, tools required | 29 | 48 | 1 | 17 |
| Within 25%, no flagged promotion or override | 27 | 51 | 2 | 23 |
| Within 25%, 16,000 input and 1,000 output | 29 | 51 | 1 | 22 |
| Any ordinary price | 50 | 58 | 7 | 23 |

At the central ceiling, just five C and two U versions have some known headquarters outside all three places. Each column tests an exclusion separately. Counts must not be added. An unlisted headquarters cannot qualify as a known survivor. All 89 files arrived, so the missing-response bounds collapse to the observed counts. [The results](host-records.json) include author counts and alternative workload definitions.

## A listing is a limited promise

[He and coauthors](https://arxiv.org/pdf/2609.37902#page=1) find differences in delivered quality across providers even for one model. [Besanson](https://arxiv.org/pdf/2604.17431#page=1) models inferior service as a possible foreclosure mechanism. Neither result shows deliberate exclusion here. [OpenRouter's routing policy](https://openrouter.ai/docs/guides/routing/provider-selection) allows several selection rules and weighted routing. Its [rankings methodology](https://www.openrouter.ai/docs/guides/features/rankings-methodology) is token-based. The request samples in this study need not match a token-weighted ranking. [Zhang, Zhang and Xu](https://arxiv.org/pdf/2601.12339#page=1) report rapid decay in the revenue share of a frontier version. A dated model menu can age even when copying stays easy.

[Pilz and Khan, pp. 2–4](https://arxiv.org/pdf/2612.07852#page=2) estimate an approximately eightfold US advantage in use and elevenfold advantage in installed compute under their measures. Those are different populations and measures from our [hardware arrivals](execution.md) and from this marketplace. One model family can become globally important while revenue, compute operations and equipment remain concentrated elsewhere.

For a real procurement decision, record delivered quality on the same workload, accepted output per hour, customer location, contractual price, spare simultaneous throughput and the legal entity that can end service. A domestic copy or local controller with sufficient power and acceptable service is an omitted substitute here. The [power](power.md) and [local controller](local.md) studies describe separate physical tests. None is inferred from a routing page.

## Checks

The [evidence ledger](host-evidence.json) records 69 local abstract searches, snapshot IDs, limits, misses, 25 reviewed documents and two directory files. Two searches returned records. This private search does not cover the economics literature well. Primary public sources and preprints supplement it. [The snapshot ledger](host-snapshots.json) pins four collection logs and the returned files. No paid requests, credentials, customer records or individual routing histories are used. The recorded unit is a public route-level aggregate. Raw pages stay private.

Run `just verify-hosts` for eight calculations or integrity checks and 20 tests. `just verify-hosts-data .local` also verifies the downloads, 62 source passages, all three dated protocols and the timed scores. It uses the archived observations without making new requests. The source checks are in [host_records.py](host_records.py). The [population](host_plan.py), [quotes](host_quotes.py), [activity](host_activity.py), [capacity transfer](transfer_panel.py) and [later scoring](host_follow.py) programs preserve each stage separately.

Run `just verify-proofs` for the Lean development. [CheckHostPanels](../../proofs/CheckHostPanels.lean) compares 41 numerical rows, all menu entries, provider regions and allocation witnesses. The individual studies state each hypothesis and the boundary between formal and empirical checks. Use `just knowledge check` and the [dependency graph](../../frontier/lineage/hosts.json) to trace results when assumptions or sources change.

[Release hosts-v1](../../releases/hosts-v1.json) pins the public calculations, proof inputs and 387 private reference files. With the [restored archive](../../releases/), run `just replay hosts-v1 hosts`, `just replay hosts-v1 hosts-data`, `just replay hosts-v1 knowledge` and `just replay hosts-v1 cached-hosts proofs/.lake/packages`.
