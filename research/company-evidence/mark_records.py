"""Check reviewed primary documents and cross-record joins. No live API traffic."""

import json
import unicodedata
from collections import Counter
from decimal import Decimal
from html.parser import HTMLParser

from mark_inputs import HERE, file_digest


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decoded(path):
    return json.loads(path.read_bytes(), parse_float=Decimal)


def evidence(folder):
    manifest = decoded(HERE / "mark_evidence.json")
    private = manifest["private_review"]
    files = {}
    for name, entry in {**manifest["documents"], private["name"]: private}.items():
        path = folder / name
        if (
            entry.get("bytes", path.stat().st_size) != path.stat().st_size
            or file_digest(path) != entry["sha256"]
        ):
            raise ValueError(f"Missing or changed evidence {name}")
        files[name] = path
    require(len(files) > 1, "Empty manifest")
    return files


class Shareholdings(HTMLParser):
    """Use only numbered eight-column rows in the two issuer tables."""

    def __init__(self):
        super().__init__()
        self.rows = {}
        self.row = []
        self.active = False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
            self.active = False
        if tag in ("td", "th"):
            self.row.append("")
            self.active = True

    def handle_data(self, text):
        if self.active and self.row:
            self.row[-1] += text

    def handle_endtag(self, tag):
        if tag in ("th", "td"):
            self.active = False
        if tag == "tr" and len(self.row) == 8:
            row = [" ".join(v.split()) for v in self.row]
            if row[0].isdigit():
                require(row[0] not in self.rows, "Repeated issuer row")
                self.rows[row[0]] = row


def chain(rows, start):
    """Follow numbered 100% links only. Never fill a missing or composite parent."""
    seen = []
    while start != "1":
        require(start not in seen and start in rows, "Broken or cyclic shareholding")
        row = rows[start]
        require(row[5] == "100.00%", "Chain includes a partial share")
        seen.append(start)
        start = row[6]
    require(rows["1"][1] == "KION GROUP AG", "Unexpected group")
    return seen + ["1"]


def shareholder_check(db, files):
    rows = []
    for year, file, n, still, linde in [
        (2024, "kionshares24.html", 193, "114", "84"),
        (2025, "kionshares.html", 184, "106", "83"),
    ]:
        p = Shareholdings()
        p.feed(files[file].read_text())
        require(len(p.rows) == n, "Issuer table drift")
        require(chain(p.rows, "10") == ["10", "13", "14", "1"], "US path changed")
        require(chain(p.rows, "11") == ["11", "16", "13", "14", "1"], "German path changed")
        require(chain(p.rows, still) == [still, linde, "1"], "STILL path changed")
        for _, name, _, country, _, _, _, _ in p.rows.values():
            plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
            rows.append((year, name, plain, country))
    db.execute("CREATE TEMP TABLE issuer(y INT, label VARCHAR, plain VARCHAR, nation VARCHAR)")
    db.executemany("INSERT INTO issuer VALUES (?,?,?,?)", rows)
    # Audit both normalizations, even in jurisdictions outside the detailed cases.
    r = db.execute("""
        SELECT y,count(*),countif(firm(label) IN (SELECT k FROM vendors WHERE k IS NOT NULL)),
               countif(firm(plain) IN (SELECT k FROM vendors WHERE k IS NOT NULL))
        FROM issuer GROUP BY 1 ORDER BY 1""")
    return [dict(year=y, rows=n, exact=exact, folded=fold) for y, n, exact, fold in r.fetchall()]


def same_address(db, snapshot):
    r = snapshot["recipient"]
    loc = r["location"]
    # One spelled-out street suffix. No fuzzy matching and no address exported.
    result = db.execute(
        r"""
      SELECT count(*),count(DISTINCT serial_no) FROM raw_owner
      WHERE serial_no IN ('88636062','88636073') AND own_type_cd='30'
        AND firm(own_name)=firm(?) AND firm(own_addr_city)=firm(?)
        AND own_addr_state_cd=? AND left(own_addr_postal,5)=?
        AND firm(regexp_replace(upper(own_addr_1),'\bDRIVE\b','DR'))=
            firm(regexp_replace(upper(?),'\bDRIVE\b','DR'))""",
        [
            r["recipient_name"],
            loc["city_name"],
            loc["state_code"],
            loc["zip5"],
            loc["address_line1"],
        ],
    )
    require(result.fetchone() == (2, 2), "Distributor address cross-check failed")


def award_check(db, files):
    # Compare totals only where one positive action explains the balance.
    count = 0
    for stem in (
        "ledaward",
        "nexaward",
        "yaham-award",
        "H9227725PT004",
        "SPE8EL26FW0G9",
        "W912NW25P0041",
        "SPE8EL25FJ4Q9",
        "W81K0025PA134",
        "N6426725FG101",
        "SPE8E325FB11V",
        "SPE8E325FB1VT",
        "SPE7L125F0506",
        "SPE7L325F0928",
        "SPE7L225F0067",
        "SPE7L326F0063",
        "SPE7L126F7303",
    ):
        award = decoded(files[stem + ".json"])
        r = award["recipient"]
        match = db.execute(
            """
          SELECT count(*) FROM prime WHERE award=? AND seller=? AND label=?
           AND day=?::DATE AND amount=? AND amount>0 AND words(wording)=words(?)""",
            [
                award["generated_unique_award_id"],
                r["recipient_uei"],
                r["recipient_name"],
                award["date_signed"],
                award["total_obligation"],
                award["description"],
            ],
        ).fetchone()
        require(match == (1,), "Award discrepancy " + stem)
        count += 1
    same_address(db, decoded(files["yaham-award.json"]))
    return count


def contract_pair(order, vehicle):
    """An offer on the underlying contract need not be an offer on this order."""
    parent = order["parent_award"]
    fields = vehicle["latest_transaction_contract_data"]
    period = vehicle["period_of_performance"]
    offers = order["latest_transaction_contract_data"]["number_of_offers_received"]
    require(
        parent["generated_unique_award_id"] == vehicle["generated_unique_award_id"]
        and parent["piid"] == vehicle["piid"]
        and order["recipient"]["recipient_uei"] == vehicle["recipient"]["recipient_uei"]
        and period["start_date"] <= order["date_signed"] <= period["end_date"]
        and parent["multiple_or_single_aw_desc"] == fields["multiple_or_single_award_description"],
        "Order and underlying contract disagree",
    )
    return dict(
        order=order["piid"],
        vehicle=vehicle["piid"],
        signed=vehicle["date_signed"],
        single=fields["multiple_or_single_award_description"] == "SINGLE AWARD",
        vehicle_offers=int(fields["number_of_offers_received"]),
        order_offers=int(offers) if offers is not None else None,
    )


def competition(files):
    rows = []
    for stem in ("SPE7L125F0506", "SPE7L325F0928", "SPE8EL26FW0G9"):
        order = decoded(files[stem + ".json"])
        vehicle = decoded(files[order["parent_award"]["piid"] + ".json"])
        rows.append(contract_pair(order, vehicle))
    return rows


def notices(db, files):
    for stem, award in (("dem", "dematic"), ("h30", "H9227725PT004")):
        doc = decoded(files[stem + "-main.json"])
        record = decoded(files[award + ".json"])
        info = record["latest_transaction_contract_data"]
        require(
            doc["data2"]["solicitationNumber"] == info["solicitation_identifier"]
            and doc["postedDate"][:10] < record["date_signed"],
            "Solicitation mismatch",
        )
        if stem == "dem":
            body = doc["description"][0]["body"]
            require(
                "Dematic" in body
                and "proprietary rights" in body
                and info["number_of_offers_received"] == "1"
                and info["extent_competed_description"] == "NOT COMPETED",
                "Recheck the sole-source evidence",
            )
            rows = db.execute(
                """SELECT action_id,day::VARCHAR,amount,cage FROM prime
                WHERE award=? AND seller=? ORDER BY day""",
                [record["generated_unique_award_id"], record["recipient"]["recipient_uei"]],
            )
            current = rows.fetchall()
            api = decoded(files["dem-trans.json"])["results"]
            require(
                len(api) == 5
                and len(current) == 4
                and sum(x["federal_action_obligation"] for x in api) == record["total_obligation"],
                "Base year or changes incomplete",
            )
            for (action, day, amount, cage), data in zip(current, api[1:], strict=True):
                require(
                    data["modification_number"] in action.split("_")
                    and cage in body
                    and data["action_date"] == day
                    and amount == data["federal_action_obligation"]
                    and (amount > 0) == (data["action_type_description"] == "EXERCISE AN OPTION"),
                    "Wrong Dematic modification",
                )


def reports(db, files):
    """Match the live subaward API by full prime key, never a standalone PIID."""
    public = Counter()
    docs = decoded(HERE / "mark_evidence.json")["documents"]
    for name, path in files.items():
        if name.startswith(("subs-", "ind-")):
            award = docs[name]["post"]["award_id"]
            for r in decoded(path)["results"]:
                public[
                    award,
                    r["subaward_number"],
                    r["action_date"],
                    r["amount"],
                    r["recipient_name"],
                    r["description"],
                ] += 1
    selected = db.execute("""
        SELECT award,subnumber,day::VARCHAR,amount,label,wording FROM sub
        WHERE firm(label) IN ('LINDEHYDRAULICSCORP','ZHONGDINGUSAINC') OR
         (firm(label)='ALIGNAEROSPACELLC' AND firm(parent)='AVICINTERNATIONALHOLDINGSLIMITED')
        UNION ALL
        SELECT award,subnumber,day::VARCHAR,amount,label,wording FROM industrial_reports
        WHERE series IN ('aircraft','aviation_services','displays','dual_band')
           OR (series='starters' AND piid IN
               ('SPRDL121F0040','SPRDL125F0079','W912CH24F0229','W912CH26F0147'))
        """).fetchall()
    require(
        len(selected) == len(set(selected)) == 39 and all(public[r] == 1 for r in selected),
        "Subaward report discrepancy",
    )
    return len(selected)


def devices(db, files):
    for number, example in [("K190502", "caina1"), ("K230635", "caina2")]:
        (clear,) = decoded(files[number.lower() + ".json"])["results"]
        d = decoded(files[example + ".json"])["gudid"]["device"]
        (di,) = [
            i["deviceId"] for i in d["identifiers"]["identifier"] if i["deviceIdType"] == "Primary"
        ]
        require(
            number
            in {s["submissionNumber"] for s in d["premarketSubmissions"]["premarketSubmission"]},
            "Wrong premarket record",
        )
        n = db.execute(
            """SELECT count(*) FROM factory
              WHERE di=? AND pre=? AND mk=firm(?) AND ik=firm(?) AND brand=? AND model=?""",
            [
                di,
                clear["k_number"],
                clear["applicant"],
                d["companyName"],
                d["brandName"],
                d["versionModelNumber"],
            ],
        ).fetchone()
        require(n == (1,) and clear["k_number"] == number, "Device identity changed")


def review_labels(db, records):
    expected = db.execute("""
        SELECT 'indirect',mark,award FROM shortlist UNION ALL
        SELECT DISTINCT 'direct',mark,award FROM distinctive
        QUALIFY count(DISTINCT award) OVER (PARTITION BY mark)=1""").fetchall()
    ids = Counter((r["screen"], r["mark"], r["award"]) for r in records)
    require(expected and Counter(expected) == ids and set(ids.values()) == {1}, "Review coverage")
    require(
        all(
            r["reason"].strip() and r["verdict"] in ("conflict", "unclear", "fit") for r in records
        ),
        "Missing or unknown judgment",
    )
    counts = Counter((r["screen"], r["verdict"]) for r in records)
    return [dict(screen=a, verdict=b, pairs=counts[a, b]) for a, b in sorted(counts)]


def assignments(db, files):
    """Check serial identity, coverage, and the conveyances that change interpretation."""
    rows = {}
    for name, path in files.items():
        if not name.startswith("transfer-"):
            continue
        serial = path.stem.removeprefix("transfer-")
        response = decoded(path)["successResponse"]
        data = response["data"]
        if not data:
            require(response["totalRows"] == 0, "Truncated response")
            rows[serial] = []
            continue
        props = data["properties"]
        require(str(props["serialNumber"]) == serial, "Wrong property")
        record = db.execute(
            "SELECT strftime(registered,'%m/%d/%Y') FROM cases WHERE sn=?", [serial]
        ).fetchone()
        require(record == (props["registrationDate"],), "Registration mismatch " + serial)
        title = data["assignment"]
        require(len(title) == data["noOfAssignments"] == response["totalRows"], "Missing page")
        rows[serial] = title
    for sn in ("75415464", "74509049"):
        correction = rows[sn][-1]
        require(
            correction["reelNumber"] == 3096
            and correction["assignees"][0]["citizenship"] == "HONG KONG"
            and "ONE-HALF" in correction["conveyance"],
            "Review corrected interest",
        )
    for sn in ("88636062", "88636073"):
        deed, later = rows[sn]
        require(
            (deed["reelNumber"], deed["frameNumber"], deed["recordationDate"])
            == (8064, "0788", "04/25/2023")
            and later["reelNumber"] == 9031
            and later["recordationDate"] == "10/10/2025",
            "Review the distributor chronology",
        )
    require(
        all(r["conveyance"].strip() == "SECURITY INTEREST" for r in rows["85414118"])
        and len(rows["85414118"]) == 2,
        "Do not treat collateral as an acquisition",
    )
    require(
        rows["79178854"][-1]["assignees"][0]["assigneeName"] == "SZ DJI OSMO TECHNOLOGY CO., LTD."
        and rows["79178854"][-1]["recordationDate"] == "03/30/2017",
        "Check later title on the camera mark",
    )
    wire = rows["73160681"][-1]
    require(
        wire["reelNumber"] == 7664
        and wire["assignees"][0]["assigneeName"] == "PRYSMIAN CABLES AND SYSTEMS USA, LLC",
        "Check title on the cable mark",
    )
    return [
        dict(
            serials=len(rows),
            empty=sum(not r for r in rows.values()),
            conveyance_rows=sum(map(len, rows.values())),
        )
    ]


def review(db, files):
    notices(db, files)
    devices(db, files)
    return {
        "document_checks": [
            dict(
                objects=len(files),
                single_actions=award_check(db, files),
                sub_reports=reports(db, files),
                options=2,
                device_examples=2,
            )
        ],
        "competition": competition(files),
        "assignments": assignments(db, files),
        "issuer": shareholder_check(db, files),
        "review": review_labels(db, decoded(files["review.json"])),
    }
