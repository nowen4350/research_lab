# Which of three import-heavy products are still made in the US?

**Factory records support US production in two of the three categories during 2022–24.** TOTO ran a sanitary-ware plant in Georgia. Prysmian made steel-core aluminum cable in Pennsylvania. The customs matches are our judgments. For mid-size liquid-filled transformers we found no source tying a qualifying unit to a US plant.

| HS92 | Product | Status | Years covered | Producer and plant |
| --- | --- | --- | --- | --- |
| 691010 | Porcelain sanitary fixtures | Confirmed | 2023, 2024 | TOTO, Morrow, Georgia |
| 761410 | Bare aluminum cable, steel core | Confirmed | 2023 | Prysmian, Williamsport, Pennsylvania |
| 850422 | Liquid-filled transformers, over 650 to 10,000 kVA | Unresolved | None | None confirmed |

This was a fixed exploratory sample. A product counts as confirmed when dated producer, filing or government evidence ties it to a US factory operating in at least one year of the window. Confirmed says nothing about volume or market share. Sources were read through December 22, 2026. The records, with file digests, are in [producers.json](producers.json).

## Porcelain sanitary fixtures

TOTO's annual securities reports list TOTO U.S.A. in Georgia as sanitary-ware production equipment (衛生陶器の生産設備). They also say none of the group's major facilities was idle.

- [Report filed June 27, 2023](https://disclosure2dl.edinet-fsa.go.jp/searchdocument/pdf/S100R4UY.pdf), PDF page 34: position at March 31, 2023, 734 employees.
- [Report filed June 25, 2024](https://disclosure2dl.edinet-fsa.go.jp/searchdocument/pdf/S100TRCX.pdf), PDF page 40: position at March 31, 2024, 696 employees, address given as Morrow. Page 9 describes the subsidiary's business as making sanitary ware and selling in the Americas.

**Product match.** Customs has classified [vitreous china toilets](https://open-gov.usebase.io/rulings/N243356) as porcelain or china under 6910.10 (ruling N243356, read on a mirror). An older [NIST profile](https://ws680.nist.gov/BEES/ProductListFiles/TOTO%20USA%20Toilets.pdf) describes toilets made from china clay at Morrow. The filings themselves give no customs code, so this step is our inference.

**Left out.** The [new Morrow building](https://www.totousa.com/press/toto-opens-224m-georgia-manufacturing-facility) opened in August 2025, after the window. Mansfield Plumbing's Ohio plant pages that we could date were from 2015. Kohler declarations naming Texas used 2016 data. The six newer Kohler declarations we opened, with 2021–24 data, name Mexico or Thailand.

## Bare aluminum cable with a steel core

Prysmian's [declaration for bare ACSR](https://na.prysmian.com/sites/na.prysmian.com/files/2025-08/EPD-Prysmian-TransPowr-ASCR-Bare-Overhead-Conductor.pdf), issued November 20, 2024, was independently verified through ASTM. ACSR is aluminum conductor, steel reinforced.

- Page 1 says the bare overhead portfolio is produced at Williamsport, Pennsylvania.
- Page 4 names the product, FALCON/ACSR/GA2, with aluminum wires over a galvanized steel core.
- Page 9 gives calendar 2023 as the period under review and says primary data cover every process under Prysmian's control.
- Page 10 says one Prysmian plant makes the whole category and draws and strands the conductor on site.

A [second declaration](https://na.prysmian.com/sites/na.prysmian.com/files/2025-08/EPD-Prysmian-TransPowr-ASCR-TW-Bare-Overhead-Conductor-and-TransPowr-ACSR-SD-Bare-Overhead-Conductor.pdf), issued November 18, 2024, covers trapezoidal and self-damping ACSR. It gives the same plant (page 1), steel core (page 3), 2023 period (page 8) and single-plant process (page 10).

**Product match.** Customs put uninsulated ACSR without fittings in 7614.10 ([ruling N220555](https://open-gov.usebase.io/rulings/N220555), read on a mirror).

**Limits.** Page 10 does not name its one plant, so we rely on page 1 for Williamsport. The declarations give no tonnage and do not establish where the aluminum or steel came from. We left out the plant's 2023 expansion announcement, later supply contracts and carbon-core cable.

## What is missing for transformers?

Two records cover different parts of the question.

- **Size.** Howard Industries told the Energy Department it makes "a very small number of 3,000, 3,750, and 5,000 kVA transformers per year" ([89 FR 29877](https://www.govinfo.gov/content/pkg/FR-2024-04-22/html/2024-07480.htm), citing Howard comment 116). The rule does not say where. We could not open the comment itself.
- **Place.** In November 2023 its chief executive spoke of "our production of our transformers in Laurel, Mississippi" ([Meridian Star](https://meridianstar.com/2023/11/03/howard-industries-cuts-ribbon-on-quitman-plant/)). He gave no sizes.

Howard makes many sizes. These sources leave open which ones it made in Laurel. Other leads had similar limitations.

| Lead | Why it does not settle the question |
| --- | --- |
| [DOE estimate](https://www.govinfo.gov/content/pkg/FR-2024-04-22/html/2024-07480.htm) that about 85% of liquid-immersed distribution transformer manufacturing is domestic, 89 FR 29987 | Pools all sizes, including the small units that sit below 650 kVA |
| [California seismic certificate OSP-0121](https://hcai.ca.gov/wp-content/uploads/2022/10/OSP-0121.pdf), October 25, 2022, pages 1 and 22 | Covers Cooper units to 10,000 kVA and a tested 10,000 kVA unit. Waukesha, Wisconsin is a mailing address, and no build date or plant is given |
| [Eaton's Waukesha investment](https://biztimes.com/eaton-makes-22-million-investment-in-waukesha-facility/), August 11, 2023 | Three-phase transformers, no ratings |
| [Newark, Delaware unit](https://www.vatransformer.com/delaware-install/), November 2024 | Rated 10/14 MVA, so its top rating is above the limit, and no plant is named |
| [Le Sueur, Minnesota award](https://www.cityoflesueur.com/AgendaCenter/ViewFile/Item/2685?fileID=3278) to Niagara of Buffalo | 10/11.2/14 MVA, and an award is not a delivery |

## What this changes

The [trade screen](README.md#products-whose-trade-reversed) stands as published. Ten of its 14 products are now unresolved, down from 12. High import shares coexisted with US factories in both confirmed cases.

The search started in the lab's PubMed and arXiv snapshots. An initial search returned five papers on conductor physics. We then checked these narrower queries on PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69` with `lab-papers search`, `--source both --scope abstract`, all years. All five returned zero matches. These indexes have limited coverage of factory records.

- `"steel reinforced" "aluminum conductor" manufacturing`
- `"vitreous china" Georgia manufacturing`
- `"pad mounted" "transformers" Mississippi`
- `"aluminum conductor" Williamsport`
- `"sanitary ware" Morrow Georgia`

The Rural Utilities Service materials list, the USITC wire and cable review and the Howard and Eaton docket letters refused automated download, so they remain unread.

Run `just verify-producers` from Git to check the sample, dates and recorded decisions. With the private archive, `just verify-producers-data` checks the six document digests in `.local/domestic-output/producers`. Each filename is the HS92 code, a hyphen and the one-based evidence position, such as `761410-1.pdf`. The two transformer records use `.html`. Reviewing the cited passages and the product match still takes judgment.

**Next check:** read Howard comment 116 in docket EERE-2019-BT-STD-0018 for a plant location. If it has none, look for a 2022–24 factory test report or nameplate for a liquid-filled unit with a top rating above 650 and at most 10,000 kVA. It must name the US plant.
