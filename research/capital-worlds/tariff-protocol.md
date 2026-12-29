# Can electoral exposure predict the next round of Chinese tariffs?

Commit this protocol, then the prediction digest, before decoding either 2019 Chinese product annex. Follow the [inverse tariff study](tariff-choice.md#what-would-distinguish-the-stories). This is a retrospective transfer test. The published hypothesis, 2019 policy dates, headline counts and implementation history are already known. Files have been downloaded and hashed. We have seen 2018 outcomes, their fitted coefficients and candidate coverage. This is neither a blind discovery exercise nor a reproduction of Kim and Margalit.

## Decision and information

Washington publishes a proposal and a revised schedule. Beijing can choose different products and dates. In each product chapter give Beijing a fixed, unknown number of slots, one per targeted product group. If scores add, an optimal set cannot leave a higher score outside for a lower score inside. Assess these swaps conditional on the actual number of slots. This does not predict the budget, exemptions, rates, collections or escalation. Timing can be renegotiated. Consumers, importers and US voters may respond to an announcement even if it is later suspended.

As of August 22, 2019, use 2016 production geography and House results, 2017 trade and Chinese 2018 lists for scores. Use the US May proposal and August 20 revision only for a separate check across trade directions. Later data releases reconstruct historical inputs. We cannot reconstruct the private information set, including inventories, actual substitution offers, negotiations and exclusions. A product omitted for lack of an acceptable substitute is observationally different from our assumption of free choice.

## Menu and training

See the [ledger](target-inputs.json) and [extraction](tariff_inputs.py). Require positive 2017 BACI US exports to China, a unique six-digit manufacturing NAICS in the Census export concordance per HS6, and at least 20 covered establishments in at least five counties each in one 115th House district. Use literal six-digit codes across vintages. Count any listed national subline, once per group, excluding separate automotive reinstatement and unrelated measures. Training positives occur on at least one July, revised August or September 2018 Chinese list. No US list membership requirement. Equal codes in opposite directions can cover different goods.

One fit per specification. Standardize across the menu. For every listed versus unlisted pair in each informative two-digit HS chapter, fit a logistic ranking on the difference, with equal chapter weights, equal pair weights within chapter and ridge penalty 0.02 times half the squared coefficient norm. No tuning or refitting on 2019. Round scores and political shares to billionths before scoring. [Model and seal](tariff_rank.py).

- **Trade** uses log(1+x) for bilateral value in thousands of dollars and number of other supplying countries, largest other supplier share among alternatives (one if none), US share of Chinese imports and Chinese share of US exports, each by value and net tonnes with missing-weight indicators. Use value shares if any relevant quantity is missing or bilateral weight is nonpositive. Include log(1+mapped establishments) and fraction in whole counties.
- **Main** adds separate shares of establishments in Republican-held districts and in districts where the full-term winner took at most 55% of votes. Use the 2016 decisive race, combined votes for fusion tickets, and treat unopposed as safe. **Politics** also adds the share satisfying both criteria. Use whole counties only. **Split** recomputes all three using every mapped county, dividing equally across its districts. No update to the election measure after the trade war starts.
- Compare simple rankings by bilateral value, number of other suppliers and previous listing. The last is tied in history-matched comparisons.

## Outcomes and decision rule

Primary outcome is inclusion in either annex of China's August 23 decision No. 4. Compare listed and unlisted products **within chapter and the same binary 2018 listing status**. Score one for ranking the listed product higher, half for ties. Pool eligible pairs inside each chapter, then average chapters equally. Report coverage, pooled pairs, leave-one-chapter-out range and 5,000 chapter resamples with replacement (Python Random seed 301, sorted chapters, sorted replicates 125 and 4,875 counting from one). These are descriptive sensitivity checks. Products share industries and strategic decisions.

Require politics minus trade of at least one percentage point with a positive lower resampling endpoint to count as useful. Apply the same standard against main to credit the joint close-Republican feature. This is a research judgment. A failure leaves unchanged the possibility of political targeting elsewhere.

Secondary checks use the same scores for September annex 1 versus all others and September versus December-only within announced products. Attribute a shared HS6 to September for timing. Also drop history matching, and compare September fractions among named groups appearing only on the early versus only on the late revised US list, excluding shared timing. Record overlap and proposal revisions. No significance claims for these checks.

## Inverse check

On the primary comparisons, hold the trade score fixed and allow any common nonnegative bonus per unit of close-Republican exposure. Use the [existing interval calculation](tariff_choice.py) to test whether every listed product can weakly outrank every excluded one in each matched stratum. Count strictly lower trade scores with no higher exposure. Compute the best equal-chapter result even allowing selection of one common bonus after seeing the answers, including ties and zero. This is a hindsight bound on that family, never a forecast. Its failure could reflect an incomplete menu or misspecified trade scores. It cannot eliminate a broader political game.
