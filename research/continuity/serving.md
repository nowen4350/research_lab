# SafeBots and the price of repeatable work

The [link supplied to the lab](https://safebots.ai/speedup.html) makes a useful proposal. A workflow that can become a verified program may stop needing model calls for most repetitions. Similarly, a server may keep many **idle** conversations in relatively cheap memory. The measurement we need is the full cost of an **accepted completion at a specified quality and deadline**.

The following is an audit of a publisher's arithmetic. No CPU or GPU comparison was rerun. We saved the dated pages, their data table and related papers. The [replay](science.py) checks the listed prices and counts against the source and computes [conditional thresholds](science.json). The numbers below are examples of computing costs, never measures of national production.

## Resident versus active

The [published table](https://safebots.ai/speedup.html) uses a GPU at $2/hour with roughly 200 sessions and a CPU system at $0.50/hour with roughly 4,000. Dividing price by those counts gives $0.0100 versus $0.000125 per resident session-hour. **80×** follows. Using the page's alternative GPU cache at 380 sessions gives **42.11×**. These are conditional cost comparisons. No market price, hardware rental availability or sustained utilization is assumed.

If `m` sessions fit in memory, the server delivers `w` usable tokens per second in aggregate, and each active session needs `r > 0`, at most `min(m, floor(w/r))` such sessions fit this idealized budget. At an illustrative 10 tokens/s each, 200 active users need 2,000 tokens/s. Four thousand need 40,000. With 200 active GPU sessions, the stated CPU price breaks even at 50 comparable active sessions, yields 4× at 200, and reaches 80× at 4,000. This ignores burstiness and latency tails, which can reduce capacity further.

The CPU table reports a 108 MB model with eight layers and four threads. The llama.cpp reference uses a different model. In the 8K row the combined path gives 88 tokens/s against 21 for its own rounded standard path. The 65K window value of 98 is a different configuration. The plot marks extrapolation at long contexts. None of those provides a same-model, 4,000-user aggregate latency distribution. Multiplying a single-stream speed by the number of contexts in memory would assume away the disputed bottleneck.

## What the savings measure

| Term in the proposal | Recorded comparison | What would make it portable |
| --- | --- | --- |
| 80× | A resident hour under two equipment and price assumptions | Measured goodput on the same request trace, quality and latency targets |
| 9.2× | Top end of a [code exploration comparison](https://safebots.ai/grokking.html) | Count graph construction, invalidation, updates and unsuccessful jobs. The [technical account](https://safebots.ai/grokonomics.html) separately marks a warm-cache scenario as modeled. |
| 2,273× | [A repeated execution example](https://safebots.ai/costs.html) at 1,000 runs of the quoted bundle | Count authoring, testing, reruns, external calls, repair and fallbacks across the observed lifetime |

The [cost account](https://safebots.ai/results.html) values repeated agent calls at $100 for the full workload and compilation at $0.044 with no added model bill. This gives 2,272.73×. A $0.001 incremental cost per bundle repetition would lower the cost ratio to 95.79×. This is a sensitivity, with build cost held fixed. It does not price a specific deployment.

Multiplying 80 × 9.2 × 2,273 gives 1,672,928, consistent with the rounded headline. For this to be a measured ratio we need four bills `A, B, C, D` for the same accepted work such that successive ratios are `A/B`, `B/C`, `C/D`. Holding the $100 baseline fixed, 1.67 million-fold savings leave **under $0.000060 total**. The unchanged build charge alone exceeds that. A separate reduction in the build bill is possible. It must be demonstrated on this workflow. If one improvement reduces both sides of the comparison in equal proportion, the ratio is unchanged. If compilation already removes an inference call, it saves no further inference when the cost of that removed call falls.

## Memory, retention and storage

- [PagedAttention](https://arxiv.org/pdf/2309.06180) already permits sharing between requests. The [vLLM documentation](https://docs.vllm.ai/en/stable/features/automatic_prefix_caching/) distinguishes avoided prefix work from generation of new tokens. Compare configurations on both platforms.
- A bounded ring can keep accepting input indefinitely while discarding old information. [SAGE-KV](https://arxiv.org/pdf/2503.08879) selects retained entries using attention. [A sliding-window study](https://arxiv.org/pdf/2608.28444) used attention sinks and compared against linear attention. Neither certifies the page's particular eviction rule for rare references far back in a conversation.
- [LLM in a Flash](https://arxiv.org/pdf/2312.11514) studies moving model weights from flash into DRAM. This is different from retaining per-session key/value state. Record model bytes read per generated token **after** caching and batching, effective read bandwidth, latency and memory residency. More storage alone does not imply greater interactive throughput.

## Formal claims and next test

[Serving.frontier, full and tipping](../../proofs/ResearchLab/Economics/Serving.lean) give capacity for homogeneous active sessions. `compound`, `cancel`, `cheaper`, `cannot` and `floor` specify the accounting identities. [ResidentSessions.load, residency, fixed_build and residual](../../proofs/Studies/ResidentSessions.lean) specialize them. For example, a 100-fold reduction on the fixed build example allows at most 956 microdollars of incremental cost per repetition. These proofs use equal accepted outputs and the price, batch and rate assumptions above. [The same library](software.md#what-would-erase-the-gain) handles developer time.

A discriminating experiment would freeze model weights, quantization, prompt distribution, old-context probes, answer acceptance and concurrent arrival traces. Measure time to first token and inter-token latency at the 95th percentile, aggregate valid completions, power at the wall and total staffed cost. Run the four nested configurations, reporting cache misses, edits and fallback calls. Test an idle-heavy trace separately from a saturated one. The claim survives only on the workload for which all denominators match.
