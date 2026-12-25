# How broad is continued publication?

**Seven of eight other publisher accounts have a large, public 2026 listing in this screen. Six have at least one MIT or Apache 2.0 tag. Four have a separate file matching the body of one of those licenses.** The last distinction matters for a business planning on the continued availability of cheap software.

## Freeze the screen, then count

The [protocol](roster-protocol.md), [reader](roster.py) and [prediction digest](roster-lock.json) were committed at `d7b4bd1` before retrieving these twelve account listings. We selected well-known accounts and knew some headlines and [four detailed examples](weights.md). This is a deliberately favorable test of **breadth outside the four**. It is neither a census of Chinese firms nor a blind discovery of new models. The two registered thresholds were at least four and at least two of the eight others. Both passed.

We read 1,564 repository records, one response per account, each below the 1,000-record cap. We checked the account, uniqueness, public status, pipeline type, creation date, minimum 100 GB of reported Safetensors size, root index, shard and README presence and the locked name exclusions. Both text generation and image-text-to-text qualify. The size field can differ from the sum of language model shards. It serves only as a screen. In the 2026 cohort, 286 public task listings included 24 with missing sizes. There were 123 candidates before the name exclusions and 119 afterward. A failure to qualify does not establish nonpublication.

| Account | 2025 qualify | 2025 tagged | 2026 qualify | 2026 tagged | 2026 matching body | 2026 card only |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [deepseek-ai](https://huggingface.co/api/models?author=deepseek-ai&limit=1000&expand=author&expand=createdAt&expand=disabled&expand=gated&expand=private&expand=lastModified&expand=pipeline_tag&expand=safetensors&expand=sha&expand=tags&expand=siblings) | 13 | 12 | 10 | 10 | 10 | 0 |
| [moonshotai](https://huggingface.co/api/models?author=moonshotai&limit=1000&expand=author&expand=createdAt&expand=disabled&expand=gated&expand=private&expand=lastModified&expand=pipeline_tag&expand=safetensors&expand=sha&expand=tags&expand=siblings) | 5 | 1 | 5 | 0 | 0 | 0 |
| [Qwen](https://huggingface.co/api/models?author=Qwen&limit=1000&expand=author&expand=createdAt&expand=disabled&expand=gated&expand=private&expand=lastModified&expand=pipeline_tag&expand=safetensors&expand=sha&expand=tags&expand=siblings) | 15 | 14 | 11 | 7 | 5 | 2 |
| [zai-org](https://huggingface.co/api/models?author=zai-org&limit=1000&expand=author&expand=createdAt&expand=disabled&expand=gated&expand=private&expand=lastModified&expand=pipeline_tag&expand=safetensors&expand=sha&expand=tags&expand=siblings) | 14 | 14 | 13 | 8 | 6 | 2 |
| [MiniMaxAI](https://huggingface.co/api/models?author=MiniMaxAI&limit=1000&expand=author&expand=createdAt&expand=disabled&expand=gated&expand=private&expand=lastModified&expand=pipeline_tag&expand=safetensors&expand=sha&expand=tags&expand=siblings) | 9 | 4 | 5 | 0 | 0 | 0 |
| [XiaomiMiMo](https://huggingface.co/api/models?author=XiaomiMiMo&limit=1000&expand=author&expand=createdAt&expand=disabled&expand=gated&expand=private&expand=lastModified&expand=pipeline_tag&expand=safetensors&expand=sha&expand=tags&expand=siblings) | 2 | 2 | 9 | 9 | 0 | 9 |
| [meituan-longcat](https://huggingface.co/api/models?author=meituan-longcat&limit=1000&expand=author&expand=createdAt&expand=disabled&expand=gated&expand=private&expand=lastModified&expand=pipeline_tag&expand=safetensors&expand=sha&expand=tags&expand=siblings) | 5 | 5 | 12 | 12 | 11 | 1 |
| [inclusionAI](https://huggingface.co/api/models?author=inclusionAI&limit=1000&expand=author&expand=createdAt&expand=disabled&expand=gated&expand=private&expand=lastModified&expand=pipeline_tag&expand=safetensors&expand=sha&expand=tags&expand=siblings) | 15 | 15 | 29 | 28 | 1 | 27 |
| [stepfun-ai](https://huggingface.co/api/models?author=stepfun-ai&limit=1000&expand=author&expand=createdAt&expand=disabled&expand=gated&expand=private&expand=lastModified&expand=pipeline_tag&expand=safetensors&expand=sha&expand=tags&expand=siblings) | 1 | 1 | 6 | 6 | 0 | 6 |
| [tencent](https://huggingface.co/api/models?author=tencent&limit=1000&expand=author&expand=createdAt&expand=disabled&expand=gated&expand=private&expand=lastModified&expand=pipeline_tag&expand=safetensors&expand=sha&expand=tags&expand=siblings) | 4 | 1 | 14 | 4 | 4 | 0 |
| [baidu](https://huggingface.co/api/models?author=baidu&limit=1000&expand=author&expand=createdAt&expand=disabled&expand=gated&expand=private&expand=lastModified&expand=pipeline_tag&expand=safetensors&expand=sha&expand=tags&expand=siblings) | 10 | 10 | 5 | 3 | 3 | 0 |
| [ByteDance-Seed](https://huggingface.co/api/models?author=ByteDance-Seed&limit=1000&expand=author&expand=createdAt&expand=disabled&expand=gated&expand=private&expand=lastModified&expand=pipeline_tag&expand=safetensors&expand=sha&expand=tags&expand=siblings) | 3 | 3 | 0 | 0 | 0 | 0 |
| All | 96 | 82 | 119 | 87 | 40 | 47 |

[Results by account](publishers.json) include coverage and creation quarters. Listings with permissive tags rose from **82 to 87**, but their share fell from 85.4% to 73.1% and the number of accounts contributing them fell from **12 to nine**. Six of the eight other accounts had candidates in multiple creation quarters in 2026. All four original publishers did too.

This comparison conditions on listings still visible around December 25, 2026 UTC. The 2026 year is incomplete. Tags can change later and creation dates can precede release by months. Several variants can share weights or a base model. Indeed the license file for [an inclusionAI release](https://huggingface.co/inclusionAI/Agent-Venus-125BA6B/raw/bd86ac0f7238102bee291d7cc6e6057868b6cf92/LICENSE) bears the Qwen license title. Neither a new repository nor a different account establishes independent training, ownership or control of the underlying model. Treat changes in shares as descriptive. Current visible catalogues could omit an entire private successor series.

## Read what a tag points to

This follow-up is exploratory. For all 119 positive 2026 records [publishing.py](publishing.py) locates the exact revision. For 47 there was no listed file with *licen* in its name. The card's license field matched its tag, a check of repeated metadata only. Examples include [MiMo](https://huggingface.co/XiaomiMiMo/MiMo-V2.5-Pro-Base/raw/58a95bf3be098abcbe87a5646565d6f4eaa072a4/README.md) and [Step](https://huggingface.co/stepfun-ai/Step-3.7-Flash/raw/5f6244077ac62e04eec3f320501ff8c2b293373a/README.md). For 72 others we obtained the separate text. The comparison is limited to case and whitespace folded bodies.

- 27 match the [SPDX MIT text](https://raw.githubusercontent.com/spdx/license-list-data/main/text/MIT.txt) from the permission paragraph to the end. Compare [LongCat](https://huggingface.co/meituan-longcat/LongCat-2.5/raw/60032d966e6369b822f0e61d2eff01368d38b111/LICENSE).
- 13 match [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0.txt) from the version heading through the end of its terms, omitting the appendix. Compare [Agent-Venus](https://huggingface.co/inclusionAI/Agent-Venus-35BA3B/raw/f24ab44072b4ab86b52c4c4ea2d2571aaf64b403/LICENSE) and [ERNIE Preview](https://huggingface.co/baidu/ERNIE-5.5-Flash-Preview/raw/32b76b6af10728554292bfc0f53e5dbb827109b4/LICENSE). Headers, other agreements and the scope of files covered require separate review.
- 32 carry another license tag and a separate text. We do not translate that count into a commercial prohibition. [MiniMax M2.7](https://huggingface.co/MiniMaxAI/MiniMax-M2.7/raw/0a6536713b0b03f3be97494e5cf8d22f668a3164/LICENSE) calls for prior written authorization for commercial use. [M3](https://huggingface.co/MiniMaxAI/MiniMax-M3/raw/8f11016727d9e05be3ca12d45ce8ad88ccb2bafe/LICENSE) describes notice and authorization under different conditions. [Tencent Hy4 Preview](https://huggingface.co/tencent/Hy4-preview/raw/705d81ee51566a186d645b74c974d642ef2828fe/LICENSE) includes Apache 2.0, while [Hy4 section 10](https://huggingface.co/tencent/Hy4/raw/d5189e504c89ca3bcf58a2d1b58e5a9f2ecdbe3d/LICENSE) adds conditions on certain service businesses. These are separate products. The [GLM comparison](weights.md#the-strongest-within-release-check) holds the listed weights fixed.

## Did the documentation rate fall?

**Yes, under a narrow test.** We [locked this comparison](terms-protocol.md) at `16f1a8e` before collecting the full set of older texts. Both lists of repositories, their file names and license tags, selected earlier examples and the full 2026 result were already known. The question was whether reading the earlier cohort's texts would support a decline in the rate, even as the number of permissive tags rose. [The frozen rule](terms_test.py) requires both a unique MIT or Apache-2.0 tag and at least one matching separate file. The 14 catalogue and reference digests are part of the rule.

| Creation cohort | Eligible | Tagged | No separate file among tagged | Different text among tagged | Matched text | Accounts with a match |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2025 | 96 | 82 | 36 | 2 | **44 (45.8%)** | 8 |
| 2026 | 119 | 87 | 47 | 0 | **40 (33.6%)** | 7 |

The [comparison](documentation.py) adds 44 earlier responses to the archive. There were no unread declared files in the comparison. Of 46 linked files two were already captured at identical URLs. These 46 files contain only 16 distinct byte strings. The two earlier exceptions explain the value of this extra check. [Kimi-Dev-72B](https://huggingface.co/moonshotai/Kimi-Dev-72B/raw/8791d7981945752a51f692d66f2bbfb3573c9722/LICENSE.md) mentions MIT subject to Qwen's agreement. [Qianfan-VL-70B](https://huggingface.co/baidu/Qianfan-VL-70B/raw/ac32d68631a40a50d9347a35cb28769c85893638/LICENSE) includes the MIT body followed by additional Llama terms. Neither passes the strict comparison. It would take a separate review to decide what uses are permitted.

[Exact results](documentation.json) give a **12.22 percentage point** decline. Let the observed share equal the tag rate times the fraction of tagged listings with matching text. Change each factor once in each order and average the two contributions. The tag rate accounts for 6.13 points and the within-tag match rate for 6.09. This is arithmetic. A change in how a license file is named or where terms are displayed could affect the second part.

**Does the mix of publishers matter?** Among the eleven accounts with a qualifying entry in both years, the pooled rate goes from 44/93 (47.3%) to 40/119 (33.6%). In that subset the same symmetric accounting, now summing account weight times account rate, attributes 7.12 points to the changing mix of listings and 6.58 points to changes within accounts. With one equal vote per active account in both years the mean rate still falls from 48.3% to 34.1%. Six rates fell, three rose and two tied. This is a second decomposition on a different population. Do not add it to the first.

### What if the missing texts were favorable?

Under a broader hypothetical screen let `x` of the 36 earlier and `y` of the 47 later tagged listings without a separate file qualify, leaving every other classification fixed. The later share catches up exactly if `96(40+y) ≥ 119(44+x)`. The 455 possible pairs of whole counts meeting the inequality all require

> **y/47 − x/36 ≥ 5/18**, about **27.8 percentage points**.

This is the *least possible* gap among reversals. It is attained at `x=26, y=47`. A gap of that size alone does not guarantee reversal for arbitrary counts. For continuous completion fractions the sharp minimum is 292/1071, about 27.3 points. The uncertainty exercise does not assume any probability distribution on completions, and 455 is not a frequency estimate. It covers documentation gaps, not deleted models or the rights attached to other agreements.

[RateComparison](../../proofs/ResearchLab/Economics/RateComparison.lean) proves the symmetric identity (`split`) and both orderings of missing-group size (`larger` and `smaller`). [Studies.Publication](../../proofs/Studies/Publication.lean) checks the observed ordering (`paired_share`), the continuous bound (`continuous`) and the integer minimum (`whole` and `attained`). [CheckLeverage](../../proofs/CheckLeverage.lean) reads the two cohorts' actual totals, matches and missing counts. The separate [test](test_leverage.py) enumerates the 1,776 pairs of whole numbers. The historical comparison says nothing by itself about who will release a new model.

## How confident can we be without independence?

The [forward judgment](weights.md) concerns at least two of four *producers* in 2027. A shared policy change could correlate their decisions. Let `m` be the expected count and `p` the probability of at least two. Without selecting a dependence structure the sharp answer is

> **max(0,(m−1)/3) ≤ p ≤ min(1,m/2)**.

A losing outcome contributes at most one. A win contributes between two and four. To realize the lowest mean at any `p` mix zero and two. To realize the highest mix one and four. Mix these two lotteries to reach any intervening mean at the same probability. [CountTail](../../proofs/ResearchLab/Economics/CountTail.lean) proves `bounds`, `between` and `sharp` for finite mixtures, any maximum `n` and threshold of more than `k` with `k < n`.

[Studies.Publication](../../proofs/Studies/Publication.lean) specializes to four (`two`). For illustration an average marginal chance of 60% implies `m = 2.4` by addition of expectations. The event probability can be anywhere from **7/15 to one** (`sixty`). Even identical individual chances are compatible with this example by assigning any realized count uniformly across subsets of that size. A probability strictly above one half is **forced by the average alone** exactly when the average exceeds 62.5% (`more_likely`). Neither 60% nor 62.5% is an estimate of future behavior. The historical panel supplies no guaranteed lower bound on the mean.

Score the prospective judgment on dated publication evidence. A surviving-listing screen is a weaker baseline. [Checks and inputs](README.md).
