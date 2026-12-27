# Could a buyer keep the same model if a supplier left?

27 December 2026 UTC. Lock before collecting any endpoint responses in the two study groups. [Analysis](hosts.md)

## What was visible

I have seen the OpenRouter model directory, its open flags and family counts, the provider directory including country and data-center fields, some of the rankings page including two names and partial token data, packaging documentation, related abstracts, and examples from four Mistral or Cohere model pages. I know several named providers are listed under Singapore. The pilot records show alternate tiers and missing performance. No pilot is in the comparison. This is an out-of-sample descriptive test against a current catalog, followed by a separate timed check. Existing prices in the directory, authors' products and prior knowledge make a blind experiment impossible.

## Population

Use the downloaded public model directory, selecting every positive-price, open-weight, text-in and text-out ordinary ID without a colon from these fixed author namespaces. Some also accept other inputs. Keep tools and guard models. Keep every distinct canonical slug and use the link to that exact version. No inference calls, private credentials or purchased access. Provider identity is exact provider name from the directory at the start. Hold that mapping fixed, flag missing identities and treat missing headquarters as outside every positive country screen. The two group names identify familiar model families. They assign no legal nationality, ownership or residency to a particular endpoint.

* C includes qwen, deepseek, moonshotai, z-ai, tencent and minimax. There are 66 versions.
* U includes openai, google, meta, meta-llama and nvidia. There are 23 versions.

Sort by canonical slug. Query each endpoint listing once per pass with limited retries on missing data. Use UTC request times and response dates to check freshness. Missing source responses count as unknown. Preserve all versions in the main denominators and publish best and worst cases for unavailable files. Use 30 minutes or more between the end of pass A and the start of pass B, targeting an hour if feasible. A later request can return cached evidence. A distinct sampling window requires date evidence.

## What counts as an offer

Use a single text request with 4,000 uncached input and 1,000 generated tokens. Compare USD prompt and completion list charges, adding a per-request charge if present. No images, tool calls, mandatory extra reasoning, cache credit, enterprise discounts or other ancillary charges. Accept positive prompt and completion prices, nonnegative request charges, status zero, ordinary service tier (null), context of at least 5,000 and any reported prompt and completion limits sufficient for this request. A missing specific token ceiling is unrestricted within context. A tag must identify the offer. The baseline is the cheapest such listing. Retain an offer as affordable at up to 125% of that baseline. Count each version once. Assess a separate performance screen using at least 99% last-half-hour uptime and median speed at least 20 tokens per second, counting missing measurements as unverified.

For a country exclusion count success only if some qualifying provider has a known headquarters outside the excluded set. Treat CN, CN plus SG, and US separately. For an inclusion use only the named headquarters. Do not classify any Singapore company as controlled by a Chinese entity on the basis of this experiment. A provider-level data-center field cannot place a model at a site. Prices, tags and lists differ from delivered service. A missing offer fails the positive criterion.

## Six calls on pass A

1. More than half the C versions have a US-headquartered ordinary offer, regardless of relative price.
2. Fewer than half the U versions have a CN- or SG-headquartered ordinary offer.
3. At least 90% of C keep an affordable offer outside CN.
4. Expanding that exclusion to CN plus SG reduces the share of C with an affordable offer by at least ten percentage points.
5. More C versions retain an affordable offer after removing US providers than after removing CN plus SG providers.
6. Under half of C have affordable offers with two distinct providers both meeting the performance screen.

Compare shares with exact arithmetic. The six thresholds and the workloads are judgments. Also record unpriced failures, direct dependence on the cheapest provider, differences by author, exposure at no price cap, and whether the tested split is a headquarters or a physical split. Do not weight the main test by usage, or infer user nationality from the author.

## Timed check

Commit the pass-A digest of selected routes before requesting any pass-B outcomes. An order includes one canonical model, fixed token limits and the 125% ceiling based on the ordinary price in pass A. Choose among all affordable pass-A offers with identified providers. A route is the provider name and full tag at that slug. Break ties by provider name, tag and quantization after comparing price. If tied after that, keep the first equivalent listing.

* Cheapest ordinary offer.
* Best reported half-hour uptime, breaking ties by known higher median throughput, then cheaper and the same ties. A missing measure ranks last for that field.
* Cheapest offer and the cheapest affordable offer from any other provider.
* Cheapest offer and the cheapest affordable offer with a different known headquarters, requiring both headquarters known.

An empty set fails. If the first provider lacks a known headquarters the fourth policy keeps only the first. The primary result is the fraction with at least one selected route still listed as ordinary, affordable under the **old** ceiling and reporting at least 99% last-half-hour uptime in B. Report listing alone and the stricter speed test separately. No newly chosen routes after seeing pass B. The buyer can observe which of a reserved pair works. No capacity is actually reserved.

I expect the recent-uptime rule to beat the cheapest single choice strictly, the different-provider pair to recover at least two more versions than the cheapest offer alone, and the different-headquarters pair to recover at least as many as the unrestricted provider pair. Recompute with a common eligibility set and report coverage. Downgrade any comparison based on stale pages. These are predictions about public listings and reported history. Only paid execution and acceptance at the same service standard could verify true switchability.
