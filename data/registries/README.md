# Environmental registry inputs

Use `python -m data.registries.sources .local/registries` in the locked environment to verify the five cached inputs by SHA-256 and byte count. Add `--fetch` only for missing sources. [The manifest](inputs.json) pins provider bytes before packing. Live URLs can change. A changed file fails verification and needs a new edition. Keep private copies for exact replay.

The loader retains the EPA national ZIP and Shanghai PDF directly. It gzips the two annual CSVs and Beijing HTML locally. Keep the original bytes separate from the graph. Only the facility and industry files are extracted from the national ZIP, one at a time under Linux shared memory. Allow at least 3 GB of free shared memory plus RAM for the in-memory database. Do not publish private inputs, street addresses or contact details.

| Source | What one row means |
| --- | --- |
| [EPA FRS](https://www.epa.gov/frs/epa-state-combined-csv-download-files) | A registered location or associated industry record, December 2026 download |
| [US TRI](https://www.epa.gov/toxics-release-inventory-tri-program/tri-basic-data-files-calendar-years-1987-present) | A 2024 reporting record with facility identifiers and standardized parent label |
| [Canada NPRI](https://open.canada.ca/data/en/dataset/348504f1-43a6-4e0c-aee5-fc470b1dc888) | A 2024 reporting record with an NPRI ID and company label |
| [Beijing](https://sthjj.beijing.gov.cn/bjhrb/index/xxgk69/sthjlyzwg/wrygl/743588967/index.html) | A 2025 listed unit in a district and category, with a reported credit or organization code |
| [Shanghai](https://sthj.sh.gov.cn/hbzhywpt5151/hbzhywpt5070/20250401/61f9c8fbde9a45af8fae5204db53d318.html) | A 2025 name and district within a category, no registry identifier in the list |

The [municipal readers](municipal.py) check section order, row numbering and totals in six categories. They preserve Chinese names and remove a trailing hazardous waste category annotation in Shanghai. The [North American readers](north_america.py) use string identifiers and project the fields needed for the [registry study](../../research/company-evidence/registries.md). These sources have different reporting thresholds, dates and definitions. Never sum reporting rows as facilities.

## Further sources to evaluate

These are leads. The five inputs above are the acquired snapshots.

| Jurisdiction | First use | Source |
| --- | --- | --- |
| China | Verify legal registration and look for separately reported operating locations. No nationwide open bulk export was confirmed in this pass. | [GSXT](https://www.gsxt.gov.cn/index.html), [MEE permit disclosures](https://permit.mee.gov.cn/) |
| France | Distinguish one enterprise from multiple establishments using SIREN and SIRET. Include closed establishments when testing historical alignment. | [INSEE Sirene](https://www.insee.fr/fr/information/3591226) |
| Mexico | Compare activity, size and locality at establishment level. Check directory coverage before treating omissions as closures. | [INEGI DENUE](https://www.inegi.org.mx/app/mapa/denue/) |
| EU | Compare reporting facilities and installations for industrial activities. The dataset page returned HTTP 503 during acquisition. | [Industrial Emissions Portal](https://industry.eea.europa.eu/industrial-emissions/dataset) |
| Australia | Annual reporting sites subject to reporting criteria. | [National Pollutant Inventory](https://www.dcceew.gov.au/environment/protection/npi/data) |
| Japan | Corporate number, name and head office details. | [National Tax Agency](https://www.houjin-bangou.nta.go.jp/en/setsumei/) |
| UK | Downloadable live company register. Keep registered office separate from production evidence. | [Companies House](https://download.companieshouse.gov.uk/en_output.html) |

Prioritize France for a benchmark because the unit of identity is explicit. Mask establishment identifiers and compare office-only, name-only and local address rules against documented entity membership on unseen enterprises. For China, prioritize city lists containing both identifiers and operating addresses. Shenzhen's updated 2025 PDF was excluded because the secure connection failed certificate verification.
