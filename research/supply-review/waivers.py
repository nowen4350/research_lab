"""Use published Made in America identifiers. Preserve type, adverse decisions and no match."""

import csv
import json
import re

from chain_views import HERE, read, results, sql
from ledger_inputs import verify

from data.evidence import anchors

FILES = read(HERE / "waivers.json")


def identifier(text):
    code = re.sub("[- ]", "", text.upper())
    return code if re.fullmatch("[A-Z0-9]{10,17}", code) else None


def parse(raw):
    seen = set()
    for filename, record in FILES.items():
        path = raw / filename
        verify(path, record)
        if path.suffix == ".html":
            anchors(path, record)
            continue
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        if len(rows) != record["rows"]:
            raise ValueError(f"Check {filename} coverage")
        for r in rows:
            if r["Agency_Name"] != "Department of Defense":
                continue
            key = r["_id"]
            if not key or key in seen:
                raise ValueError("Missing or duplicate waiver ID")
            seen.add(key)
            urgent = filename.startswith("urgent-")
            col = (
                "Contract_Number"
                if urgent
                else next(k for k in r if k.startswith("Procurement_Instrument"))
            )
            contract = identifier(r[col])
            request = identifier(r.get("Solicitation_ID", ""))
            kind = "Urgent" if urgent else r["Waiver_Type"]
            items = json.loads(r["Waived_Item(s)_JSON"] or "[]")
            for item in items or [{}]:
                yield (
                    key,
                    kind,
                    r["Request_Status"],
                    r["OMB_Determination"],
                    r["created"][:10],
                    r.get("Date_Signed") or None,
                    contract,
                    request,
                    (item.get("psc") or "")[:4],
                    (item.get("naics") or "")[:6],
                    r.get("Identify_whether_urgency_may_have_contributed_to_the_nonavailability"),
                    item.get("product_name"),
                )


def match(db, raw):
    db.execute("""CREATE OR REPLACE TEMP TABLE waivers(
       waiver VARCHAR,kind VARCHAR,status VARCHAR,determination VARCHAR,created DATE,signed DATE,
       piid VARCHAR,solicitation VARCHAR,psc VARCHAR,industry VARCHAR,
       urgency VARCHAR,item VARCHAR)""")
    db.executemany("INSERT INTO waivers VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", list(parse(raw)))
    sql(db, "waivers")
    summary = results(
        db,
        """WITH one AS (
        SELECT w.kind,w.status,w.waiver, bool_or(w.piid IS NOT NULL OR w.solicitation IS NOT NULL)
             AS usable, count(l.award)>0 AS candidate,coalesce(bool_or(l.same_pair),false) AS coded,
             coalesce(bool_or(l.same_pair AND l.via='instrument'),false) AS instrument,
             coalesce(bool_or(l.same_pair AND l.same_day AND l.via='instrument'),false) AS dated
        FROM waivers w LEFT JOIN waiver_links l USING(waiver)
        GROUP BY w.kind,w.status,w.waiver)
        SELECT kind,status,count(*) AS listings,countif(usable) AS usable,
           countif(candidate) AS candidate,countif(coded) AS coded,
           countif(instrument) AS instrument,
           countif(dated) AS dated FROM one GROUP BY kind,status ORDER BY kind,status""",
    )
    examples = results(
        db,
        """SELECT w.item,w.signed::VARCHAR AS signed,w.urgency,
         count(DISTINCT l.award) AS agreements,count(DISTINCT c.award) AS orders,
         count(DISTINCT c.uei) AS recipients,
         min(c.origin) AS first_origin,max(c.origin) AS last_origin,
         countif(c.origin IS NULL) AS unknown_origin
       FROM waivers w JOIN waiver_links l USING(waiver)
       LEFT JOIN current_actions c ON c.vehicle=w.piid AND c.obligation>0 AND c.uei=l.uei
          AND c.vehicle_agency=split_part(l.award,'_',4)
          AND c.psc=w.psc AND c.industry=w.industry AND c.signed_day>=w.signed
       WHERE w.kind='Urgent' AND w.piid LIKE 'SP8000%' AND l.via='instrument'
           AND l.same_pair AND l.same_day AND l.award LIKE 'CONT_IDV_%'
       GROUP BY w.item,w.signed,w.urgency ORDER BY signed""",
    )
    return {"coverage": summary, "dated_materials": examples}
