"""US import series, selected BLS industry extracts and Global Fund purchase measures."""

import json

import pyarrow as pa

HS = ("3002", "3004", "3005", "3006", "9018", "9019", "9021", "9022", "9402")
INDUSTRIES = ("3254", "3391", "3345", "4242", "6215", "6221", "3251", "3261", "4234", "4931")
PQR = (
    "https://insights.theglobalfund.org/t/Public/views/"
    "PriceQualityReportingTransactionSummary/TransactionSummary.csv?:showVizHome=no&:refresh=yes"
)


def groups(source):
    imports = {
        "partners": source(
            "https://comtradeapi.un.org/files/v1/app/reference/partnerAreas.json",
            {"partners": "PartnerCode IS NOT NULL"},
            "partners.json",
            transport="plain",
            reader="indicator",
        )
    }
    for code in HS:
        key = "import" + code
        imports[key] = source(
            "https://comtradeapi.un.org/public/v1/preview/C/A/HS?period=2024"
            f"&reporterCode=842&cmdCode={code}&flowCode=M&partner2Code=0&customsCode=C00"
            "&motCode=0&maxRecords=500",
            {key: f"cmdCode='{code}' AND reporterCode=842 AND flowCode='M' AND refYear=2024"},
            key + ".json",
            transport="plain",
            reader="indicator",
        )
    return {
        "qcew-v1": {
            "qcew": source(
                "https://data.bls.gov/cew/data/files/2024/csv/2024_annual_singlefile.zip",
                {"qcew": "year='2024' AND area_fips IS NOT NULL"},
                "2024.annual.singlefile.csv",
                transport="stream",
            )
        },
        "medical-imports-v1": imports,
        "employment-v1": {
            "employment_" + code: source(
                f"https://data.bls.gov/cew/data/api/2025/a/industry/{code}.csv",
                {"employment_" + code: f"industry_code='{code}' AND year='2025'"},
                code + ".csv",
                transport="plain",
            )
            for code in INDUSTRIES
        },
        "global-fund-v1": {
            "global_fund": source(
                PQR,
                {"global_fund": '"Primary Key" IS NOT NULL AND "Measure Names" IS NOT NULL'},
                "purchases.csv",
                transport="csv_stream",
                max_bytes=300_000_000,
            )
        },
    }


def materialize(db, key, archive, source):
    payload = json.loads(archive.read(source.member))
    if key == "partners":
        rows = [
            {k: r[k] for k in ("PartnerCode", "PartnerDesc", "PartnerCodeIsoAlpha3")}
            for r in payload["results"]
            if r.get("PartnerCode") is not None
        ]
    else:
        rows = payload["data"]
        if len(rows) != payload["count"] or len(rows) >= 500:
            raise ValueError("Incomplete Comtrade preview")
    db.from_arrow(pa.Table.from_pylist(rows)).create(key)
