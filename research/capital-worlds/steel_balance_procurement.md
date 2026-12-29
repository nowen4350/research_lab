# Did the canner cover a customer's fall pack?

**USDA went back to suppliers and got awards covering about 46% of a gap in canned vegetables.** Seneca Foods, itself seeking relief on steel imports, accounted for 47% of the second award. This is direct evidence of a buyer getting only part of the quantity it requested and of a named packer stepping in. [Neither it nor the steel evidence](steel_balance.md#two-claims-about-the-same-steel) tells us that steel was the binding constraint.

## Definite delivery in late 2022

The [April 20 solicitation](https://www.ams.usda.gov/sites/default/files/2000008498%20-%20Bid%20Invitation.pdf#page=1) for federal food programs specified products, case counts, destination ZIPs and delivery windows in October–December 2022. Use all eight materials with 24 No. 300 cans per case, per the [April 2021 specification, pp. 8 and 26](https://www.ams.usda.gov/sites/default/files/media/Commodity_Specification_for_Canned_Vegetables_April_2021.pdf#page=26). [May 18 awards](https://www.ams.usda.gov/sites/default/files/2000008498%20-%20PCA%20Report.pdf#page=1) covered only 54.64% by cases. A [June 3 invitation](https://www.ams.usda.gov/sites/default/files/2000008589%20-%20Bid%20Invitation.pdf#page=1) repeated all six outstanding quantities. Both say “Definite Delivery” and identify **destination quantities as adjustable estimates** on p. 2. Offers, market conditions, recipient needs and program decisions can change them. The [June 27 awards](https://www.ams.usda.gov/sites/default/files/2000008589%20-%20PCA%20Report.pdf#page=1) fully covered cream corn and barely reduced the carrot gap. Peas received no award in either round.

| Material | Initial cases | May awards | June awards | Remaining if both ZIP changes accepted |
| --- | ---: | ---: | ---: | ---: |
| Green beans 100306 | 255,960 | 255,960 | 0 | 0 |
| Carrots 100308 | 131,220 | 64,800 | 9,720 | 56,700 |
| Cream corn 100310 | 63,180 | 29,160 | 34,020 | 0 |
| Whole corn 100311 | 234,090 | 99,450 | 130,050 | 4,590 |
| Peas 100314 | 97,200 | 0 | 0 | 97,200 |
| Vegetable mix 100320 | 170,100 | 0 | 63,180 | 106,920 |
| Diced tomatoes 100328 | 113,400 | 102,060 | 0 | 11,340 |
| Sliced potatoes 100331 | 67,320 | 67,320 | 0 | 0 |
| **Total** | **1,132,470** | **618,750** | **236,970** | **276,750** |

* **Test for repeated need.** I looked for repeat orders after seeing a shortfall list. The readings are selected on the outcomes. The [reader](steel_balance_tenders.py) checks 1,440 and 388 requested items. Sum split award rows before matching. All 987 and 196 rows reconcile with the printed supplier totals and the quantities on 907 and 182 items. The unawarded quantities match both shortfall lists. The five institutional 6/#10 products are separate. Their May gap was 88,464 of 406,752 cases.
* **Dates and destinations.** Match by material code, delivery window, ZIP and number of cases, preserving multiplicity. No match to a previously awarded item is needed. Of 388 later lots **386 match** for 512,281 of 513,720 cases. Both other lots change only ZIP. The contracts do not include an explicit link between the solicitations. Holding the requests fixed, the later awards cover 236,271 cases strictly or 236,970 allowing the changed ZIP. That leaves **276,750 to 277,449 cases**, or **6,642,000 to 6,658,776 cans**. Strict recovery was 81,741 of 237,780 cases for October, 43,650 of 124,650 for November and 110,880 of 151,290 for December. Allow unrelated later demand and recovery could instead be zero.
* **Who could supply?** Seneca is absent from eight winning contractors in May. It took [112,140 cases in June](https://www.ams.usda.gov/sites/default/files/2000008589%20-%20PCA%20Report.pdf#page=8), including 48,960 whole corn and the entire mixed-vegetable award. USDA gives vendor constraints for 61,290 remaining cases and no offers for 215,460. The [first amendment](https://www.ams.usda.gov/sites/default/files/2000008498%20-%20Amendment%201.pdf) allowed 2021 or 2022 crops packed in 2022. The [second](https://www.ams.usda.gov/sites/default/files/2000008498%20-%20Amendment%202.pdf) imposed kosher certification for whole corn and beans. The June solicitation repeats these conditions and warns of possible limits on new suppliers. These constraints can affect bids even with steel available.

These are **unawarded requests at two decisions**, with no observation here of releases from stock, actual delivery, can composition or missed meals. If all issued awards arrived, the unserved *original* requirement after other cover could still lie anywhere from zero to 277,449 cases under the two matching rules. Failed deliveries could put more at risk. The comparable exposure to steel is unmeasured. Both cases and steel weights remain in their own units.

## Reproduction

The [study replay](steel_balance.md#evidence-and-replay) checks all private originals, extracted quantities and [public aggregates](steel_balance_results.json). The code joins invitation and award numbers privately. It keeps locations and individual bid lines out of the public result. No holdout or changes to any forecasts.
