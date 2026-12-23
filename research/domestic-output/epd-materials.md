# Can product declarations show what US factories put into their goods?

**Four of nine declarations tie a product to one US plant. Two of those give quantities that passed our checks.** Environmental product declarations (EPDs) report life-cycle results for a product. Many also name the factory, the data year and the materials in the finished product. None of the nine establishes where a specific input was made.

This is an exploratory pilot on ten files found by search. The counts describe these files and do not estimate how often EPDs contain such data. Sources were read through December 22, 2026.

| What the files contain | Material rows |
| --- | ---: |
| Rows with numbers in all ten files | 29 |
| Remaining after dropping an old revision and randomized recipes | 17 |
| From products made only in the US | 13 |
| From products made at a single US plant | 7 |
| Single US plant, with no conflict found | 5 |

## What each declaration supports

| Product | Plant | Data year | Materials in the product | Use |
| --- | --- | --- | --- | --- |
| [Prysmian POTOMAC steel-core aluminum cable](https://na.prysmian.com/sites/na.prysmian.com/files/2025-08/EPD-Prysmian-TransPowr-ASCR-TW-Bare-Overhead-Conductor-and-TransPowr-ACSR-SD-Bare-Overhead-Conductor.pdf), pp. 1, 4 | Williamsport, Pennsylvania | 2023 | 83.64% aluminum, 16.36% steel | One plant |
| [Prysmian FALCON steel-core aluminum cable](https://na.prysmian.com/sites/na.prysmian.com/files/2025-08/EPD-Prysmian-TransPowr-ASCR-Bare-Overhead-Conductor.pdf), pp. 1, 5 | Williamsport, Pennsylvania | 2023 | 66.56% aluminum, 33.44% steel | One plant, quantities in doubt |
| [Gold Bond High Strength LITE board](https://info.nsf.org/Certified/Sustain/ProdCert/EPD11346.pdf), pp. 4, 5 | National City, Michigan | 2025 | 562 kg gypsum, 37 kg paper, 12 kg additives | One plant |
| [Gold Bond XP Hi-Impact board](https://info.nsf.org/Certified/Sustain/ProdCert/EPD11358.pdf), pp. 4, 5 | Rotan, Texas and Waukegan, Illinois | 2025 | 1,212 kg gypsum, 39 kg paper, 38 kg additives | Average of two plants |
| [Gold Bond Ultra-Shield FS board](https://info.nsf.org/Certified/Sustain/ProdCert/EPD11356.pdf), pp. 4, 5 | National City (MI), Phoenix (AZ) and Shoals (IN) | 2025 | 1,236 kg gypsum, 40 kg paper, 53 kg additives | Average of three plants |
| C-Crete low-clinker cement, [first](https://www.nrmca.org/wp-content/uploads/C-Crete_EPD_v1_20355_6.19.2026.pdf) and [second](https://www.nrmca.org/wp-content/uploads/C-Crete_EPD-20355_7.24.26.pdf) files, pp. 3–5 | San Leandro, California | 2025 | Percentages randomized by the producer | Plant and process only |
| [Knife River concretes](https://www.nrmca.org/wp-content/uploads/2019/10/KnifeRiverEPD-DocumentNRMCAEPD10023.pdf), pp. 3, 4 | Four Oregon plants, results listed separately | Not found | Possible ingredients, no amounts | Plants and process only |
| [Smyrna Ready Mix concretes](https://info.nsf.org/Certified/Sustain/ProdCert/EPD10783.pdf), pp. 2, 3 | "Facebook Mobile", no location given | 2020 | Ingredients in mass order, amounts withheld | Location unknown |
| [Kohler San Raphael toilet](https://techcomm.kohler.com/techcomm/pdf/EPD_3722T_0_A.pdf), pp. 1, 4 | Foshan and Zibo, China | 2016 | 45–55% clay, 25–35% feldspar, 10–20% silica, 5–10% hardware and packaging | Foreign plants, ranges only |

Gypsum board amounts are for 92.9 m² (1,000 ft²) and leave out packaging. Page numbers count PDF pages.

## Where simple extraction goes wrong

- **Company address.** Every declaration lists a US company address. Only two of nine addresses are in the same state as every plant making the product. Six point to the wrong place and one cannot be judged. Kohler's page 5 also maps its US factories, while page 1 puts this toilet in China.
- **Randomized recipes.** C-Crete's cement tables look like data. Page 4 says the percentages were randomized to protect the recipe.
- **Revisions.** The two C-Crete files share a declaration number and issue date. Their composition tables have the same numbers. Transport emissions for slag cement with clinker rise from 0.0274 to 12.8 kg CO2e per tonne (p. 11). Counting both would duplicate the product, and keeping the first would retain superseded results.
- **Pooled plants.** The two averaged gypsum boards weight plants by output, but do not publish the weights. Their recipes cannot be assigned to any one plant.
- **Units.** Smyrna labels strengths of 1,000 to 5,000 as MPa. They look like psi.

## A conflict in the FALCON figures

[Southwire lists its own FALCON/ACSR/GA2](https://www.southwire.com/wire-cable/bare-aluminum-overhead-transmission-distribution/acsr/p/10180875) at 1,590 kcmil. Assume that nominal area for comparison, a conversion of 0.506707 mm² per kcmil and an aluminum density of 2,703 kg/m³. A straight kilometer then contains 2,178 kg of aluminum before stranding. Applying Prysmian's 66.56% share to the maximum 3,073 kg gives 2,045 kg, 6.1% below that comparison.

Prysmian does not specify that area in this declaration. We inferred the distance from the functional unit on page 8. The composition table also calls the shares a maximum while the text calls them an average. The difference flags a question about comparability. Obtain a matching Prysmian data sheet before using either metal quantity. The Southwire page was checked separately online and is outside the ten archived declarations.

## What these links do not show

- **Purchases.** The amounts describe the finished product. They leave out scrap, process water and other materials used up in production.
- **Input origin.** Prysmian describes its aluminum as made with hydropower, without naming a smelter. Gold Bond's "US" label for paper and gypsum describes the region of its emissions data. C-Crete says its materials come from within the US by truck (p. 10), but also lists sea freight (p. 5).
- **Volume.** We found no plant output in the declarations, so the recipes cannot be scaled to annual material demand.
- **Independent plant checks.** Verification covers the declaration as a whole. We did not check the plants or recipes against permits, customs records or site visits.

## Can this be done systematically?

Yes, with review. Plant, data year and composition appear in recognizable fields, so software can propose them. A reviewer still has to check scope and table layout. In the Prysmian and Kohler tables, text extraction separated values from their labels, so we read those from page images. The records in [epd_materials.json](epd_materials.json) were entered by hand. We have not measured the accuracy of automatic extraction.

The lab's PubMed and arXiv indexes offered little help. `lab-papers search` with `--source both --scope abstract` returned 11 records for `"environmental product declaration"`, one when adding `extraction` to the plural phrase, and none with `"bill of materials"`. From their titles, none was about mining EPDs.

**Next check.** Draw 50 US gypsum board and cable declarations at random from one program operator's list. Have two readers record plant, year and composition separately. Report how often a single US plant and a usable quantity appear together, and how often the readers agree.

## Replay

The tests and summary need no private files. Use `--plant-links` for the five point quantities tied to one US plant and a known data year without a flagged conflict. Each row retains its unit, denominator, manufacturer, declaration and source page. Input origin stays unknown. Use `--links` instead for all 17 rows, including the flagged estimates, ranges and plant groups.

```sh
just verify-epd-materials
python3 research/domestic-output/epd_materials.py --plant-links
```

With the ten private PDFs, this also checks every file digest and finds 104 cited phrases on their pages. The PDF reader needs the optional `cryptography` package for two files. The recipe uses the locally cached version 51.0.1.

```sh
just verify-epd-materials-data
```

Phrase checks confirm that the text is present. They do not confirm that it was read correctly.
