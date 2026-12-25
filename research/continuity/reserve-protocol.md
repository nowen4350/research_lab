# Would preserving other buyers’ purchases absorb the apparent niobium margin?

**Prediction.** Canada’s recorded 2025 domestic exports of ferroniobium to countries other than the US, at 65% assumed niobium content, exceed 360,500 kg of niobium.

After reading the [USGS 2026 outlook data](https://doi.org/10.5066/P13AAVLS), the USGS US-use series and the US side of trade, we know that 2025 installed capacity outside Brazil was 10,260.5 tonnes, US apparent use was 9,900 tonnes and Canada was a known US supplier. The US reports Brazil as first by mass on imports of this alloy. The 360.5 t difference motivates this test. We inspected the Statistics Canada archive schema, classification note, product label and quantity unit only. No Canadian totals for this product have been inspected.

## Test

Use the two 2025 [CIMT exports releases](https://open.canada.ca/data/en/dataset/2909a648-5753-4924-878a-b069392d9cde?res_page=1). Require each table to span all twelve months and have at least one record for this product. Read HS8 `72029300` in kilograms. Reaggregate all provinces and states by month and destination. Cross-check against the HS6 `720293` totals on the same dimensions, in total and domestic tables separately. Exclude ambiguous and unassigned countries from the non-US comparison. Use ISO2 membership in the previously compiled 193-country UN roster after the Namibia fix. Classify US as `US`.

- Leave open for unknown, negative, non-kg or duplicate quantities at the original key for the selected product, an unresolved HS6/8 difference, or domestic quantity exceeding the corresponding total at month and country level.
- Use the 65% assumption in the [niobium chapter, note 1](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026.pdf#page=139). Pass if total qualifying non-US **domestic exports** multiplied by 65 exceeds 36,050,000, fail otherwise. Report the content fraction required at equality, and the domestic and total series separately.
- Compare the annual US-bound total with US-reported kg from Canada. Do not use the smaller or larger mirror to change the test. Repeat descriptively for prior years if available and show the effect of the narrower US consumption measure. Distinguish nonrecurrence, unmeasured re-exports, contract terms, domestic transformation of foreign feed and possible substitution.

The observation is a historical export flow. A scenario that protects the same customers in a later year additionally requires the same mass of newly mined material from outside Brazil with no offset from inventories or other sources. Passing the test would not establish these conditions.
