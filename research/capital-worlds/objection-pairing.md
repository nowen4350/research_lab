# When can the same producer make them all?

[Study](objection-supply.md) · [Expansion plan](objection-pairing-plan.md) · [Paired figures](objection-pairing.json) · [Forms and timing rules](objection-reconstruction.md#check-the-native-fields)

## Three different diameters

There is a small, unusually direct example of the distinction between **each** and **all**. Three stainless pipe requests posted July 2, 2018 have the same buyer, ten-digit product number, origin, posting and receipt days, one objector apiece and a production denial in the later archive. Outside diameter intervals on the three forms are pairwise disjoint. This challenges a story of literally repeated parts. It leaves open alternative sizes, a common procurement budget or no order at all.

The buyer asks for **1,500 metric tonnes each**, five deliveries, with 150 days to delivery. The same seller names the same city and state, enters **1,700 metric tonnes of annual plant capacity**, 65% utilization and a 100% timely share on each form. Its narrative repeats the full quantity in kilograms and challenges how large the claimed need is relative to prior demand. All three responses give 50 days to manufacture, 60 to ship from the order and seven in transit. The parties' extracted chemical and physical fields match, including blanks. Only two or three chemical elements per form have both endpoints. The seller reports no previous attempt or sale on the form's two-year question.

A fourth filing from this batch, with a different product number and two objections, has the same amounts and a fourth distinct diameter range. The [buyer attachment](https://downloads.regulations.gov/BIS-2018-0006-15855/attachment_2.pdf#page=1) was identical at all four public locations. It cites annual averages of 43,258 imported and 7,230 domestic tonnes in the wider market. The sum of 50,488 is close to the **51,000 t** entered as past consumption on each form. The implied 85.68% import share is close to each answer of 85% unavailable. The attachment offers a plausible explanation for those two numbers. Treating them as four independent purchase histories or individual market tests is hazardous. The forms list Japan with no positive country allocations. Even the two-year national import screen below permits the full quantities. We cannot identify individual imports.

### What exactly fails

Use one preemptive line with no opening stock, immediate access, free storage and perfect yield. A call means the buyer would actually ask for that much additional production. The stated rate is treated as sustainable on every subinterval. This assumption can fail with inventory, shifts, product-specific lines or variable production. Time starts at posting plus 30 days unless widened. Allow displacement of **all** existing work in the gross test. A separate illustration holds utilization at 65%, leaving 595 t/year. Neither utilization nor the plant response establishes future spare capacity.

For one plant the required annual rate is the maximum, over intervals, of 365 times the tonnes **wholly confined** to the interval divided by its length in days. The interval can start and end at job boundaries. For any set of jobs the union of their windows splits into disjoint intervals. Each component has enough time under this rate, so every flow cut holds. The [independent rate and flow checks](objection_line.py) compute both the binding interval and an attaining allocation.

| Reading of the clock | One order needs t/year | Three need t/year | Three at 1,700 t/year, maximum common call |
| --- | ---: | ---: | ---: |
| Give every order the entire 395 days from posting | 1,386 | 4,158 | 40.88% |
| Same start and one full year | 1,500 | 4,500 | 37.78% |
| Five equal deliveries beginning on the buyer's day 150 | 1,573 | 4,720 | 36.02% |
| Five equal deliveries beginning on the seller's day 67 | 2,190 | 6,570 | 25.88% |
| Manufacture everything by day 50 | 10,950 | 32,850 | 5.18% |

For both five-lot cases space deliveries from the first date through day 365, round fractional days later and require production 17 days before delivery. Those 17 are ten between manufacture and shipment plus seven in transit. The dates and equal fractions are hypotheses. In the buyer case even the last 1,500 t must be ready by day 348, which fits one order at gross. At the seller's first date 300 t must be ready by day 50, versus 233 t of gross capacity. Each order then fails on its own. A 50-day lead on a small first purchase could be entirely consistent with annual capability.

Even the most generous schedule rules out **two** full incremental calls at the common gross rate. Under the buyer clock the three can use at most 1,621 t collectively, or 567 t if the reported utilization persists. One 1,500 t program divided among the three sizes works in the gross case. They could also all fit at a sustained 4,720 t/year, or by sharing the work with qualified suppliers. These records establish neither a binding aggregate guarantee nor actual defaults.

A [separate check of the other 29 applications](objection-menu.md#bring-back-the-unopposed-applications) on the same posting day finds a sharp diameter pattern in the larger group. The 33 forms are technically distinct. They share the reported historical quantity.

**Unit check.** The [original objection form](https://downloads.regulations.gov/BIS-2018-0006-0003/content.xlsx) and [codebook, p. 2](https://quantgov-documentation.s3.amazonaws.com/Section-232-Tariffs-Codebook.pdf#page=2) label annual capacity `mt`. The request quantity is explicitly in kg. Read `mt` as metric tonnes. If the respondent had entered US short tons instead, the rate would be 1,542 t/year, providing only 1,470 t by day 348. Even the single full order would then miss by 30 t on the buyer clock, though it could still fit by day 365. Joint coverage would fall to 32.68%. A physical confirmation of units and which lines the rate includes is material.

## How the example was found

The [audit](objection_pairing.py) starts with every opposed request listing China posted through November 1 and all its objections. This is separate from the four-code slab census, which has zero China-listed requests. Add the missing buyer forms for the earlier 390 non-slab comparison links. The two collections overlap in eight links. The expansion attempted 2,578 new documents, recovered 2,366 standard workbooks, left 209 protected files closed and could not retrieve three. Together with the first capture it gives a denominator for missing, mismatched and partial answers. No causal or representative-sample interpretation follows.

On request i let q be its positive reported tonnes, u its buyer's unavailable proportion (`P35`), and s the largest verified timely proportion from a linked seller (`S70`). Match native reference, code and both amounts to the archive before using a pair. If time, location, technical and purchase terms and knowledge were identical, u + s should not exceed one. The minimum disagreement in tonnes is q times max(0, u + s − 1). Taking a maximum allows the sellers to refer to overlapping tonnes. For missing or unmatched answers vary the corresponding share independently from zero to one. This gives sharp endpoints for this index on the measured mass under that common interpretation. Unrecorded quantities are outside the bound.

| Opposed requests | Count | Both shares | Sum above one | Also current | Both 100% | Also no slower | Also same reported specs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| China listed | 971 | 763 | 762 | 483 | 298 | 45 | 3 |
| China alone | 619 | 448 | 448 | 329 | 220 | 44 | 3 |
| China plus others | 352 | 315 | 314 | 154 | 78 | 1 | 0 |
| Four slab codes, all origins | 423 | 402 | 402 | 268 | 268 | 11 | 0 |
| Fixed comparison outside China | 354 | 147 | 134 | 112 | 63 | 16 | 0 |

Rows count a request once if any one reply satisfies the whole screen. A supplied current answer requires `K22` yes without a substitution stem in `D74`. The screen cannot exclude every substitute or establish willingness to transact. Delivery requires numeric, ordered manufacture and ship times, nonnegative transit and shipment plus transit no later than the buyer's lead. Compare 24 named chemical elements, six dimensions, tensile strength, yield strength and hardness. Require carbon and positive geometry, no unmatched, reversed or incomplete intervals on reported axes and equality for the last column. An axis missing on both sides contributes no evidence. Methods, certification, specific end use and the interpretation of zero remain unresolved.

On China-listed applications 898 buyer forms and 1,174 of 1,261 replies were readable. 874 matched buyer percentages were usable, 872 agreeing with the later transcription to within 0.0000002. Only 917 replies supplied linked timely proportions. Broad disagreement is 396,361–544,590 t out of 564,479 t. Requiring current capability reduces the observed lower endpoint to 235,138 t. Requiring delivery as fast as the buyer's reduces it to 39,221 t, numerical compatibility to 536 t and additionally identical intervals for all 24 chemicals to 211 t. These last three steps retain **partial** answers.

Among the 298 fully opposing pairs of statements at request level, 144 requests have at least one reply with usable delivery times. Of **160** such replies, 150 exceed 56 days and ten meet that limit. Some dockets have both. The earlier form's eight weeks concern making the product. Competitive delivery and manufacture within eight weeks are different screens. The outcomes include 137 production denials, 97 incomplete denials, 40 pending and 24 approvals.

### A closer reading changes the conflict

One objector accounts for all 40 linked replies that pass compatibility and competitive delivery with any positive excess. They cover 39 requests from two buyers under one code. All list only China and all 39 have a negative answer on prior sale or attempt. Their terms are revealing.

- Three full disagreements cover 325 t, all production denials. Delivery is 77 days versus the buyer's 240. Only 12 of 24 chemical ranges are jointly filled. An additional 30 days still permits the seller to match the import lead. Requiring manufacture by day 56, explicit `K29` no on substitute capability or complete chemical ranges removes all three.
- The other 36 requests cover 248.186 t. Buyers say 85% unavailable and the seller 100% timely. Each requested mass is within **one kg** of three times its reported annual history. All 24 chemical intervals agree but 16 are zero pairs on every request. There are 27 distinct numerical profiles. Delivery takes 62 or 67 days versus 90. A 30-day extra qualification delay would eliminate this advantage. Production denials number 31, incomplete denials two and approvals three. One profile has mixed outcomes.
- The 36 explanations discuss foreign mother tube. The replies describe the final good as standard production. Local finishing with a foreign input could satisfy both descriptions. At the stated shipment counts the two groups separately need only 341 and 254 t/year on the seller clock. They do not supply a capacity contradiction.

Following the name with the LLC suffix found 93 public 2018 tubular requests. This is a name match. Of 77 in 730449, 74 were approved and three pending. Sixty-one of the 93 explanations mention hollow bar. None of the two checked narrative fields explicitly mentions mother tube, redraw or raw material. A [separate BIS decision, pp. 1–2](https://downloads.regulations.gov/BIS-2018-0006-202827/attachment_1.pdf#page=1) grants a 2019 request under the shorter name for Alloy 20 redraw material. It demonstrates the possible dual role. It does **not** link input lots to any 2018 finished order. The cross-over evidence is weaker than a bill of materials.

## Stress all objections by that seller

This last extension and the diameter example are exploratory, selected after the China audit. Check all 408 replies through the same date, adding 290 new documents and the 93 requests above. All 408 answer current and 100% in the supply fields. Require positive mass, a direct reference, both product numbers and kg across all sources and no substitution stem. The resulting 281 links name one city and state. Repeated filings on the same request agree on the rate and utilization. Count each request once, leaving **270 of 385**. A common location does not identify the number of lines.

For each filing allow annual production from an unknown start in the first 30 days after posting. Its window sits inside a 395-day interval and contains a 335-day interval. The first gives a necessary rate for any such dating, the second a sufficient one even without knowing the dates. All customers share one divisible production pool. There is no separate shipment cadence in this check.

| Calls offered to the pool | Requests | Face t | Rate range t/year | Maximum compatible consumption imports t | Rate range under import restriction |
| --- | ---: | ---: | ---: | ---: | ---: |
| All | 270 | 56,987 | 40,419–45,918 | 23,798 | 16,683–19,033 |
| Production denials | 184 | 25,307 | 17,602–20,002 | 19,902 | 13,972–15,940 |
| China listed | 161 | 13,300 | 10,628–12,319 | 6,111 | 4,623–5,358 |
| China listed, production denials | 138 | 4,091 | 3,121–3,605 | 4,091 | 3,121–3,605 |
| China alone | 98 | 11,020 | 8,887–10,332 | 3,830 | 2,999–3,534 |
| China alone, production denials | 75 | 1,810 | 1,380–1,578 | 1,810 | 1,380–1,578 |

The six reported gross rates span 1,700–20,000 t/year. Even crediting **one separate line at every distinct rate** sums to 39,000, below the 40,419 minimum. The records neither establish that partition nor rule out more equipment. Under a one-pool 20,000 gross ceiling, at most 49.5% pro rata can be called even in the widest case. Reserving just half that ceiling would further halve the limit. Taking only the largest request per buyer reduces the rate to 3,915–4,414. Keeping one maximum per buyer, code and technical profile still requires 31,992–36,394. Among production denials with one objector the range is 14,455–16,635. Dropping production denials of at least 900 t leaves 167 needing 4,352–4,909.

The [import restriction](objection_customs.py) allows the entire 2018 and 2019 US consumption quantity in the matching code and listed countries to go to these filers. For each interval maximize the permitted calls on jobs trapped in it via a country-to-request flow, then maximize annual density. These two maxima commute. One cannot generally apply the overall match fraction to every interval. With country names missing or unrecognized allow all origins, and admit unsupported product codes in full. An independent small exhaustive test checks this construction.

Under that severe restriction even the adversarial allocation fits at 20,000 gross throughout the tight windows. It could use **95.16%** of the pool. Reading 20,000 as US short tons gives 18,144 t/year, below the 19,033 needed for this guarantee. The 16,683 wider-window test still fits. At the 50% utilization reported with that rate, preserving that use need not permit the same guarantee. Imported tonnage cannot bound forgone demand, domestic purchases or a counterfactual import flow under different decisions. A slippage of code, source or date, a nontransferable production line, or proof of exclusive alternative purchases could change the result. The critical records are the buyer's common order limits and the producer's dated capacity by route with other work already committed.
