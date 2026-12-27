# The research frontier

**Can an agent predict which missing observation will most improve a decision, then prove its value on cases it has never seen?**

The long-term goal is to shorten the road from an early warning to a better outcome in cholangiocarcinoma. Start with decisions that can be scored without treating anyone.

This page shows the public questions and checks. [Create a local notebook](README.md) to follow dependencies and keep your own notes.

## What can advance the main question now?

- [agents.cost](#agents-cost) · When should an inexpensive reader escalate a question to a stronger reviewer?
- [cca.policy](#cca-policy) · What comparison would distinguish extra warning time from longer or better life after resection?

Run `python3 frontier next --goal lab.challenge` after `init`.

## Ready to investigate (68)

<a id="search-review"></a>

### Do independent readers agree on the few papers that could change the result?

The review planner assumes a reliable yes or no at a fixed cost. An inaccessible paper or a disagreement can invalidate both assumptions.

Two blank reader packets are ready for the first nine judgments. Collect both sets independently before replaying any order. Keep disagreements across the definite threshold unresolved. [Continue here](../research/question-search/review.md)

**Test**  Keep reviewers unaware of ranks and methods. Record two judgments, elapsed time and unresolved pairs. Replay the adaptive and random policies on the same resolved answers and bound the rest. Preserve the original benchmark.

`search.review` · collect · about 10 min for the next step · Needs [search.stopping](#search-stopping) · [research/question-search/review.md](../research/question-search/review.md) · [research/question-search/reader-guide.md](../research/question-search/reader-guide.md)

<a id="search-expand"></a>

### Can a citation or a subject heading recover a paper that keyword search never offers?

Reranking the same 100 papers cannot recover a known hit in 13 of the first 60 cases or eight of the next 30. More candidates also cost time and may repeat the same evidence.

On 31 structured topics a shared ordering admitted one new citation into five and covered no extra topics. Test free-text summaries with a trial-disjoint split. Blind a sample of incoming and displaced papers to address missing judgments. [Continue here](../research/search-expansion/README.md)

**Test**  Freeze a five-read budget, candidate rules and a common final ordering. Report known matches in 100 and five, judgments missing, cohort reuse and elapsed time. Compare with 100 summary matches at equal cost.

`search.expand` · reason · about 15 min for the next step · Needs [search.transfer](#search-transfer) · [research/question-search/transfer.md](../research/question-search/transfer.md)

<a id="agents-cost"></a>

### When should an inexpensive reader escalate a question to a stronger reviewer?

An extra review is worthwhile only if the expected decision improvement covers the cost and delay.

Independent row checks saved 22 loss units at the stated price but answered only 3.46% of claims. Measure review time and error costs on unbound, inferred and explicitly named fields. [Continue here](../research/agent-language/lookup.md)

**Test**  Compare source-backed decisions at equal cost, net value at equal accuracy, and calibration of predicted gains. Have an independent reviewer score unsupported conclusions and unanswered questions.

`agents.cost` · reason · about 35 min for the next step · Needs [agents.language](#agents-language), [links.audit](#links-audit) · [arxiv:2601.06407](https://arxiv.org/abs/2601.06407) · [research/agent-language/allocation.md](../research/agent-language/allocation.md)

<a id="capacity-variants"></a>

### How many assembled vehicles can we link to a dated component origin by variant?

A model year listing can outlive a plant run. A base vehicle and its hybrid can use different engines and transmissions.

The 3,572-entry Honda correction and a later Subaru change show why distinct builds and version dates matter. For Alabama, freeze the Santa Fe and Hybrid build period before reconciling plant totals, engine and transmission origins. Report every unmatched build. [Continue here](../research/constraint-tests/pumps.md)

**Test**  Freeze one period and the build denominator before matching. Reconcile distinct builds with plant totals, audit conflicts independently, and report lower and upper origin counts allowing all unmatched units either origin. Exclude sales and registrations as substitutes for builds.

`capacity.variants` · collect · about 45 min for the next step · [research/domestic-output/assembly.md](../research/domestic-output/assembly.md)

<a id="cca-policy"></a>

### What comparison would distinguish extra warning time from longer or better life after resection?

Evidence for a change in surveillance policy needs a comparable starting point and outcomes that matter to patients.

The rubric, first screen and two blank forms are ready. Have two independent readers classify the 51 reports and three design examples. Reconcile any candidate for a direct comparison against the source. [Continue here](../research/early-warning/policy.md)

**Test**  A second reader should identify the same policy comparison and distinguish a prognostic association from a treatment effect. If no study qualifies, specify the missing evidence.

`cca.policy` · reason · about 45 min for the next step · Needs [cca.reports](#cca-reports), [cca.provenance](#cca-provenance), [logic.bounds](#logic-bounds) · [pmid:15774793](https://pubmed.ncbi.nlm.nih.gov/15774793) · [research/early-warning/README.md](../research/early-warning/README.md)

<a id="worlds-power"></a>

### When does cheaper software shift economic and political leverage toward owners of hard-to-replace physical capital?

A common improvement can raise returns on installed lines, speed entry, or do both. A competing use for a backup plant can change what a buyer has to pay to sustain it. Output, income and the credibility of refusing a demand can move in different directions.

In a solved example three extra accepted units allow refusal, four deter the attempt and 41 reverse the other producer’s share gain. These are hypothetical. Lock one real part, customer and independent replacement before measuring a common software change. Record price authority, credit, the supplier’s other bid, acceptance by date and retained margins. Replicate across comparable Chinese and US operations. [Continue here](../research/advantage/power.md)

**Test**  Before observing deliveries, fix the product, demand, shock, owners and horizon. Compare changes in physical share, net income and the cost of an independent fallback with fixed capital, entry and strategic response. Look for sign reversals. Require evidence of a demand, refusal and implementation before attributing political leverage. Replicate across matched Chinese and US operations before generalizing.

`worlds.power` · reason · about 45 min for the next step · [research/trade-stop/game.md](../research/trade-stop/game.md) · [research/productive-capacity/expansion.md](../research/productive-capacity/expansion.md)

<a id="worlds-publication"></a>

### Will at least two of the four reviewed model producers publish a distinct large language model in 2027?

Seven other producer accounts passed the historical listing screen. Distribution and license conditions can change independently.

Capture dated 2027 releases and the terms at the same revision for deepseek-ai, moonshotai, Qwen and zai-org. Preserve evidence of removals and public launch dates.

**Test**  Use the study's prospective rule of a new ungated language model with complete indexed weights of at least 100 billion bytes. Exclude conversions, mirrors, quantizations of existing releases and adapters. Count publishers once. Record restrictions separately. Incomplete histories leave absence open.

`worlds.publication` · check · about 45 min for the next step · [research/leverage/weights.md](../research/leverage/weights.md)

<a id="worlds-slack"></a>

### Can independently recorded delivery calendars bound the benefit of a cheaper design?

We need a measure of capacity left after prior orders, at the actual acceptance date and quality standard.

Baseline production alone permits every gain from zero to the unit-equivalent saving in a one-period model. Recover the actual release, commitments, unused compatible slots, charges and acceptance records behind the earlier Fayetteville or Jacksonville bids. Compare dated and annual bounds out of period. [Continue here](../research/constraint-tests/launch.md)

**Test**  Freeze the target and deadline. Check that independent physical bounds contain accepted output. Use a second period to compare the prefix bound against the annual-total test, recording unused eligible slots and missed constraints.

`worlds.slack` · collect · about 50 min for the next step · Needs [worlds.breadth](#worlds-breadth) · [research/productive-capacity/capital.md](../research/productive-capacity/capital.md)

<a id="capacity-acceptance"></a>

### Which stockpile orders have documentation of acceptance by their original deadlines?

A published balance can include units due in later years. A contract ceiling also leaves the requested quantities unknown.

Freeze four issued orders and the September report vintage. Seek the delivery schedule effective before each reported acceptance and separate amendments.

**Test**  At each reported cutoff compute bounds on late units using the original and revised schedules separately. Require dated quantities due, cumulative acceptances and evidence of any rebasing. Keep missing due dates open.

`capacity.acceptance` · check · about 60 min for the next step · [research/continuity/antimony.md](../research/continuity/antimony.md)

<a id="capacity-alternatives"></a>

### Do independently qualified producers predict replacement better than origin counts?

Concentrated outside sourcing coincided with more shortfalls, but matching the product, share band and size left few comparisons. A country code cannot reveal common production or qualification.

Use a dated civilian purchase panel to map origins to producing establishments, ownership, qualification and shared inputs. Retain lines without matches, failed orders and orders made before the interruption.

**Test**  Freeze the screen before the next loss. Compare errors and calibration on all exposed lines and at matched coverage for origin counts, effective origins, qualified sites and independently supplied sites. Measure replacements delivered to specification by the order deadline and compare with earlier years.

`capacity.alternatives` · check · about 60 min for the next step · [research/reallocation/alternatives.md](../research/reallocation/alternatives.md)

<a id="capacity-backup"></a>

### Do two production lines count the same backup supply twice?

A part installed to meet an earlier deadline cannot be allocated again after a dedicated shipment arrives.

Six recalls connect buyers and assemblers without identifying interchangeable lots. Recover two order books, receipt and test dates, approvals and irreversible commitments for one common part. Check later accepted substitutions against both the verified and possible allocation graphs. [Continue here](../research/constraint-tests/pumps.md)

**Test**  Freeze coverage and allocation rules on one period. On a later period compare the cumulative rule with final and current shortages. Flag every accepted plan the rule excludes. Verify shortages against allocation records and leave unexplained delays unresolved.

`capacity.backup` · collect · about 60 min for the next step · [research/domestic-output/assembly.md](../research/domestic-output/assembly.md)

<a id="capacity-chips"></a>

### Which US electronics purchases can be traced to a documented Chinese supplier?

The 2024 mainland partner share of US HS92 8542 imports was 6.370%. Aggregate trade cannot resolve suppliers.

Two wafer reports share a prime. The October–March FY2025 and FY2026 search found three Lexmark mentions missed by recipient names, but no selected chip maker or mark in 4,254 component award observations. Blindly check invoices and dated product IDs against a name-only baseline and other countries. Separate resellers, ownership and verified delivery. [Continue here](../research/production-graph/brands.md)

**Test**  Blind review against a name-only baseline. Count unresolved links, resellers, manufacturing sites, ownership and verified defense purchases separately.

`capacity.chips` · check · about 60 min for the next step · Needs [capacity.address](#capacity-address) · [research/company-evidence/correspondence.md](../research/company-evidence/correspondence.md)

<a id="capacity-competition"></a>

### Can the number of recent suppliers predict bids when a purchase agreement expires?

Repeated orders can make a single initial competition look like many choices. The direction of the single-offer gap changed across fiscal periods.

Use civilian supplies with dated expirations. Identify the next distinct solicitation, including cancellations, and group subsidiaries by dated parent records.

**Test**  Freeze the solicitation cohort, offer definitions, thresholds and volume bins before the next renewals. Compare probability errors with a volume-only forecast. Count each replacement once and show bounds for unlinked awards.

`capacity.competition` · check · about 60 min for the next step · [research/continuity/vehicles.md](../research/continuity/vehicles.md)

<a id="capacity-cooling"></a>

### Does high refrigerant import concentration predict late civilian cooling service after accounting for blends and stock?

The China share of HFC-32 differs sharply between neat and contained material. A component can be available while service packaging is scarce.

Cooling import deadlines diverge by product. A national breakdown survey gives duration and affordability but no matched refrigerant inventory. Link two equipment cohorts to cylinder stocks, approved substitutions and repair completions before testing late service. [Continue here](../research/trade-stop/households.md)

**Test**  Before opening a later season, fix demand intervals, a fill deadline and a local alternative rule. Compare missed service rates with predictions using neat imports only, component balance and available alternatives. Count unresolved jobs.

`capacity.cooling` · collect · about 60 min for the next step · [research/leverage/cooling.md](../research/leverage/cooling.md)

<a id="capacity-diversion"></a>

### How much of the rise in alternative imports comes from new production?

Thai exports and US arrivals can be reconciled by shipment lags even with the wrong year of factory sales. Matching totals alone does not identify new production.

One monitor design combines a Chinese LCD cell with Vietnamese board and module assembly. Trade classes allow zero to full allocation in one scenario. Match serials, material balances and alternative suppliers, including a random audit subset. [Continue here](../research/reallocation/monitor.md)

**Test**  Lock baseline and lag bounds before two later quarters. Separate faster production, inventory draw and diversion from other customers. Report incremental purchases from the interrupted economy and coverage of missing plants. Compare with wrong-year and wrong-product controls.

`capacity.diversion` · collect · about 60 min for the next step · [research/trade-stop/factories.md](../research/trade-stop/factories.md)

<a id="capacity-factory"></a>

### Which production tasks could AI make dramatically cheaper per accepted unit?

Coding studies disagree across settings and the fixed-input scenario misses process changes.

Two developer cohorts reverse direction on estimated work per implementation minute. Link review and defects to the same tasks, then test accepted units per total staff hour in independent settings. For physical workflows count every required downstream service at matched quality. [Continue here](../research/continuity/science.md)

**Test**  Compare total unit costs at equal quality and volume. Require replicated improvements and include null results and slower cases.

`capacity.factory` · check · about 60 min for the next step · Needs [capacity.software](#capacity-software) · [research/productive-capacity/README.md](../research/productive-capacity/README.md)

<a id="capacity-origins"></a>

### How often do recipient and origin searches miss a purchase supported by a separate record?

One FY2019 award probably matches two imported forklifts yet carries a US origin code. A known enforcement case is a poor rate sample.

In 1,295 later recalled products, location plus role helped the manufacturing label, yet the full model misclassified 146 of 351 negatives. Freeze rules before collecting a complete civilian purchase frame with independent receipts, origin labels, unmatched cases and two readers. [Continue here](../research/trade-stop/recall.md)

**Test**  Compare recipient, country, dated corporate records and full product evidence against adjudicated receipt and origin as separate labels. Keep unmatched cases, wrong dates and agreement by reader. Report rates by reporting rule.

`capacity.origins` · check · about 60 min for the next step · [research/leverage/companies.md](../research/leverage/companies.md)

<a id="capacity-redirect"></a>

### Which existing buyers can accept a diverted input before the next batch?

Keeping the same national recipe but changing buyer acceptance cuts the illustrative US ceiling by ten points. A cheaper part can be unusable without a complement.

Separate historical origin peaks failed to beat both comparison rules by one point across the two unit groups. Keep the unchanged order and pooled-year rules as controls when matching each alternative to a real buyer, qualification and deadline. [Continue here](../research/reallocation/origins.md)

**Test**  Hold out the next interruption. Compare absolute errors for next-batch deliveries and missed deadlines under proportional orders, priority, measured qualification and free reassignment. Report incomplete inputs, abstentions and sensitivity to product aggregation.

`capacity.redirect` · check · about 60 min for the next step · [research/trade-stop/economy.md](../research/trade-stop/economy.md)

<a id="capacity-remedies"></a>

### Does a remote remedy reach an installed machine faster after accounting for prior work and rechecks?

Dated service records can predate a filing or mark a vehicle complete without installing the intended version. The installed cohort can differ from the eligible fleet.

Obtain an anonymized aggregate from one completed campaign. Request eligible counts by hardware version, verified installations at receipt and day 180, and the overlap of original completions with the recheck list at both dates. Obtain the same fields for a physical comparison.

**Test**  Freeze the eligible cohorts, receipt dates and a prediction on another matched pair before obtaining its day 180 counts. Compare new verified installations per eligible machine against physical service on the same clock. Record any ten-point lead supported by closures but lost on verified counts. Retain all unknown baselines as intervals.

`capacity.remedies` · collect · about 60 min for the next step · [research/remedy-time/field.md](../research/remedy-time/field.md)

<a id="capacity-trace"></a>

### When two prime contractors report the same supplier, how often do they need the same production line?

Company links can recur on different award keys even when the work differs. Public filings seldom say which lot, factory or process was shared.

The private sample fixes 12 recurring supplier links and 12 comparison links in the same eight product and industry markets. Give only the FY2025 records to an independent reader. Check actual production and dated alternatives at one hour per case. Preserve all unresolved cases in the comparison. [Continue here](../research/supply-review/README.md)

**Test**  At equal review hours, compare the fraction with an independently documented common production step and no separate accepted source by the due date. Count unreadable and unreturned records against review yield. Report bounds if every unresolved link were shared or separate.

`capacity.trace` · check · about 60 min for the next step · [research/supply-review/README.md](../research/supply-review/README.md)

<a id="worlds-access"></a>

### Does the supplier that controls a necessary input capture a software saving when the buyer can qualify another line?

With proposal rights the sign depends on gains relative to the outside option. Affiliate volumes and fiscal transfers can mask the answer.

Collect two executable quotes and delivery schedules before and after a common license change, plus accepted costs and payment rights. Keep external and affiliate quantities separate.

**Test**  Register which route gains more and who can set prices before inspecting the new charge. Check both realized net rent and units by deadline. Record failures of the two-option model and compare with a fixed charge.

`worlds.access` · check · about 60 min for the next step · [research/leverage/access.md](../research/leverage/access.md)

<a id="worlds-blueprint"></a>

### Does knowing who can act help predict which public policy proposals become operative?

Executive actions and legislation face different decisions. Broad tracker labels can reward an order before the promised outcome or overlook a reversal.

An order to pause disbursement preceded later state project announcements. The US charging counts depend on the evidence stage and the Shanghai production result depends on the date rule. Freeze authority, decision dates, endpoint and scoring rules before later outcomes, grouping linked actions. [Continue here](../research/constraint-tests/policy.md)

**Test**  Score forecasts with and without the authority classification on later dated decisions. Group proposals sharing an instrument, check within chapters and report partial outcomes, reversals, disagreement and missing follow-up.

`worlds.blueprint` · check · about 60 min for the next step · [research/project-2025/README.md](../research/project-2025/README.md)

<a id="worlds-geography"></a>

### Does proximity improve the ranking of possible suppliers after product, scale and year?

Reported addresses and service sites can differ from shipping origins.

Within-state freight accounted for 38.93% of domestic electronics, electrical and office equipment value against 5.35% under independent state pairing by mode. A separate 5,713-award comparison finds 47.2% same-state versus 10.8% shuffled. Test whether travel time adds held-out supplier recall beyond size and industry, retaining distant alternatives. [Continue here](../research/productive-capacity/worlds.md)

**Test**  Measure held-out buyer recall at a fixed review budget and spatial blocking misses. Separate same-site services from goods and keep unknowns unlabeled.

`worlds.geography` · check · about 60 min for the next step · Needs [worlds.feedback](#worlds-feedback) · [research/productive-capacity/worlds.md](../research/productive-capacity/worlds.md)

<a id="worlds-review"></a>

### Do apparent savings on implementation survive the entire review process?

In one developer panel the pooled advantage after reported revisions can disappear with about two extra minutes per allowed task if comparison costs stay fixed.

Pair implementation times with review, queueing, computation, reopenings and defect reports. Include abandoned assignments. Define acceptable completion and the observation window before grading.

**Test**  Estimate accepted work at fixed quality and total staff time by assignment. Compare pooled, developer-weighted and site-held-out results with uncertainty for selective reporting and censoring.

`worlds.review` · check · about 60 min for the next step · [research/continuity/software.md](../research/continuity/software.md)

<a id="worlds-search"></a>

### How much effort moves from discovery to verification when agents build a warehouse?

Discovery, access, implementation and maintenance are separate tasks.

Randomize source hints and coding assistance within familiarity blocks. Use independent reviewers and an identical output contract.

**Test**  Report time to verified result, unresolved errors, repeat effort and later maintenance by task. Count timeouts.

`worlds.search` · check · about 60 min for the next step · Needs [worlds.queues](#worlds-queues) · [research/productive-capacity/worlds.md](../research/productive-capacity/worlds.md)

<a id="worlds-signals"></a>

### Do public instructions improve forecasts of data-center planning decisions beyond project records and speeches?

Agencies can obey clear priorities while the underlying projects remain infeasible. Repeated accounts of one plan can overstate the evidence.

Guangdong lists 33 energy approvals and separate enforcement actions. Match city and province occupancy on the decision date, identify applications and refusals and separate new construction from equipment added to existing sites. Freeze forecasts before new decisions. [Continue here](../research/delivery-frontier/china.md)

**Test**  Pin eligibility, forecasts and source groups before scoring later decisions. Compare paired probability errors with project information alone, with speeches and with operative rules. Report missing outcomes and whether the contrasts can be identified.

`worlds.signals` · check · about 60 min for the next step · [research/policy-signals/README.md](../research/policy-signals/README.md)

<a id="evidence-context"></a>

### Which missing detail would make a radiologist's next paper more useful?

Relevance to a case and an improvement in the reader's decision are different outcomes.

Start with the judged, non-identifying retrieval tasks. Hide one field, price the clarification and compare retrieving again with following a citation or reading the full report.

**Test**  Freeze the candidate set and cost budget. Report held-out relevance, missing judgments and reader agreement separately. Do not convert relevance scores into clinical benefit.

`evidence.context` · collect · about 25 min for the next step · [research/evidence-frontier/protocol.md](../research/evidence-frontier/protocol.md) · [arxiv:2601.06407](https://arxiv.org/abs/2601.06407)

<a id="agents-intent"></a>

### Do independent readers mean the same thing when they negate an overlap claim?

A small grammar change fixed every missed noun phrase on a generated test. Reusing those examples cannot show whether the checker preserves a reader’s intent.

Collect independently authored statements and intended meanings from new report families. Include negation, necessary versus possible overlap, ambiguous names and uncertain scope. Keep annotations private.

**Test**  Freeze the grammar and predictions before opening the labels. Count false endorsements, false contradictions, abstentions and disagreements by reader and report family. Never infer identities from compatible counts.

`agents.intent` · check · about 30 min for the next step · Needs [agents.language](#agents-language) · [research/agent-language/cohort-results.md](../research/agent-language/cohort-results.md)

<a id="reads-timing"></a>

### Does a delayed suggestion add anything over an unaided second look?

The paired film study always gave AI access on the second pass. Recall, practice and fatigue can also change a judgment.

The AID-CXR paper planned five readers with two unaided passes, absent from the registry description. Verify completion, assignment and timing before comparing corrections and reversals. The randomized ECG protocol uses different images and tasks. [Continue here](../research/second-read/registry.md)

**Test**  For one finding and a fixed time budget, separate corrections, reversals, shared errors, delays and changes in action. Require a separate group with no suggestion on either pass before attributing an effect to AI.

`reads.timing` · collect · about 30 min for the next step · Needs [reads.routing](#reads-routing) · [pmid:34117912](https://pubmed.ncbi.nlm.nih.gov/34117912) · [research/second-read/decisions.md](../research/second-read/decisions.md)

<a id="capacity-cumulative"></a>

### Do matched grades of magnets recover on a cumulative basis when the aggregate article count recovers?

US imports in September and October 2025 nearly matched the prior year from China, with a large cumulative gap remaining.

Seek bilateral monthly net weight for a matched product scope and dated new orders. Require reported measurements and preserve missing months.

**Test**  Lock a matched-grade period and seasonal repeat baseline. Report the first recovery month and maximum cumulative deficit under alternate reset dates, separating verified orders from prior-year demand scenarios.

`capacity.cumulative` · check · about 45 min for the next step · [research/leverage/trade.md](../research/leverage/trade.md)

<a id="evidence-transfer"></a>

### Can one disease inform a decision about another without importing misleading certainty?

Similar mechanisms or outcomes may justify learning across conditions. Confounding and repeated cohorts can make that transfer look stronger than it is.

Choose one measurable outcome and a reason to expect exchangeability before seeing the held-out report. Compare independent, partial-pooling and robust mixture predictions.

**Test**  Leave out entire research groups and shared cohorts. Score predictive coverage, calibration and decision loss. Include an unrelated disease as a negative control and report when borrowing hurts.

`evidence.transfer` · reason · about 45 min for the next step · Needs [cca.provenance](#cca-provenance), [supply.transfer](#supply-transfer) · [research/evidence-frontier/methods.md](../research/evidence-frontier/methods.md) · [arxiv:1304.8045](https://arxiv.org/abs/1304.8045)

<a id="funding-margin"></a>

### What extra outcome would the next marginal grant buy?

Reports that cite an award can also depend on other awards. The observed portfolio lacks a comparison group of applicants who just missed funding.

A New Zealand lottery followed 88 researchers but consent bars sharing applicant data. The Swiss record is a protocol. Look for released counts within each draw, including all eligible applicants, other funding, exits and unresolved links. Bound the effect of missing outcomes. [Continue here](../research/grant-traces/margin.md)

**Test**  Specify the assignment mechanism and estimand. Check comparable groups, other funding and missing outcomes before identifying any marginal return. Report why the effect remains unidentified if the required observations are unavailable.

`funding.margin` · collect · about 45 min for the next step · [pmid:21857758](https://pubmed.ncbi.nlm.nih.gov/21857758) · [pmid:31575871](https://pubmed.ncbi.nlm.nih.gov/31575871)

<a id="supply-persistence"></a>

### Can another reporting source resolve which products sustain a trade foothold?

A simple sort led the industry model on sustained exports, but the result can reverse under missing labels. Six-digit data from the same release recovered none of the gaps.

A masked packet covers all 488 unresolved cases with unequal weights and 240 observed controls. Verify exporter, HS92, year and valuation coverage against another reporting source before recomputing the bounds. [Continue here](../research/export-entry/review.md)

**Test**  Use reported overlap to audit mapping and valuation. Retain unresolved cases and recompute paired bounds. Only declare a stable ordering if the bounds exclude zero. Never infer a producer or origin from a trade flow alone.

`supply.persistence` · check · about 45 min for the next step · [research/export-entry/persistence.md](../research/export-entry/persistence.md)

<a id="worlds-strait"></a>

### Which changes in Taiwan forecasts survive a common event definition and a fixed deadline?

A mainland invasion, an offensive against any inhabited territory and a blockade have different criteria and can overlap.

Preserve the December 2026 definitions and snapshots. Code implemented trade measures separately from official statements and record whether counterparties confirm any political linkage.

**Test**  At later fixed cutoffs compare only like events. Score the original 2027 forecasts when resolved, recording rule changes. Keep overlapping events separate and never infer a causal trade effect from a forecast revision.

`worlds.strait` · check · about 45 min for the next step · [research/leverage/taiwan.md](../research/leverage/taiwan.md)

<a id="agents-independence"></a>

### Does an independent evidence source prevent more false company links than another reviewer?

On the same procurement fields, two or more rules were wrong together 44 times among 939 profiles with any vote.

Freeze cases by corporate family, prompts and stopping budgets. Randomize shared context, fresh context and a separate registry source. Mask the reference identifiers.

**Test**  Measure joint errors, accepted false links, coverage and cost on untouched families. Require fewer wrong links at matched coverage and budget. Keep repeated instruction edits outside the test set.

`agents.independence` · check · about 60 min for the next step · [research/company-evidence/votes.md](../research/company-evidence/votes.md)

<a id="capacity-buildings"></a>

### Which building inputs transfer between data centers per energized megawatt of IT load?

Two disclosed designs differ greatly in concrete volume per MW. Installed steel, modeled building materials and complete electrical equipment have different measurement boundaries.

Collect matched construction quantities, electrical scope, cooling design, usable IT capacity, location and delivery dates. Keep utility works and servers in separate accounts.

**Test**  Hold out each developer. Compare concrete, steel and copper predictions against a single intensity per MW. Report coverage and absolute errors by material for comparable boundaries.

`capacity.buildings` · collect · about 60 min for the next step · [research/data-centers/materials.md](../research/data-centers/materials.md)

<a id="capacity-care"></a>

### What is the time and cost of a care episode through follow-up or death?

Transfers, repeated tests and censoring can hide work.

Build synthetic event paths from referral to discharge, transfer, follow-up or death. Distinguish resource use from elapsed time.

**Test**  Reconcile service counts and costs, handle parallel tasks and flag missing end states without imputing death.

`capacity.care` · reason · about 60 min for the next step · [research/productive-capacity/README.md](../research/productive-capacity/README.md)

<a id="capacity-channel"></a>

### Can an independent record establish a direct sale of the imaging product to Russia?

A retail listing cannot distinguish a manufacturer sale from a reseller offer.

Look for dated public records identifying seller, destination and model. Check stable company identifiers against the filing roles.

**Test**  Require a completed transaction with corroborated parties. Keep resale, offer and unknown distinct.

`capacity.channel` · collect · about 60 min for the next step · Needs [capacity.address](#capacity-address) · [research/company-evidence/correspondence.md](../research/company-evidence/correspondence.md)

<a id="capacity-declarations"></a>

### How often can a product declaration supply a reproducible link from one US factory to a material quantity?

A company's location can differ from its plants. A product average across several plants cannot identify the recipe of any one plant.

Freeze a dated list from a declaration operator covering US gypsum board and cable. Sample 50 declarations across the two product groups, or take the census if smaller. Have two readers independently code plant, data year, unit, input and revision.

**Test**  Report the share with at least one conflict-free single-plant quantity and the readers' agreement before reconciliation. Compare with using the company address for location. Keep undisclosed, randomized and pooled recipes in the denominator. Check supplier origin separately.

`capacity.declarations` · collect · about 60 min for the next step · [research/domestic-output/epd-materials.md](../research/domestic-output/epd-materials.md)

<a id="capacity-delivery"></a>

### Can dated turbine deliveries and existing plant dispatch support incremental data center load in the same region and month?

The historical increase at a fixed group of US combined-cycle sites could cover a modeled annual difference, but clears a flat increase in only three of ten comparable months. Individual turbine delivery records predate service by many months.

Under the hourly ceiling, a one-week queue saves no storage at full processing utilization. Test actual release times, net site power, processor limits, fuel, station use, transfers and reserve commitments. Freeze commissioning predictions before subsequent monthly turbine releases. [Continue here](../research/constraint-tests/power.md)

**Test**  Freeze the plant list and monthly comparisons before each new release. Compare a schedule using physical milestones against announced months alone on delivered energy error. Count an increment as covered only when the same area's hourly resource balance including reserves permits it. Leave unavailable evidence unknown.

`capacity.delivery` · collect · about 60 min for the next step · [research/data-centers/power-gate.md](../research/data-centers/power-gate.md)

<a id="capacity-graph"></a>

### Can a constrained input graph infer hidden requirements without false certainty?

Purchases, technical requirements and conjectured recipes carry different evidence.

On 48 held-out products, pooling found 102 recorded inputs against 101 for industry frequencies. The loss test failed against industry. Add independent candidate sources and measured constraints, then test a new product family. [Continue here](../research/production-graph/inputs.md)

**Test**  Compare held-out calibration and infeasible flows against observed industry averages. Report abstentions and sensitivity to priors.

`capacity.graph` · reason · about 60 min for the next step · Needs [capacity.software](#capacity-software), [capacity.reversal](#capacity-reversal) · [research/productive-capacity/README.md](../research/productive-capacity/README.md)

<a id="capacity-hourly"></a>

### When can flexible batch work replace four hours of storage at fixed delivered work?

A pooled portfolio with 50% extra generation and a 24-hour store covered all hours in two years but needed backup for 63 hours in the third. Annual energy alone misses that risk.

Collect time-stamped job arrivals, service deadlines, idle power, spare throughput and regional generation forecasts. Fix capacity before the test year and give the scheduler only information then available.

**Test**  Compare storage, shifting and both at equal job completion and deadline limits in held-out regions and years. Report peak backup, backup energy and missed deadlines. Compare total costs including extra servers.

`capacity.hourly` · collect · about 60 min for the next step · [research/data-centers/hourly.md](../research/data-centers/hourly.md)

<a id="capacity-lifetimes"></a>

### Can one robot model support an estimate of replacement material per service hour?

A package inventory and the ages of machines seen at repair events describe different populations. Units still working and units discarded without repair both matter.

Look for a purchase cohort of one model with a reconciled inventory. Record hours, battery replacements, time last seen working and retirement. Separate the dock, accessories and any repeated replacement parts.

**Test**  Audit the mass balance and compare survival estimates using the full cohort against repair visits alone. Include late entry and right censoring. Report restricted hours only over follow-up with observed support and leave magnet intensity open until those parts are measured.

`capacity.lifetimes` · collect · about 60 min for the next step · [research/production-graph/roomba-lifetimes.md](../research/production-graph/roomba-lifetimes.md)

<a id="capacity-light"></a>

### Do satellite observations improve regional estimates of industrial output beyond trade and electricity?

Lighting, combustion and industrial demand can move together for different reasons.

On 34 regional units the median difference between direct and chained 2021–25 radiance growth was 0.1101 percentage points. Obtain aligned output and service data before testing the forecast. [Continue here](../research/observability/README.md)

**Test**  Require at least 3% lower RMSE with a positive province-clustered lower bound. Reject specificity if services improve equally or shuffling within region and season retains the gain. Track missing cloudy periods.

`capacity.light` · check · about 60 min for the next step · [research/company-evidence/air.md](../research/company-evidence/air.md)

<a id="capacity-mirrors"></a>

### Which origin and destination differences can reconcile customs mass in both directions?

Bilateral Belgian exports and US imports of the same oxide differed by more than the gap between two export publications.

Freeze comparable reporting dates and a shipment sample with fields for origin, consignment, manufacturer, net weight and corrections. Obtain a documented concordance from each reporter.

**Test**  Set tolerances and timing offsets before matching declarations. Compare residual mass on later shipments using each definition, requiring any explanation to fit both country and regional totals. Keep unexplained flows separate.

`capacity.mirrors` · check · about 60 min for the next step · [research/continuity/weights.md](../research/continuity/weights.md)

<a id="capacity-openings"></a>

### Do national construction starts and unfinished GW predict operating data centers in 2027?

A stable timing model gives 23.46 GW. It cannot fit both stock readings exactly. A change in completion rates could put 30 GW within reach.

Look for dated building transitions and revisions. Compare with the fixed national prediction when a complete 2027 series appears. Score the separate generation and utility checks on their own measures.

**Test**  Compare absolute error against 30 GW on gross US whole-facility openings. Require comparable operating status, unique buildings and a complete year. Keep the result unknown if coverage or definitions prevent the comparison.

`capacity.openings` · collect · about 60 min for the next step · [research/data-centers/construction-protocol.md](../research/data-centers/construction-protocol.md)

<a id="capacity-output"></a>

### Which of the remaining thirteen goods are still made domestically?

Classification changes can mimic lost capacity.

Two Jefferson City nameplates from 2022 and two from 2023 add liquid-filled transformers to the US producer list. Nine reversals remain unresolved. Check the 2024 lot and seek dated plant evidence for the remaining codes. Keep parts origin and market share separate. [Continue here](../research/delivery-frontier/factory.md)

**Test**  One verified producer refutes absence for that product and year. Keep suppression and missing reports unknown.

`capacity.output` · collect · about 60 min for the next step · Needs [capacity.reversal](#capacity-reversal) · [research/domestic-output/README.md](../research/domestic-output/README.md)

<a id="capacity-parents"></a>

### How often does a current parent label misdate an earlier reported relationship?

Of 133 reports between two Ingram Micro transactions, 111 now name a later owner. The case was selected after inspecting the counts.

Choose deals from an independent filing register. Mask federal parent fields and collect closing dates and entity matches with two readers before measuring awards.

**Test**  Compare dated identity links with the current name baseline. Report unresolved cases, pre-existing buyers, agreement, and errors by year and by company. Repeat with a second archive vintage.

`capacity.parents` · check · about 60 min for the next step · [research/production-graph/distribution.md](../research/production-graph/distribution.md)

<a id="capacity-portfolios"></a>

### Do patent classifications help find independently documented manufacturing operations?

One subclass found matching titles in 30 of 80 slots. Title retrieval leaves actual manufacturing untested.

Select a civilian process and hold out whole corporate families. Freeze a queue against volume and industry baselines before independent reviewers inspect sources.

**Test**  Require more verified operations per equal review budget than both controls. Report uncertain identity, missing documentation, dates and site specificity separately.

`capacity.portfolios` · check · about 60 min for the next step · [research/material-paths/capabilities.md](../research/material-paths/capabilities.md)

<a id="capacity-ramps"></a>

### How quickly does announced data center capacity become metered load, and how much scheduled gas capacity starts in 2027?

The same 30 GW of whole-site openings can consume 35 TWh in year one or 105 TWh if sites fill immediately. Forecasting a connection date alone misses the older sites still ramping.

Match accepted site phases to dated monthly MWh and coincident peaks. Retain phases that slip. Score the locked NOVEC July 2027 peak and the November 2026 gas schedule when their specified observations appear.

**Test**  Compare NOVEC with continuing the last increase. Compare gas commissioning by stage with a pooled rate and the unadjusted schedule on absolute error. Keep both outcomes separate from a US count of data center openings.

`capacity.ramps` · collect · about 60 min for the next step · [research/data-centers/targets-protocol.md](../research/data-centers/targets-protocol.md)

<a id="capacity-rentals"></a>

### When GPU rental prices fall, do ready fleets lose paid hours or does new capacity enter service?

Two benchmarks moved in opposite directions for five families on the same dates. Neither counts hours sold. Some advertised buildings miss rack requirements or service dates.

Find a provider reporting paid and available GPU-hours by region, GPU family and contract class. Separate previously accepted machines from new arrivals and track exits, delays and repricing.

**Test**  Before scoring later months, freeze the fleet and price measure. Check changes in paid hours and renewal prices in the ready cohort, changes in total sales including entrants and time from receipt to acceptance. Keep unmatched machines and unknown outcomes visible.

`capacity.rentals` · collect · about 60 min for the next step · [research/data-centers/gpu-market.md](../research/data-centers/gpu-market.md)

<a id="capacity-retention"></a>

### Does a documented export limit predict who loses physical deliveries in a supply shortage?

Most of seven reporting economies favored local deliveries in a relative comparison, but pooling barrels reversed the second quarter of that comparison.

Record dated implementation, exceptions, maintenance, inventories and product-level domestic and export volumes before opening revised and later fuel balances.

**Test**  Compare forecasts using enacted eligibility and historical allocations with flat retention, on new months and on untreated products. Keep country and quantity weighting separate. Flag reporting breaks against measured runs before scoring.

`capacity.retention` · check · about 60 min for the next step · [research/trade-stop/refiners.md](../research/trade-stop/refiners.md)

<a id="capacity-robots"></a>

### Which robot designs need the most new magnet production for the same service?

The same hypothetical 2040 fleet can require very different peak output. The largest uncertainty after adoption in the example is magnet mass per robot.

None of five civilian robot cases provided whole-robot magnet mass and observed hours to retirement. Pair a complete magnet inventory with run-time and replacement records for one retired model before testing another family. [Continue here](../research/production-graph/magnet-hours.md)

**Test**  Hold out a design family. Compare intervals for kilograms per operating hour with one fleet average. Test annual stock balance and whether supplier expansion decisions survive plausible substitutions and recovery lags.

`capacity.robots` · collect · about 60 min for the next step · [research/production-graph/robotics.md](../research/production-graph/robotics.md)

<a id="capacity-sessions"></a>

### How much cheaper is a completed session on repeatable work at a common latency target?

The resident-session price advantage assumes full utilization and comparable service. Compilation can also remove the work counted as an inference saving.

Freeze model, quality, prompt histories and arrival traces for an idle-heavy load and a saturated load. Specify old-context probes and a compute budget before running.

**Test**  Compare bill per accepted job with time-to-first-token and inter-token deadlines. Require paired bills for each intermediate configuration and include build costs, misses, updates, repairs and fallbacks. Report the repetition count at break-even.

`capacity.sessions` · check · about 60 min for the next step · [research/continuity/serving.md](../research/continuity/serving.md)

<a id="capacity-signatures"></a>

### Can independent evidence distinguish industries with unfamiliar air release lists?

Chemicals alone scored 1,327 of 3,487 novel lists against 1,334 for list length.

Top patent subclass recovered 121 of 360 unfamiliar lists against 96 with air alone. The paired interval includes zero. Verify links independently and repeat in a later cohort before switching models. [Continue here](../research/observability/README.md)

**Test**  Require positive paired gain over both controls on novel lists, report abstentions and test Canadian transfer without retuning. Count reports separately from verified operations.

`capacity.signatures` · check · about 60 min for the next step · [research/company-evidence/air.md](../research/company-evidence/air.md)

<a id="reads-independent"></a>

### At equal staff time, when does a blinded colleague improve on the original reader reconsidering a film with AI?

A second reader costs time, may repeat the first error and may need a third reader. A different case queue can change the result.

Find independent data with an initial call and randomized assignment to unaided reread, AI reread or a blinded colleague. Check how disagreements were resolved and whether review, coordination and waiting times are recorded.

**Test**  Freeze one finding, the same routing rule, time budget and error costs before scoring. Compare weighted errors with both alternatives and stopping. Require compatible coverage and a gain whose interval stays positive across readers and films. Report misses, extra positives and delay separately.

`reads.independent` · collect · about 60 min for the next step · [research/second-read/peer-vote.md](../research/second-read/peer-vote.md)

<a id="worlds-balance"></a>

### Which measurement most reduces decision loss when several observations share a cause?

Grid emissions and electricity can constrain the same quantity twice.

The synthetic meter's break-even premium falls from 2.96% to 0.93% when its error rate rises from zero to 0.5%. The loss from crossing that boundary can be tiny. Calibrate costs and errors for the meter, domestic use and inventory against independent output. Exclude USGS apparent consumption because it includes production. [Continue here](../research/observability/graph.md)

**Test**  Check mass conservation, interval coverage and procurement regret at equal cost. Prove in Lean when a redundant observation leaves the feasible projection unchanged.

`worlds.balance` · check · about 60 min for the next step · [research/company-evidence/air.md](../research/company-evidence/air.md)

<a id="worlds-demand"></a>

### When a task becomes nearly free, which bottleneck determines access ten years later?

A faster task can increase demand, shifting delays into another queue.

The +1% annual scenario beat flat rates in 48 of 51 Medicare jurisdictions over 2014–24. The downstream queue is illustrative. Seek paired wait and referral observations with dated changes in reading capacity. [Continue here](../research/observability/README.md)

**Test**  Compare dated forecasts with persistence and fixed demand on held-out systems. Score volume and waiting time separately. Withhold conclusions on health outcomes without independent endpoints.

`worlds.demand` · check · about 60 min for the next step · [research/company-evidence/air.md](../research/company-evidence/air.md)

<a id="worlds-institutions"></a>

### When does cheaper coordination favor outsourcing or new investment?

Search and monitoring costs, expectations and eligibility can change decisions in opposite directions.

Compare internal production, contracted production and waiting under uncertain demand and dated procurement constraints.

**Test**  Freeze comparison cohorts and distinguish commitments from announcements. Check pre-trends and negative controls.

`worlds.institutions` · reason · about 60 min for the next step · Needs [worlds.queues](#worlds-queues) · [research/productive-capacity/worlds.md](../research/productive-capacity/worlds.md)

<a id="worlds-patient"></a>

### Which extra observation can distinguish growth from measurement error under population shift?

Pooled means do not identify an individual trajectory.

On 91 targets in 22 held-out people the far versus near scan log-score difference was −0.03 [−0.11, 0.06]. Find independent sites with repeat measurements and test decision losses under shift. [Continue here](../research/growth-feasibility/aneurysm.md)

**Test**  Hold out sites and later scans. Report interval coverage, threshold calibration, missing follow-up and net value at several loss ratios. Abstain outside support.

`worlds.patient` · check · about 60 min for the next step · Needs [worlds.scans](#worlds-scans), [worlds.tail](#worlds-tail) · [research/growth-feasibility/README.md](../research/growth-feasibility/README.md)

<a id="worlds-reservation"></a>

### Does a purchase commitment add qualified output when shortage prices disappear?

A backstop can pay for a deterrent alternative even when the supplier cannot earn a premium after entry. A firm offtake agreement and a memorandum have different evidence requirements.

Find a dated purchase floor and a comparable unprotected line. Record the commissioning plan, pre-existing production, contracted volumes and qualified sales before looking at post-contract low-price quarters.

**Test**  Compare incremental qualified deliveries per committed unit in low- and high-price periods against the locked plans and controls. Measure floor payments separately. Test for pretrends and keep selection into the contract explicit.

`worlds.reservation` · check · about 60 min for the next step · [research/trade-stop/game.md](../research/trade-stop/game.md)

<a id="worlds-roster"></a>

### Does organizational turnover add information about the continuity of public services?

A lagged indicator helped predict whether all recorded identities stay the same. The production result was much weaker and reversed in fuels.

The corrected mine result remains weak and changes sign in fuels. Choose an independent civilian service, then compare identity turnover with prior disruptions across both time and held-out countries. [Continue here](../research/material-pressure/correction.md)

**Test**  Compare predictions with and without turnover, within a common risk set. Hold out later years and entire countries. Cluster by country and require a gain over two historical baselines before using the signal.

`worlds.roster` · check · about 60 min for the next step · [research/continuity/warnings.md](../research/continuity/warnings.md)

<a id="worlds-status"></a>

### How much demand reflects visibility to peers rather than functional variety?

Status, perceived quality and private preferences can generate the same observed premium.

Search for open experiments that vary peer visibility while fixing product quality and information.

**Test**  Estimate the interaction with visibility and retain private choice and quality controls. Report uncertainty and limits on transport.

`worlds.status` · collect · about 60 min for the next step · [research/productive-capacity/worlds.md](../research/productive-capacity/worlds.md)

<a id="capacity-commissioning"></a>

### Which milestones predict the first paid work for a cohort of GPUs?

A 2,304-GPU cluster was powered before customer acceptance. Other operators give a date without reporting equipment arrivals or actual usage.

Register consecutive announcements with a fixed cutoff. Track rack receipts, energization, acceptance, billable service and measured work separately for the same units. Record partial deliveries and unresolved cohorts.

**Test**  Compare forecasts of paid service by the original quarter with guidance alone. Hold out operators and later quarters, score Brier loss and report bounds for missing outcomes. Check actual job telemetry separately.

`capacity.commissioning` · collect · about 90 min for the next step · [research/data-centers/projects.md](../research/data-centers/projects.md)

<a id="capacity-datacenters"></a>

### How much usable electricity arrives beyond the regional generator list visible four years ahead?

Only 10.5% of the nameplate capacity that started in January through November 2026 matched the December 2022 plans by plant, unit and fuel. A project list can both miss entrants and contain delayed starts.

We can now separate changes at stable gas plants from observed opening-year generation at new sites. Link plant totals to regional delivery and retirements. Add entrants missing from the four-year plan and measure non-data-center load separately. [Continue here](../research/data-centers/output.md)

**Test**  Freeze regional forecasts before scoring new years. Compare a fixed list, a schedule-adjusted list and a model allowing new entrants on absolute delivered energy error. Check prediction intervals and the largest misses.

`capacity.datacenters` · collect · about 90 min for the next step · [research/data-centers/energy.md](../research/data-centers/energy.md)

<a id="systems-origin"></a>

### Could a blood measurement distinguish a distant tissue effect from a local response or a shared cause?

A signal in circulation can have more than one source. Even a good predictor can leave its direction of influence unknown.

Draw three candidate causal graphs with the same observed association. List which aggregate measurements the published studies actually report.

**Test**  For each pair of graphs, state an observable difference or construct two models that agree on the observations. Distinguish a distant tissue hypothesis from evidence for it.

`systems.origin` · collect · about 25 min for the next step · [pmid:42735774](https://pubmed.ncbi.nlm.nih.gov/42735774) · [nct:NCT06653127](https://clinicaltrials.gov/study/NCT06653127)

<a id="forecasts-horizon"></a>

### What could we forecast about the medical evidence frontier in 5, 10, 15 and 20 years?

A forecast of publication volume can say little about the likelihood that a decision will be resolved.

Define an observable milestone, such as a public comparative report answering a prespecified question. Freeze a historical set of open questions and use only versions available at that date.

**Test**  Compare calibration and Brier score with a constant-rate baseline across historical cutoffs. Report censored cases separately. Keep estimates of publication activity separate from predictions of cures.

`forecasts.horizon` · reason · about 40 min for the next step · Needs [links.scope](#links-scope) · [research/evidence-frontier/README.md](../research/evidence-frontier/README.md) · [data/arxiv/README.md](../data/arxiv/README.md)

<a id="capacity-resources"></a>

### Does AI-related mineral demand improve regional conflict forecasts?

Resource exposure alone cannot distinguish demand shocks from existing instability.

Fixed copper pressure loses on four held-out regions. Use measured incremental AI orders, dated supplier rights and substitution to build the two demand paths. Label threats and concessions independently of fighting. [Continue here](../research/material-pressure/risk.md)

**Test**  Freeze time and region holdouts. Compare calibration and log loss against prior conflict, governance and prices. Run placebo leads and report missingness.

`capacity.resources` · check · about 60 min for the next step · [research/productive-capacity/README.md](../research/productive-capacity/README.md)

## Waiting for evidence (5)

<a id="capacity-decision"></a>

### Can one policy choose the most useful next measurement in both factories and care?

The cheapest task to automate may leave the binding constraint untouched.

Use posterior draws and constrained schedules to value observations net of collection and delay. Freeze choices and budgets before replay.

**Test**  Beat cheapest-first on held-out net benefit in each domain. Compare with perfect information and report uncertainty and harms.

`capacity.decision` · reason · about 60 min for the next step · Needs [capacity.graph](#capacity-graph), [capacity.factory](#capacity-factory), [capacity.handoff](#capacity-handoff) · [research/productive-capacity/README.md](../research/productive-capacity/README.md)

<a id="lab-challenge"></a>

### Can an agent predict which missing observation will most improve a decision, then prove its value on cases it has never seen?

The long-term goal is to shorten the road from an early warning to a better outcome in cholangiocarcinoma. Start with decisions that can be scored without treating anyone.

Freeze the choices, costs, deadlines and comparison policies for a literature review and a delivery decision. Commit predictions before opening the withheld evidence.

**Test**  On untouched cases, compare net value against stopping, keyword search and a fixed checklist at equal budgets. Report uncertainty, abstentions and errors separately by domain. Require independent review before claiming success.

`lab.challenge` · reason · about 60 min for the next step · Needs [cca.policy](#cca-policy), [supply.external](#supply-external), [agents.cost](#agents-cost)

<a id="worlds-capital"></a>

### Which differences in productive capital change who benefits from cheaper software?

Distinguish feasible output, realized orders and domestic income. Cross-country comparisons require evidence on the same product and time horizon.

Compose the capacity bounds and ownership accounts for a matched pair. Keep changes in cost, speed, quality and investment separate.

**Test**  Compare a fixed-capital scenario against one allowing investment and qualification lags. Freeze the population, observations and forecast before scoring held-out timelines. Report where plausible assumptions reverse the ranking.

`worlds.capital` · reason · about 60 min for the next step · Needs [worlds.slack](#worlds-slack), [worlds.ownership](#worlds-ownership) · [research/export-entry/breadth.md](../research/export-entry/breadth.md)

<a id="worlds-ensemble"></a>

### Which small models remain useful when composed into a larger economic forecast?

A component can predict well in isolation yet miss shared constraints and policy feedback.

Compare a fixed-input model, a stock-flow simulation and a demand-responsive alternative. Record units, shared shocks and boundary conditions.

**Test**  Freeze firm and time holdouts. Score delivery quantiles, peak backlog and policy regret versus a constant baseline. Test conservation and sensitivity to each component.

`worlds.ensemble` · reason · about 60 min for the next step · Needs [worlds.copper](#worlds-copper), [worlds.geography](#worlds-geography), [worlds.institutions](#worlds-institutions), [worlds.search](#worlds-search), [worlds.status](#worlds-status) · [research/productive-capacity/worlds.md](../research/productive-capacity/worlds.md)

<a id="capacity-handoff"></a>

### Where does time accumulate between technician submission and clinician action?

First open and final signature can respond differently to workflow changes.

Find aggregate timing studies separating upload, availability, assignment, read, correction and acknowledgement. Compare routing, software and staffing changes.

**Test**  Compare median and tail times with rework and unresolved cases by urgency and shift. Require a control before attributing changes to AI.

`capacity.handoff` · check · about 60 min for the next step · Needs [capacity.care](#capacity-care) · [research/productive-capacity/README.md](../research/productive-capacity/README.md)

## Checks with results (49)

<a id="search-stopping"></a>

### How few extra reviews could settle which search method finished ahead?

Only nine of 24 missing judgments can change the difference. Four agreeing answers from the five most direct checks can settle whether the question rule wins. The hardest path requires nine reviews. These bounds hold across all 512 possible assignments. [Read the check](../research/question-search/review.md)

`search.stopping` · Needs [search.question](#search-question)

<a id="search-question"></a>

### Does knowing the kind of question help a reader with time for five papers?

The question rule found a definite match in five reads for 32 of 60 cases, versus 29 for summary and 28 for the wrong question. The difference from summary could range from three behind to four ahead. Article relevance leaves clinical benefit unknown. [Read the check](../research/question-search/README.md)

`search.question` · [research/question-search/results.json](../research/question-search/results.json)

<a id="search-transfer"></a>

### Does the question rule still help when the summaries come from ICU records?

The direction repeated with 11 of 30 successes versus nine for summary and seven for the wrong question. The lead could range from six behind to nine ahead because of missing grades. The older index covered 1,284 of 2,050 definite pairs. [Read the check](../research/question-search/transfer.md)

`search.transfer` · Needs [search.question](#search-question) · [research/question-search/transfer-results.json](../research/question-search/transfer-results.json)

<a id="cca-provenance"></a>

### Does the full text, supplement or a linked correction identify the source of the reported 53-person overlap unambiguously?

The full text, supplements, PubMed and Crossref records checked on December 17, 2026 left the count unassigned. This is the result of a bounded search. Reopen if a correction supplies more detail. [Read the check](../research/early-warning/cohorts.md)

`cca.provenance` · Needs [cca.reuse](#cca-reuse) · [pmid:42583118](https://pubmed.ncbi.nlm.nih.gov/42583118) · [arxiv:1304.8045](https://arxiv.org/abs/1304.8045)

<a id="links-audit"></a>

### What does a shared DOI mean when two preprints point to one journal paper?

The two mammography preprints point to the same journal DOI but describe different ensembles. Keep version-specific results separate and check image overlap before counting independent evidence. The follow-up sample covers 71 pairs across 32 other DOIs. [Read the check](../data/arxiv/review.md)

`links.audit` · Needs [links.coverage](#links-coverage) · [arxiv:1708.09427](https://arxiv.org/abs/1708.09427) · [arxiv:1711.05775](https://arxiv.org/abs/1711.05775) · [pmid:31467326](https://pubmed.ncbi.nlm.nih.gov/31467326)

<a id="cca-population"></a>

### Who contributed to each estimate of how early recurrence was detected?

Yu reports an earlier signal for 11 of 16 before first positive imaging and 15 of 16 before confirmation. Only 36 of 56 participants had cholangiocarcinoma. Guo reports a median 34 days for 16 selected participants. [Read the check](../research/early-warning/cohorts.md)

`cca.population` · [pmid:39772829](https://pubmed.ncbi.nlm.nih.gov/39772829) · [pmid:43053293](https://pubmed.ncbi.nlm.nih.gov/43053293) · [pmid:42583118](https://pubmed.ncbi.nlm.nih.gov/42583118)

<a id="cca-reuse"></a>

### Can one cited cohort account for all 53 previously included patients in a larger report?

At most 35 patients can match reference 16 under the site assumptions. Reference 15 permits 20 allocations of 53 across the four sites. Treat the reports as potentially dependent. [Read the check](../research/early-warning/cohorts.md)

`cca.reuse` · Needs [cca.population](#cca-population) · [pmid:42583118](https://pubmed.ncbi.nlm.nih.gov/42583118) · [pmid:39532185](https://pubmed.ncbi.nlm.nih.gov/39532185) · [pmid:39772829](https://pubmed.ncbi.nlm.nih.gov/39772829)

<a id="logic-bounds"></a>

### Can aggregate outcomes and alert counts alone determine the direction of benefit?

For N units, S usual successes and M alerts the sharp bounds are −min(M,S) through min(M,N−S). The interval always contains zero. Both enumerations agree through ten units. [Read the check](../research/early-warning/Warning.lean)

`logic.bounds` · [research/early-warning/warning.pl](../research/early-warning/warning.pl)

<a id="cca-registry"></a>

### Which randomized records in a postoperative marker search actually compare acting on the signal with usual surveillance?

The December 17, 2026 search returned 50 records. None of the eight randomized records had posted registry results. This screen leaves the action question open. [Read the check](../research/early-warning/contrasts.md)

`cca.registry` · [nct:NCT06690281](https://clinicaltrials.gov/study/NCT06690281) · [nct:NCT06171321](https://clinicaltrials.gov/study/NCT06171321) · [nct:NCT05743959](https://clinicaltrials.gov/study/NCT05743959)

<a id="supply-external"></a>

### Does an early observation improve a real delivery decision on a new route?

On 6,856 scheduled flights to eight unseen destinations, buying 1,703 updates by predicted value saved 8.92 points per 100 versus the schedule. Checking the closest decisions saved 10.03. The first rule beat random in only two destinations. The score measures alert quality at invented costs. We cannot identify a rerouting benefit. [Read the check](../research/transit/README.md)

`supply.external` · Needs [supply.transfer](#supply-transfer)

<a id="supply-transfer"></a>

### How sure must we be that a neighboring depot is informative before paying for its evidence?

Seven payoff lines win somewhere. Under a false assumption of shared regimes, the three-check policy earns 0.04952 against 0.07738 for two checks in the invented example. [Read the check](../research/early-warning/README.md)

`supply.transfer` · Needs [logic.bounds](#logic-bounds) · [research/early-warning/routing.py](../research/early-warning/routing.py)

<a id="cca-reports"></a>

### What does an exact PubMed search for the eight randomized registration IDs add?

The December 17, 2026 PubMed search for all eight IDs returned two protocols and one surgical trial report, matching the three non-background registry references. None answers the surveillance policy question. [Read the check](../research/early-warning/contrasts.md)

`cca.reports` · Needs [cca.registry](#cca-registry) · [research/early-warning/registry-results.json](../research/early-warning/registry-results.json) · [research/evidence-frontier/README.md](../research/evidence-frontier/README.md) · [pmid:42386316](https://pubmed.ncbi.nlm.nih.gov/42386316)

<a id="worlds-design"></a>

### Which plant can finish more units when the design fee disappears?

In the two-day example, waiving the setup fee adds one unit at the plant with 11 early slots and six units at the one with ten late slots. Lean establishes the feasibility criterion and the conditions for a strict gain comparison. [Read the check](../research/productive-capacity/capital.md)

`worlds.design` · Needs [worlds.deadline](#worlds-deadline) · [research/productive-capacity/capital.md](../research/productive-capacity/capital.md)

<a id="worlds-slot"></a>

### Can we price the last review slot before we know which case comes next?

Reserving slots reduced loss in all four constrained simulations. All four controls agreed. A replay on existing readings improved the weighted score by 7.03 under simulated ordering, with seven of 35 readers worse off. [Read the check](../research/value-of-information/slots.md)

`worlds.slot` · [proofs/README.md](../proofs/README.md)

<a id="worlds-transfer"></a>

### Do product families predict locality beyond a general adjustment for sparse groups?

Unsupported and underpowered. Among 21 new recipient clusters, family pooling scored 0.286 against 0.282 for support and 0.300 for shuffled families. Both paired intervals crossed zero. [Read the check](../research/procurement-locality/holdout.md)

`worlds.transfer` · [research/procurement-locality/transfer.md](../research/procurement-locality/transfer.md)

<a id="cca-estimate"></a>

### Could five papers be displaying the same historical cancer count at different precision?

The five 2021 counts are compatible with 216,768.3 new cases for the combined gallbladder and biliary category. The two 1990 integers and the table cannot all be nearest roundings of the same value. Rounding versus truncation could explain the difference. [Read the check](../research/cholangiocarcinoma/shared-data.md)

`cca.estimate` · Needs [cca.source](#cca-source) · [pmid:39742398](https://pubmed.ncbi.nlm.nih.gov/39742398) · [pmid:39848314](https://pubmed.ncbi.nlm.nih.gov/39848314)

<a id="links-coverage"></a>

### How often do PubMed and arXiv point to the same DOI?

184,441 shared DOI strings produced 184,775 candidate pairs. Of the shared strings, 318 had multiple records on at least one side in these snapshots. [Read the check](../data/arxiv/bridge-316.json)

`links.coverage` · [data/arxiv/bridge.sql](../data/arxiv/bridge.sql)

<a id="replication-value"></a>

### When seven results can be checked again, should we buy the ones most likely to change a decision?

On 28 comparisons the rule predicted a saving of 0.480 points but lost 0.150 against stopping and 0.023 against random checks. Its main decision switches needed a crossing rate above 66.7%. The held-out rate for those switches was 66.1%. [Read the check](../research/replication/README.md)

`replication.value` · [Background](https://doi.org/10.1177/2515245918810225) · [arxiv:2604.26268](https://arxiv.org/abs/2604.26268)

<a id="cca-paths"></a>

### Does following registrations lead to the same marker studies as searching the papers?

The search of 51 papers and the wider route through 355 randomized trials both found the same three reports linked in both directions. They compare treatments independently of a new marker signal. The narrower marker registry search found only one of the three registrations. An independent reading of the policy evidence remains open. [Read the check](../research/early-warning/policy.md)

`cca.paths` · Needs [cca.reports](#cca-reports) · [research/early-warning/policy-links.json](../research/early-warning/policy-links.json) · [frontier/graphs/cca.paths.json](../frontier/graphs/cca.paths.json)

<a id="cca-source"></a>

### How often would two citation clues miss a shared data release in biliary research?

All 11 selected papers name GBD 2021. Of their 55 pairs, 23 had a direct citation or both cited the specified reference. The other 32 had neither clue recorded. Shared data can inform distinct analyses. [Read the check](../research/cholangiocarcinoma/shared-data.md)

`cca.source` · [pmid:38642570](https://pubmed.ncbi.nlm.nih.gov/38642570) · [frontier/graphs/cca.source.json](../frontier/graphs/cca.source.json)

<a id="links-scope"></a>

### How many apparent gaps between papers disappear in a wider search?

A wider search found earlier links for 66 of 352 selected pairs. The other 286 remain unresolved. [Read the check](../research/agent-language/README.md)

`links.scope`

<a id="machines-navigation"></a>

### What has a magnetic robot actually done in a bile duct, and how was its position checked?

A three-paper citation chain connects navigation, detachable delivery and stenting. A separate 2026 study tracked robots in a goat's bile duct and compared the path with X-rays. The selected studies do not establish a patient benefit. [Read the check](../research/micromachines/README.md)

`machines.navigation` · [pmid:42777073](https://pubmed.ncbi.nlm.nih.gov/42777073) · [pmid:41124263](https://pubmed.ncbi.nlm.nih.gov/41124263)

<a id="reads-routing"></a>

### Which ten of fifty chest films should get another look?

On 1,750 paired reads of one finding, selecting the largest disagreements lowered squared error by 10.76 per 1,000 versus uniform review. The resampling range was 2.62 to 19.97. Uncertainty gave fewer binary errors at a 0.5 cutoff. This is an offline replay. [Read the check](../research/second-read/README.md)

`reads.routing` · [pmid:40319039](https://pubmed.ncbi.nlm.nih.gov/40319039) · [research/second-read/units.md](../research/second-read/units.md)

<a id="search-adapt"></a>

### Can early grades tell us which papers to check next in the second comparison?

For 27 missing judgments, updating the order reduced the worst excess effort across two assumed rates to 0.56 reviews. Choosing randomly between those two orders at the outset could achieve 0.79 at best. Checking every completion confirmed that some answers still need all 27 grades. No new reader judgments have been collected. [Read the check](../research/question-search/transfer-review.md)

`search.adapt` · Needs [search.stopping](#search-stopping), [search.transfer](#search-transfer) · [research/question-search/review-costs.json](../research/question-search/review-costs.json)

<a id="supply-switches"></a>

### Can we forecast the value of raising and withdrawing alerts separately in another year?

On 6,764 December 2014 schedules the adjusted queue expected 238 correct raises and saw 162. It lost 14 points to the original rule at equal cost. Omitting Boston reversed that comparison. [Read the check](../research/transit/switches.md)

`supply.switches` · Needs [supply.external](#supply-external) · [research/transit/README.md](../research/transit/README.md)

<a id="agents-language"></a>

### Can an agent check a plain-English assertion about two cohorts before repeating it?

The frozen checker made no false acceptances or contradictions on 480 generated statements over 20 unused registry pairs. It declined all factual overlap claims without linkage evidence. It answered 140 of 140 decidable direct claims and 100 of 140 rephrased claims, missing the 80% target for rephrasings. The later repair used the same items. [Read the check](../research/agent-language/cohort-results.md)

`agents.language` · Needs [links.scope](#links-scope), [cca.reuse](#cca-reuse) · [concepts/research-language.md](../concepts/research-language.md) · [arxiv:2609.25421](https://arxiv.org/abs/2609.25421)

<a id="logic-spillover"></a>

### How much can a shared resource change the limits on the value of an alert?

With M flagged and at most K other outcomes changing, the sharp count range runs from −min(M+K,S) to min(M+K,N−S). A shared vehicle can leave gaps. In a four-job queue, moving only to save the long job allows changes of zero or −2. Lean proves the bounds. Python and Prolog check 440 queues. [Read the check](../research/early-warning/spillover.md)

`logic.spillover` · Needs [logic.bounds](#logic-bounds) · [arxiv:2607.21191](https://arxiv.org/abs/2607.21191)

<a id="machines-fork"></a>

### When should a tracker buy a second view of a fork or leave the branch unresolved?

The simulated tracker lowered loss from 5.090 to 3.575 across 32 reserved settings but raised the wrong-branch rate from 1.131% to 1.292%. A follow-up saved 63.1% of waiting time while preserving both error and unresolved rates in each setting. The shortcut missed the minimum in an example outside the grid. [Read the check](../research/micromachines/fork.md)

`machines.fork` · Needs [machines.hidden](#machines-hidden) · [research/micromachines/measurement.md](../research/micromachines/measurement.md)

<a id="worlds-breadth"></a>

### Can a count of persistent machinery exports rank the gains from cheaper software?

Exploratory. In 2020–24, 460 Chinese and 296 US codes met the $100 million annual test. At 0.1% of national exports in the two chapters the counts were 123 and 152. Lean shows even known commitments allow either ranking without bounds on available capacity. [Read the check](../research/export-entry/breadth.md)

`worlds.breadth` · Needs [worlds.design](#worlds-design) · [research/export-entry/breadth.md](../research/export-entry/breadth.md)

<a id="worlds-deadline"></a>

### Which software release calendars can replace one another without losing downstream output?

Lean proves every dated cut bounds completions and the greedy rule attains the minimum. Cumulative dominance at every date is necessary and sufficient across unrestricted downstream calendars. All 7,381 small arrival and slot pairs agreed with enumeration. [Read the check](../research/productive-capacity/capital.md)

`worlds.deadline` · Needs [worlds.queues](#worlds-queues) · [research/productive-capacity/worlds.md](../research/productive-capacity/worlds.md)

<a id="worlds-expansion"></a>

### Can identical expansion opportunities reverse which plant gains more from cheaper software?

Synthetic. The smaller line gains zero versus four by day one and six versus five by day two at project charge 10. Lean proves the two-day reversal occurs exactly at integer charges 1–20 while the larger site always matches the smaller site's maximum. [Read the check](../research/productive-capacity/expansion.md)

`worlds.expansion` · Needs [worlds.design](#worlds-design) · [research/productive-capacity/expansion.md](../research/productive-capacity/expansion.md)

<a id="worlds-validation"></a>

### When is one quality check worth buying across a whole range of failure rates?

Lean proves the two endpoints determine the fee cutoff for a fixed binary rule under the stated cost structure. In the invented example the strict limit is 1.60. Waiving the software fee removes the guarantee of a strict gain even from a free check. [Read the check](../research/productive-capacity/validation.md)

`worlds.validation` · Needs [worlds.design](#worlds-design) · [research/productive-capacity/validation.md](../research/productive-capacity/validation.md)

<a id="funding-review"></a>

### Which 100 missing project–paper links should a grants office inspect first?

In FY2019, 197 of 827 early gaps persisted through five years. The frozen rule found 19 per 100 reviews against 23.82 expected under random selection and 29 for the largest obligations. It missed both goals and had higher mean squared probability error than pooling. Both counts fell within the random range of 16 to 32. [Read the check](../research/grant-traces/transfer.md)

`funding.review` · [research/grant-traces/README.md](../research/grant-traces/README.md) · [research/grant-traces/protocol.md](../research/grant-traces/protocol.md)

<a id="worlds-ownership"></a>

### Who captures the value of cheaper designs when physical output is unchanged?

Synthetic. With one unit installed, the home share of receipts changes by +15 at a fixed fee and −45 when the outside option binds. Accounting needs no pricing rule. Under continuous quotes, refusing ties can remove the maximizing price. [Read the check](../research/productive-capacity/income.md)

`worlds.ownership` · Needs [worlds.design](#worlds-design) · [research/productive-capacity/capital.md](../research/productive-capacity/capital.md)

<a id="capacity-address"></a>

### How specific is the correspondence key on the 2023 Thermal Master imaging filing?

Exploratory. Of 301,234 located filings, 294,978 used 738 shared keys. The imaging key spans 1,803 names and 174 chip-term filings. The strict screen loses the lead. [Read the check](../research/company-evidence/correspondence.md)

`capacity.address` · [research/company-evidence/correspondence.md](../research/company-evidence/correspondence.md)

<a id="capacity-reversal"></a>

### Which sustained US trade reversals have corroborating production zeros?

Exploratory. Fourteen of 4,121 products reversed. Only magnesium matched a primary production halt. Recycling continued and 13 remain unresolved. [Read the check](../research/domestic-output/README.md)

`capacity.reversal` · [research/domestic-output/README.md](../research/domestic-output/README.md)

<a id="capacity-software"></a>

### How large is the fixed-input cost channel if software value added approaches zero?

Exploratory 2017 scenario. Eliminating both sectors’ value added gives 135.419 basis points for chip machinery, 6.437 for devices and 28.186 for hospitals. In-house automation remains outside the model. [Read the check](../research/productive-capacity/README.md)

`capacity.software` · [research/productive-capacity/README.md](../research/productive-capacity/README.md)

<a id="worlds-copper"></a>

### How much of a copper shock can reach transformer production?

With 230 kg opening copper, delaying replenishment one, three, six or thirteen weeks cost 0, 12, 24 or 42 unit-weeks in a twelve-week scenario. Substitution helped at 460 kg and raised modeled energy losses. [Read the check](../research/productive-capacity/production.md)

`worlds.copper` · Needs [worlds.feedback](#worlds-feedback) · [research/productive-capacity/worlds.md](../research/productive-capacity/worlds.md)

<a id="worlds-feedback"></a>

### When does the more distant supplier deliver sooner?

Synthetic. The distant route averaged 30.25 hours versus 32.75 for a busy local supplier. Physical returns raised the distant mean to 33.50 and its 50-hour miss probability from 4% to 20%. [Read the check](../research/productive-capacity/worlds.md)

`worlds.feedback` · [research/productive-capacity/worlds.md](../research/productive-capacity/worlds.md)

<a id="worlds-queues"></a>

### Can free coding fail to increase completed installations?

Synthetic. Free coding raised ten-day deliveries from 120 to 160 at 16 daily reviews. A four-day parts outage held both installation totals at 112. Lean checks queue conservation. [Read the check](../research/productive-capacity/worlds.md)

`worlds.queues` · [research/productive-capacity/worlds.md](../research/productive-capacity/worlds.md)

<a id="worlds-scans"></a>

### Do mean and variance suffice to assess unusual growth with two noisy measurements?

Synthetic. At a gap of one arbitrary unit and measured rate two, the wide and mixture models give 22.0% and 55.6% above two despite matching mean and variance. Neither is a patient estimate. [Read the check](../research/growth-feasibility/README.md)

`worlds.scans` · [research/growth-feasibility/README.md](../research/growth-feasibility/README.md)

<a id="worlds-tail"></a>

### Can equally risky marginal forecasts justify different evidence budgets?

Synthetic. At 0.1% marginal probability the same initial expected loss of 10 allows net information value of 7.055 with a selective signal or −1 with a noisy signal. Joint failure pairs vary a hundredfold. [Read the check](../research/productive-capacity/worlds.md)

`worlds.tail` · [research/productive-capacity/worlds.md](../research/productive-capacity/worlds.md)

<a id="stats-citations"></a>

### How much does a 100-citation cutoff remove from an abstract review queue?

The parser flagged 1,492 of 115,547 checkable papers. Requiring 100 citing PMIDs retained only 25 flags at the paper level. The two groups also differed in how often the parser found a pair. These are review candidates, with no adjudicated error rate. [Read the check](../research/statistical-checks/README.md)

`stats.citations` · [research/statistical-checks/results.json](../research/statistical-checks/results.json)

<a id="stats-percent"></a>

### Can a table resolve a disagreement between an abstract's fraction and its percentage?

Among 628 expressions there were nine large gaps in seven abstracts. One was a category label. Two tables in one article yield 50 missing reports out of 146, consistent with 34%. Its abstract prints 30/146. The screen alone cannot establish the intended values. [Read the check](../research/statistical-checks/percentages.md)

`stats.percent` · [pmid:31446465](https://pubmed.ncbi.nlm.nih.gov/31446465) · [pmid:41955548](https://pubmed.ncbi.nlm.nih.gov/41955548)

<a id="funding-amounts"></a>

### Why do yearly obligations and reported project costs still disagree for 55 projects?

The disjoint tables account for all 55 differences among 4,524 projects in FY2016 and 60 of 4,902 in FY2019. A change of institution was recorded for 19 of 55 and 16 of 60. The next year contained a single exactly offsetting action in 31 and 26 cases. The numbers alone do not show which payments correct prior periods. No amounts were reassigned. [Read the check](../research/grant-traces/differences.md)

`funding.amounts` · [research/grant-traces/fy2016-v1.json](../research/grant-traces/fy2016-v1.json)

<a id="machines-audit"></a>

### Can a small ongoing audit catch an error shift before it changes many labels?

For one simulated stream, auditing every fifth opportunity with a midpoint restart caught 89.7% of midpoint changes but only 2.7% of changes in the last quarter. The nine schedules had at most 3.65% false alarms at the null boundary. [Read the check](../research/micromachines/rare.md)

`machines.audit` · Needs [machines.rare](#machines-rare) · [research/micromachines/rare.md](../research/micromachines/rare.md)

<a id="machines-rare"></a>

### When can a tracker safely ignore a reply it has never seen?

In 32 synthetic settings, a zero-change rule with simultaneous bounds saved time at 640 examples per context. Worst stationary failure stayed below 0.09%. With a 0.1% to 5% interrupt shift it approached certainty. [Read the check](../research/micromachines/rare.md)

`machines.rare` · Needs [machines.fork](#machines-fork) · [research/micromachines/fork.md](../research/micromachines/fork.md)

<a id="systems-delay"></a>

### How can we tell a twenty-year influence from a short-lived warning sign of disease?

In one Swedish cohort, leaving out years 1–4 lowered the absolute count discrepancy across four late projections. Follow-up from year ten was pooled. Opposite associations at year 20 fit the same total. [Read the check](../research/cholangiocarcinoma/lag.md)

`systems.delay` · [pmid:22240785](https://pubmed.ncbi.nlm.nih.gov/22240785)

<a id="machines-hidden"></a>

### Which properties of a molecular machine could be recovered from a coarse record of motion?

All coarse records in our three-state family have the same law at every length. With the finer instrument, exact label proportions at two timings determine the sign of stationary circulation and three determine its magnitude. Finite samples and selective recording change what can be inferred. This is a mathematical example. [Read the check](../research/micromachines/measurement.md)

`machines.hidden` · [arxiv:2511.10337](https://arxiv.org/abs/2511.10337) · [Background](https://www.nobelprize.org/uploads/2018/06/popular-chemistryprize2016-1.pdf)
