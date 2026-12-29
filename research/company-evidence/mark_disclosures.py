"""Check the public company disclosures behind the expanded parent search."""

import re
from itertools import chain

from mark_records import decoded, require
from pypdf import PdfReader


def compact(pdf, page):
    return "".join(pdf.pages[page - 1].extract_text().split())


def company_rows(text):
    """Sunward 2025 consolidated group table, pages 145 through 147."""
    _, header, table = text.partition("直接 间接")
    require(header, "Missing issuer table header")
    lines = table.split("在子公司的持股比例不同于表决权比例")[0].strip().splitlines()
    require(lines, "Empty group table")
    for line in lines:
        record = re.match(r"^(.+?) [\d,]+\.\d\d ", line)
        require(record, "Check the name and capital columns")
        yield record[1].strip()


def ownership(files):
    for key, authority, shares, control in [
        ("av23r", 23, 130, 138),
        ("av24", 27, 145, 154),
        ("av25", 25, 145, 154),
        ("av26h", 19, 112, 121),
    ]:
        pdf = PdfReader(files[key + ".pdf"])
        terms = compact(pdf, authority).split("AvmaxAircraftLeasingInc.", 1)
        require(
            len(terms) == 2
            and "本地化运营为主" in terms[1][:90]
            and "超过当地公司权限事项需提交总部审批" in terms[1][:90],
            "Check delegated authority",
        )
        company = compact(pdf, shares)
        for label in ["AvmaxAircraftLeasingInc.", "AvmaxAviationServicesInc."]:
            field = company.split(label, 1)
            require(len(field) == 2 and "100.00%收购" in field[1][:43], "Check indirect holdings")
        require(
            "公司最终控制方是广州市人民政府" in compact(pdf, control), "Check municipal control"
        )
        if key == "av25":
            rows = list(
                chain.from_iterable(
                    company_rows(pdf.pages[idx - 1].extract_text()) for idx in (145, 146, 147)
                )
            )
    require(len(rows) == 89, "Check all Sunward rows")
    av = compact(PdfReader(files["avcorp.pdf"]), 2)
    require(
        "AvmaxAircraftLeasingInc.,AvmaxAviationServicesInc." in av
        and "wholly-ownedsubsidiariesofAvmaxGroupInc." in av,
        "Check the Canadian subsidiary statement",
    )
    return rows


def filing_checks(files):
    # Exact snippets only to verify numerical columns. Interpretation stays in the note.
    for key, page in [("broad25", 196), ("prest26h", 137)]:
        passage = compact(PdfReader(files[key + ".pdf"]), page)
        require(
            "美国佩特来为公司间接持股100%" in passage
            and "PrestoliteElectricIncorporated" in passage
            and "PrestoliteTrademarksLLC" in passage
            and "五家子公司100%" in passage,
            "Check the two distinct US companies",
        )
    loan = PdfReader(files["dill24.pdf"])
    require(
        "香港隆威公司全资子公司45%" in compact(loan, 10)
        and "保隆控股公司全资子公司45%" in compact(loan, 11)
        and "从DILL借入款项余额为64,452.57万元" in compact(loan, 11),
        "Check the two shareholders and loan units",
    )


def aircraft(db, files):
    rows = ownership(files)
    filing_checks(files)
    db.execute("CREATE TEMP TABLE sunward(label VARCHAR)")
    db.executemany("INSERT INTO sunward VALUES (?)", [(label,) for label in rows])
    result = db.execute("""
      WITH searched AS (
        SELECT DISTINCT label,firm(label) AS k FROM sunward
        WHERE regexp_matches(label,'^[A-Za-z]')
      ), hits AS (
        SELECT * FROM vendors SEMI JOIN searched USING(k)
      )
      SELECT (SELECT count(*) FROM searched),
        count(DISTINCT k),count(DISTINCT seller),
        count(DISTINCT seller) FILTER(pk='SUNWARDINTELLIGENTEQUIPMENTCOLTD'),
        count(DISTINCT seller) FILTER(country IN ('CA','CAN') AND state='AB')
      FROM hits""").fetchone()
    latin, keys, ids, linked, province = result
    # The prime label changed. Compare stable IDs. No inference from an order number alone.
    orders = db.execute("""
      SELECT DISTINCT award,buyer FROM industrial_reports WHERE series='aircraft'
    """).fetchall()
    require(len(orders) == 5, "Check the prime set")
    for code, buyer in orders:
        record = decoded(files[code.split("_")[2] + ".json"])
        require(
            record["generated_unique_award_id"] == code
            and record["recipient"]["recipient_uei"] == buyer,
            "Check the prime ID",
        )
    return [
        dict(
            rows=len(rows),
            latin=latin,
            keys=keys,
            ids=ids,
            explicit=linked,
            province=province,
            primes=len(orders),
        )
    ]
