# Protocol for the recall origin benchmark

Fixed on 25 December 2026, before any prediction was joined to a label dated 2024 or later.

## Question

How much does known manufacturer linkage improve identification of Chinese manufacture for civilian products in later US CPSC recalls?

## Data and split

- Source: the [CPSC recall API](https://www.cpsc.gov/Recalls/CPSC-Recalls-Application-Program-Interface-API-Information), retrieved 25 December 2026, 10,144 notices dated 1973 to 17 December 2026. The raw file has SHA-256 `a963c1bf96862f1c46688ff6ad44cc2332e655d41f24a0751aae6a6aeefaa43a`.
- Label: `ManufacturerCountries`, as reported by CPSC. The target is membership of China in the reported set. Hong Kong, Macau and Taiwan keep their own labels.
- Inputs: product names, title, and the names and stated locations of manufacturers, importers and distributors. The description is excluded because it sometimes states the origin. Country words are removed from product names.
- Tuning trained on notices before 2022 and scored 2022–2023. The final fit uses notices before 2024. The test covers every notice from 1 January 2024.

## What had been seen

This is a retrospective test. Labels arrive in the same public file as inputs. Before this protocol the author saw country totals over all years combined, yearly counts of filled fields, and four sample notices, one of them from December 2026 with its country cut off. Individual labels and country counts for 2024–2026 were not viewed. Parsing rules, parameters and product families were chosen from notices before 2024.

## Methods

1. **Address rule.** Any US firm address implies US manufacture. Otherwise return the foreign countries in firm addresses. No address means unknown.
2. **Link rule.** Match normalized names to notices from 2003 to 2023. Try manufacturer, then importer or distributor, then the brand in the title. Return every country in at least 67% of linked notices. No link means unknown.
3. **Estimate.** Fit naive Bayes for one country at a time on product words and the stated role and location of firms. Shrink toward linked history with a prior weight of three notices. China is called at a probability of 0.5.

The full estimate adds two kinds of manufacturer evidence to everything else: the named manufacturer's history, and its presence and stated location. Ablations remove each. A manufacturer address in China is close to the label, since CPSC reports both. Notices without a foreign manufacturer address therefore form their own stratum.

## Primary comparisons

1. Balanced accuracy of the full estimate minus the same estimate without manufacturer evidence.
2. Share of all labelled notices classified correctly by the link rule minus the address rule. Unknown counts as not classified.

Intervals are 95% percentile bootstraps over 2,000 draws of firm clusters. Manufacturer evidence improves identification if the lower bound of the first comparison exceeds zero. A gain of 0.02 or more is treated as material.

## Secondary comparisons

False positives, recall, precision, coverage, Brier score, calibration, novel firms, exclusion of similar repeat products, single-country labels, component annotations, years, product families, other countries, and links that update with strictly earlier notices. These carry no multiplicity adjustment. Missing and unparsed labels are counted and left out of accuracy.
