# Which goods might the US no longer manufacture?

**Trade data can shortlist candidates. It cannot show that production stopped.** Fourteen products changed from balanced or net-export trade in 1995–97 to at least 90% imports in 2022–24. For one of them, magnesium metal, USGS dates the halt in primary production to 2022. Recycled output continues. Producer documents show continued US output of refrigerator-freezers, porcelain sanitary fixtures and steel-core aluminum cable. Ten other products remain unresolved.

This is an exploratory pilot. Thresholds were chosen after looking at counts, and there is no held-out test. The offline screen is in [result.json](result.json). The linked report checks below are separate manual follow-ups.

The [product declaration pilot](epd-materials.md) tracks the materials in finished goods. Two of nine declarations tied quantities to a single US plant without a flagged conflict, yielding five material links. Run `just verify-epd-materials` with Git inputs.

[China and the US in physical units](physical.md) separates production tonnage, domestic exports and re-exports. Start with `just verify-physical`.

[Assembly and backup supply](assembly.md) compares component origins and aluminum shipments. Run `just verify-assembly` from Git, then `just verify-assembly-data .local` with four text extracts. [Studies.Assembly.late_part and early_part](../../proofs/Studies/Assembly.lean#L10) give the backup parts needed across two deadlines with storable, interchangeable stock and irreversible use. See the [assumptions and numerical check](assembly.md#a-backup-part-can-be-used-only-once) and run `just verify-proofs`.

## Products whose trade reversed

[The screen](trade.sql) uses Harvard Atlas HS92 v18 at six digits, chapters 28–96. These cover most manufactured goods and leave out food, fuels and ores. The measure is imports divided by imports plus exports. A reversal needs a share of at most 50% in each of 1995, 1996 and 1997, at least 90% in each of 2022, 2023 and 2024, and average recent imports of $100 million in current dollars.

Of 4,162 product codes, 4,121 have all six years. The other 41 are excluded from the screen. Products above 90% carried 10.4% of import value in the early window and 17.1% in the recent one. Another 96 products were at or above 90% in all six years, so any loss of production could predate the data.

| HS92 | Product | 1995–97 | 2022–24 | Recent imports, $M a year |
| --- | --- | ---: | ---: | ---: |
| 841810 | Combined refrigerator-freezers | 12.0% | 97.2% | 6,524 |
| 284420 | Enriched uranium and plutonium | 31.8% | 98.2% | 3,477 |
| 871190 | Motorcycles outside the piston-engine codes | 4.2% | 93.4% | 1,941 |
| 691010 | Porcelain bathroom and kitchen fixtures | 40.1% | 94.8% | 1,186 |
| 284110 | Metallic aluminates | 33.5% | 98.1% | 1,125 |
| 850422 | Liquid dielectric transformers, 650–10,000 kVA | 43.7% | 93.0% | 1,024 |
| 890520 | Floating or submersible drilling platforms | 24.0% | 97.9% | 1,022 |
| 291736 | Terephthalic acid and salts | 4.6% | 98.7% | 698 |
| 681019 | Cement and concrete tiles | 42.4% | 93.6% | 649 |
| 761410 | Uninsulated aluminum cable, steel core | 38.4% | 96.3% | 315 |
| 630110 | Electric blankets | 23.2% | 99.0% | 243 |
| 810411 | Unwrought magnesium, over 99.8% | 31.4% | 96.0% | 223 |
| 700991 | Unframed glass mirrors | 45.2% | 92.1% | 215 |
| 570232 | Woven pile carpets, synthetic, not made up | 47.1% | 93.5% | 107 |

The list depends on the rules. Using window averages instead of every year gives 33 products. Across recent cutoffs of 80%, 90% and 95% and import floors of $10 million, $100 million and $1 billion, the count runs from 4 to 94.

## Does heavy importing mean no output?

No, at the level BEA publishes. The detailed supply and use tables cover 231 manufactured commodities in 2007, 2012 and 2017. All 231 had positive domestic output in all three years. In 2017, 14 had imports of at least 90% of two-way trade. All 14 still had output, with a median of $6.9 billion.

Imports as a share of supply, meaning domestic output plus imports, is a better measure of reliance. It passed 50% in 14 commodities in 2007, 16 in 2012 and 24 in 2017. Nine commodities lack an import value in 2017 and stay unknown. The highest shares were:

| BEA commodity | Output 2007, $M | Output 2017, $M | Import share 2007 | Import share 2017 |
| --- | ---: | ---: | ---: | ---: |
| Audio and video equipment | 14,143 | 3,097 | 77.4% | 90.3% |
| Dolls, toys and games | 3,078 | 2,207 | 85.2% | 89.8% |
| Leather and allied products | 8,499 | 4,963 | 78.0% | 88.7% |
| Apparel | 20,223 | 11,586 | 80.1% | 88.0% |
| Electronic computers | 40,729 | 8,156 | 44.6% | 87.6% |

These are current dollars, so price and classification changes affect the trend. Each category pools many goods. A television or a laptop could have no US producer while its category still shows billions in output.

We assigned each of the 14 reversed products to its closest BEA parent by judgment. There is no HS to NAICS concordance in the lab. All parents had output in 2017, from $3.3 billion to $117.6 billion, which neither confirms nor rules out production of the specific product.

## Where a source reports zero production

[USGS](minerals.sql) publishes physical output by production stage, so it can report zero directly. Of 132 US production series for 2021–25, 15 were zero in all five years:

- **Refinery, primary or unspecified stage:** bismuth, gallium, germanium, indium, lead, strontium, thallium, vanadium from primary ore.
- **Mine:** chromium, natural graphite, manganese, niobium, tantalum, tungsten.
- **Diamond:** one industrial stones series. Another manufactured diamond series is positive.

Two more changed from withheld to zero:

- **Primary magnesium metal** was withheld in 2021–22 and zero in 2023–25. Estimated secondary output from scrap was 110,000 tonnes in 2025.
- **Titanium sponge** was withheld in 2021–24 and zero in 2025. Titanium dioxide pigment output was 1,000,000 tonnes in 2025.

In the latest year 94 series were positive, 17 zero, 16 withheld and five unknown. Zero applies only to the named stage. Zero refinery output of lead does not mean the US makes no recycled lead. USGS marks many 2025 values as estimates. We read dashes as zero. The [2026 USGS magnesium report](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-magnesium-metal.pdf) confirms that convention for magnesium and distinguishes withheld figures. We did not check every commodity footnote.

## A counterexample from Alabama

For HS 841810 the 97.2% figure is imports divided by imports plus exports over 2022–24. The [manufacturer’s 2024 Alabama report](https://geappliancesco.com/content/2024_Economic_Impact_Report_Alabama.pdf) describes the Decatur top-freezer refrigerator operation and new equipment for making case interiors. This is positive evidence of domestic production in that category during the window. It gives neither a domestic market share nor an audited customs classification. It also illustrates why company ownership and manufacturing location need separate fields.

## Three more products checked

Dated records support [US production in two more product families](producers.md). TOTO reported sanitary-ware production equipment in Georgia, and Prysmian reported steel-core aluminum cable production in Pennsylvania. We inferred the product codes from their descriptions. For liquid-filled transformers above 650 and through 10,000 kVA, we still lack a record tying that rating to a US plant.

## What stays unknown

- Exports can include re-exports, so an export does not prove US production. Imports say nothing about products made and sold at home.
- Atlas reconciles reports from both trading partners and converts later classifications to HS92. A reversal can come from a changed code. Metallic aluminates (284110) are the clearest warning: imports jumped from $3.8 million in 2006 to $31.5 million in 2007, then from $74 million in 2017 to $288 million in 2018 and $1,018 million in 2022. Other chemicals may have been mapped into this code. Motorcycles (871190) may now include electric models that barely existed in 1995. We have not tested either explanation.
- BEA stops at 2017 here. Output uses basic prices, while exports can include margins. The import share of supply avoids exports for that reason.
- The magnesium link compares a customs product with a production stage by name. The USGS narrative dates the halt to 2022 even though the table withholds that year’s value. The series alone cannot date the last shipment.

**Next check:** take the 10 unresolved products to a product-level source of domestic shipments, or a dated producer list, for the same years. One confirmed domestic producer rejects "no longer made". A missing record leaves the question open.

## Replay

Run from the repository root. The tests use invented records and need no private files.

```sh
uv run --locked python -m pytest -q research/domestic-output
```

The full check takes a few seconds. It needs the cached `atlas-v1` and `minerals-v1` databases and the BEA archive from [production-v1](../../data/collections/production-v1.json). Pass another cache directory as the first argument.

```sh
uv run --locked python research/domestic-output/domestic_output.py .local/collections --check
```

Omit `--check` to print the result. Release identities and the BEA archive digest are pinned in [the script](domestic_output.py). Databases attach read-only. All study tables are temporary views in memory, and nothing is written.
