# Does tracing labels uncover an equipment link?

Historical protocol, December 24, 2026. Lock before scoring. We know the [earlier computer study](../production-graph/brands.md), the source archives, the recall and aggregate imports. We have not inspected the selected cooling transactions. This is a deliberately narrow test of record retrieval, on familiar files.

## One primary prediction

Across both periods together **at least one other brand adds a lead and no eligible award has a qualifying listed model**. Both parts must pass. The first would justify following branding beyond the name fields. The second would demonstrate how much information still goes missing. Even an exact model token can refer to a specification. Purchase, receipt, factory, reliance and intent require additional evidence.

Use [CPSC recall 25-320](https://www.cpsc.gov/Recalls/2025/Midea-Recalls-About-1-7-Million-U-and-U-Window-Air-Conditioners-Due-to-Risk-of-Mold-Exposure), dated June 5, 2025, to fix [ten brands and 42 model strings](models.json). The notice reports one manufacturer and two production countries. It gives a crosswalk for these models only. Do not extend it to every item under a brand. The earlier observations predate the notice. The later ones may include remedial activity.

## Scope and counting rule

Use the Treasury Defense-awarded annual prime contract archives from August 6, 2026 in the [earlier lock](../production-graph/vintages.py). In FY2025 and FY2026 take October 1 inclusive to April 1 exclusive, positive federal obligations, product or service code 4120. Count distinct awards within each period. Require a nonblank award key and one stable recipient UEI on all selected actions, each UEI twelve uppercase letters or digits. Validate that selected transaction keys are present and unique. Do not sum overlapping awards across periods. A missing period, no eligible cases or a qualifying invented brand invalidates the run.

1. The name baseline checks the standard and raw recipient and parent fields, each separately, on any eligible action for that award. For names and brands use whole phrases in uppercase with punctuation and spacing collapsed.
2. For a lead require a listed brand besides Midea and an equipment term on the same eligible transaction description. Reject the exclusions in [the fixed rules](cooling_rules.py). Neither that brand nor Midea may occur in any of the four name fields on any eligible action of the award. The rule deliberately leaves ambiguous words like Keystone in play.
3. Independently search for a complete model token, ignoring punctuation and spacing within it and requiring nonalphanumeric boundaries. A following delimited suffix can still match a base token. No brand or equipment term is required. The same exclusions apply. Report excluded hits as well. Inspect any matches before making additional claims.
4. Report per-brand counts in order of names, descriptions, qualifying descriptions, qualifying awards absent from that brand's names. Compare LG, Daikin, Trane and Friedrich as visibility checks and two invented brands as pipeline checks. None can rescue a failed prediction.

The prediction digest and hashes of the scoring rules, product list, protocol and reused input readers are in [the lock](cooling-lock.json). Keep broader categories, origin codes, attorney links, subawards, manual follow-up and policy analysis exploratory. Publish only aggregate counts. Raw text, entity identifiers and locations stay private.
