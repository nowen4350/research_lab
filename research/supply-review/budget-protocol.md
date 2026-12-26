# Which hundred markets should be checked before later bids are known?

The [first comparison](protocol.md) kept groups with at least five *later* solicitations. The [early queues](offer-results.json) lost most of their cases. A buyer cannot use that later filter. At equal cost per review we now test a rule on **100** groups selected entirely from the prior year. This is a separate historical transfer to FY2022 → FY2023, earlier in time than the motivating result.

## Seen and unseen

The FY2026 comparison, the 2024 and 2025 purchase data and the lab's prior October–March aggregate FY2023 work are known. September 2026 is especially thin. Neither April–September FY2023 bid rows nor their group outcomes have been inspected for this test. The FY2023 archive was already in the warehouse. FY2022 was requested from the same December archive series. Freeze the digest before extracting FY2023 results. The older years may share buyers, reporting changes and vendors with the motivating study. No claim of point-in-time forecasting.

## Test and fixed budget

Use the same award, product–industry, standalone selection, base action, reported offer and later duplicate filters as in the [first protocol](protocol.md), including its clarification. Earlier eligibility still requires ten positive award keys with unambiguous recipients. No requirement on later volume when choosing. Select 100 different pairs per rule. Require enough candidates for every rule. Break ties by ascending product and industry after the specified order. Use four lists.

- **Few winners.** Fewest distinct recipient IDs, then most prior awards.
- **Volume.** Most prior standalone solicitations with observed offers.
- **Fraction.** Highest prior one-offer fraction among pairs with at least five known solicitations. Then most known.
- **Repeat bidding.** Require at least 20 known standalone solicitations. Sort by descending (prior single offers + 2) / (known + 4), then most known. The four added observations and 20 cutoff are judgment calls to reduce the influence of small counts, not estimated priors.

A **review hit** means at least five later known standalone selections and a strict majority with one recorded offer. A miss includes a group that never reappears or has too little evidence. This is a yield of observable leads per fixed research budget. It does not code unobserved competition as healthy, nor does a hit establish a lack of qualified production. Count unknowns separately. Also compare whether any later solicitation had one offer, later coverage, and the range after reclassifying missing counts in either direction. Keep ties as misses.

Two tests. Repeat bidding must find at least 10 more hits per 100 than **each** of few winners and volume. It must also find at least five more per 100 than fraction. Report each decision separately. An underfilled queue leaves the test open. Show the same four frozen rules across FY2024–26 as descriptive comparisons only. Include a sensitivity omitting September from the outcome. No refitting.
