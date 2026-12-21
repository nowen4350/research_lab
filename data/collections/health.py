"""Medicare spending, openFDA drug and PubMed Central sources, with their two custom readers.

`catalog` merges `groups()`. `fetch.download` sends transport "pmc" to `download` here, and
`build.materialize` sends the readers named in `READERS` to `materialize` here.
"""

import json
from dataclasses import dataclass

import pyarrow as pa

from . import health_pmc

CMS = "https://data.cms.gov/sites/default/files/"
FDA = "https://download.open.fda.gov/drug/"
READERS = ("openfda", "pmc")

# Published fields kept from each openFDA record. Nested values are stored as JSON text.
RECALL = [
    "recall_number",
    "event_id",
    "status",
    "classification",
    "product_type",
    "recalling_firm",
    "state",
    "country",
    "recall_initiation_date",
    "center_classification_date",
    "report_date",
    "termination_date",
    "voluntary_mandated",
    "distribution_pattern",
    "product_description",
    "product_quantity",
    "code_info",
    "reason_for_recall",
    "openfda",
]
SHORTAGE = [
    "package_ndc",
    "generic_name",
    "company_name",
    "status",
    "availability",
    "shortage_reason",
    "dosage_form",
    "presentation",
    "therapeutic_category",
    "initial_posting_date",
    "update_date",
    "change_date",
    "discontinued_date",
    "update_type",
    "openfda",
]
REPORT = [
    "safetyreportid",
    "safetyreportversion",
    "receivedate",
    "receiptdate",
    "reporttype",
    "serious",
    "seriousnessdeath",
    "seriousnesshospitalization",
    "seriousnesslifethreatening",
    "seriousnessdisabling",
    "seriousnesscongenitalanomali",
    "seriousnessother",
    "primarysourcecountry",
    "occurcountry",
    "duplicate",
]
PATIENT = ["patientsex", "patientonsetage", "patientonsetageunit"]
PRODUCT = [
    "product_number",
    "brand_name",
    "active_ingredients",
    "dosage_form",
    "route",
    "marketing_status",
    "reference_drug",
    "te_code",
]
SUBMISSION = [
    "submission_type",
    "submission_number",
    "submission_status",
    "submission_status_date",
    "review_priority",
    "submission_class_code",
    "submission_class_code_description",
]
DRUG = [
    "drugcharacterization",
    "medicinalproduct",
    "activesubstance",
    "drugindication",
    "drugadministrationroute",
    "actiondrug",
]
REACTION = ["reactionmeddrapt", "reactionoutcome"]


def text(value):
    if value is None or isinstance(value, str):
        return value or None
    return json.dumps(value, sort_keys=True)


def pick(record, fields):
    return {name: text(record.get(name)) for name in fields}


def children(record, parent, items, fields):
    return [parent | {"ordinal": str(i)} | pick(x, fields) for i, x in enumerate(items or [], 1)]


def application(record):
    return pick(record, ["application_number", "sponsor_name"])


def report(record):
    return pick(record, ["safetyreportid"])


def patient(record):
    return record.get("patient") or {}


# Output table -> rows from one published record.
TABLES = {
    "drug_recalls": lambda r: [pick(r, RECALL)],
    "drug_shortages": lambda r: [pick(r, SHORTAGE)],
    "drug_products": lambda r: children(r, application(r), r.get("products"), PRODUCT),
    "drug_submissions": lambda r: children(r, application(r), r.get("submissions"), SUBMISSION),
    "event_reports": lambda r: [pick(r, REPORT) | pick(patient(r), PATIENT)],
    "event_drugs": lambda r: children(r, report(r), patient(r).get("drug"), DRUG),
    "event_reactions": lambda r: children(r, report(r), patient(r).get("reaction"), REACTION),
}


def openfda(archive, tables):
    (name,) = archive.namelist()
    payload = json.loads(archive.read(name))
    records = payload["results"]
    page = payload["meta"]["results"]
    if len(records) != min(page["limit"], page["total"] - page["skip"]):
        raise ValueError(f"Incomplete openFDA file {name}")
    return {table: [row for r in records for row in TABLES[table](r)] for table in tables}


def materialize(db, key, archive, source):
    if source.reader == "openfda":
        tables = openfda(archive, source.checks)
    elif source.reader == "pmc":
        tables = health_pmc.tables(archive)
    else:
        raise ValueError(f"Unknown reader for {key}")
    if tables.keys() != source.checks.keys():
        raise ValueError(f"Unexpected tables for {key}")
    for table, rows in tables.items():
        if not rows:
            raise ValueError(f"No rows for {table}")
        schema = pa.schema([(name, pa.string()) for name in rows[0]])
        db.from_arrow(pa.Table.from_pylist(rows, schema=schema)).create(table)


def download(source):
    return health_pmc.download(source.url), {}


def groups():
    from .catalog import Source

    @dataclass(frozen=True)
    class HealthSource(Source):
        """A source whose layout is handled by this module instead of the shared readers."""

        def __post_init__(self):
            if self.reader not in READERS or self.transport not in {"zip", "pmc"}:
                raise ValueError("Unsupported transport or reader")
            if not self.checks or not set(self.allow_partial) <= self.checks.keys():
                raise ValueError("Missing or invalid table checks")

    def cms(name, path, check):
        return Source(CMS + path, {name: check}, name + ".csv", transport="plain")

    def fda(path, **checks):
        return HealthSource(FDA + path, checks, reader="openfda")

    medicare = {
        name: cms(name, path, check)
        for name, path, check in [
            (
                "medicare_geography",
                "2026-04/cc600d1e-d475-4b0e-80dc-1f64c01ca68c/2014-2024%20Original%20Medicare"
                "%20Geographic%20Variation%20Public%20Use%20File.csv",
                "YEAR::INTEGER BETWEEN 2014 AND 2024 AND CASE BENE_GEO_LVL "
                "WHEN 'County' THEN length(BENE_GEO_CD)=5 WHEN 'State' THEN "
                "length(BENE_GEO_CD)=2 OR BENE_GEO_DESC IN ('Territory','ZZ') "
                "ELSE BENE_GEO_LVL='National' END",
            ),
            (
                "medicare_part_d",
                "2026-06/98218f98-166c-4723-8438-c344a4ef96a6/DSD_PTD_RY26_P04_V10_DY24_BGM.csv",
                "Gnrc_Name IS NOT NULL AND Mftr_Name IS NOT NULL AND Tot_Spndng_2024::DOUBLE>=0",
            ),
            (
                "medicare_part_b",
                "2026-06/6616fc91-eb70-404c-9f27-1448e47a3a73/"
                "DSD_PTB_RY26_P06_V10_DYT24_HCPCS-%20260602.csv",
                "length(HCPCS_Cd)=5 AND Tot_Spndng_2024::DOUBLE>=0",
            ),
            (
                "medicare_drug_geography",
                "2026-05/3e80b44e-5a87-4414-959a-b6a7c8c18720/MUP_DPR_RY26_P04_V10_DY24_Geo.csv",
                "Prscrbr_Geo_Lvl IN ('National','State') AND Gnrc_Name IS NOT NULL "
                "AND Tot_Clms::BIGINT>0 AND Tot_Drug_Cst::DOUBLE>=0",
            ),
            (
                "medicare_service_geography",
                "2026-05/e534c74b-79b8-4892-8a95-5a17e2dfec9f/MUP_PHY_R26_P05_V10_D24_Geo.csv",
                "Rndrng_Prvdr_Geo_Lvl IN ('National','State') AND length(HCPCS_Cd)=5 "
                "AND Tot_Srvcs::DOUBLE>0 AND Avg_Mdcr_Pymt_Amt::DOUBLE>=0",
            ),
            (
                "medicare_hospitals",
                "2026-04/d9525c59-002b-45b3-af22-c81061a62dcd/mup_inp_ry26_p04_v10_dy24_prv.csv",
                "length(Rndrng_Prvdr_CCN)=6 AND Tot_Dschrgs::BIGINT>0",
            ),
            (
                "medicare_hospital_services",
                "2026-04/828defb5-c9e6-4442-8c1b-f27bc0799daf/MUP_INP_RY26_P03_V10_DY24_PrvSvc.CSV",
                "length(Rndrng_Prvdr_CCN)=6 AND length(DRG_Cd)=3 AND Tot_Dschrgs::BIGINT>0",
            ),
        ]
    }
    date = "regexp_full_match({}, '[0-9]{{8}}')".format
    openfda_drug = {
        "approvals": fda(
            "drugsfda/drug-drugsfda-0001-of-0001.json.zip",
            drug_products="regexp_full_match(application_number, '(ANDA|NDA|BLA)[0-9]+')",
            drug_submissions="regexp_full_match(application_number, '(ANDA|NDA|BLA)[0-9]+')"
            " AND submission_type IS NOT NULL",
        ),
        "recalls": fda(
            "enforcement/drug-enforcement-0001-of-0001.json.zip",
            drug_recalls="(recall_number IS NOT NULL OR classification='Not Yet Classified')"
            " AND event_id IS NOT NULL AND recalling_firm IS NOT NULL AND " + date("report_date"),
        ),
        "shortages": fda(
            "shortages/drug-shortages-0001-of-0001.json.zip",
            drug_shortages="generic_name IS NOT NULL AND status IS NOT NULL",
        ),
        "events": fda(
            "event/2026q3/drug-event-0013-of-0036.json.zip",
            event_reports="safetyreportid IS NOT NULL AND " + date("receivedate"),
            event_drugs="safetyreportid IS NOT NULL AND medicinalproduct IS NOT NULL",
            event_reactions="safetyreportid IS NOT NULL AND reactionmeddrapt IS NOT NULL",
        ),
    }
    pmc = {
        "pmc": HealthSource(
            health_pmc.URL,
            {
                "articles": "regexp_full_match(pmcid, 'PMC[0-9]+') AND title IS NOT NULL "
                "AND license IN ('CC BY','CC0') AND year::INTEGER BETWEEN 2022 AND 2025",
                "article_sections": "length(body)>0",
            },
            transport="pmc",
            reader="pmc",
        )
    }
    return {"medicare-v1": medicare, "openfda-drug-v1": openfda_drug, "pmc-drug-safety-v1": pmc}
