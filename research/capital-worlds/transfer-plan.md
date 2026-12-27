# Can measured loads be used as spare capacity?

27 December 2026 UTC. Third timed test on the same 89 model versions. See the [geographic protocol](hosts-plan.md) and [requests protocol](workload-plan.md). I have seen all first-window data, the missing speed issue, the first workload scores, the exact matching study and the resulting price and capacity curves. No second-window requests have yet been made. The data come from one weekend morning, from one reseller, with windows that may overlap and a field that counts requests used for latency monitoring.

## Frozen test

For each provider use the sum of matched 30-minute counts in first-window ordinary quotes, including offers beyond the 25% ceiling. Group C and U together for these diagnostics. Preserve zeroes. Commit a digest of the first counts by tag and provider, and of twice the provider counts, before requesting the second view.

Compare the same version and route, requiring observations in both periods and embedded update times at least 30 minutes apart. Rebase both sides on that common set so an incomplete record cannot create fake growth. Test the remaining population as a whole, then remove unchanged counts and the entire DeepSeek pilot version separately. The unit is a reported counter, with no adjustment for query length. No price ceiling applies.

1. More than 10% of providers with positive matched first-window use will report more than double that use in the second window.
2. At least 90% of matched second-window requests will fit beneath the doubled first-window totals by provider, with excess above the ceiling counted as a miss. Keep originally zero providers.
3. At those same first-window doubled limits, allow reallocation to any pass-A ordinary provider for the version. At least half the provider excess can be accommodated elsewhere. A baseline with zero excess makes this call unscored.

Fresh records condition on appearing twice. Report the number of versions and providers, change in exposure, time distribution and exact effective population. These tests can disprove measured traffic as a hard ceiling. Passing does not establish spare capacity for an actual disruption. Reapply the earlier withdrawal scenarios to second-window activity as a sensitivity check only.
