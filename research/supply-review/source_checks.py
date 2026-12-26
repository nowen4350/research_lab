"""Independent evidence gates. Only a notice ID joins a solicitation to its description."""

from decimal import Decimal

from chain_views import HERE, read, single
from ledger_inputs import verify

from data.evidence import anchors

REUSED = ["mcs2026.pdf", "ac3.html", "usac-k.html", "acdeal.html", "ac3news.html"]


def exhibits():
    entries = read(HERE.parent / "continuity/files.json")["documents"]
    return {k: entries[k] for k in REUSED} | read(HERE / "exhibits.json")


def check_materials(db):
    mapping = read(HERE.parent / "continuity/series.json")
    values = read(HERE.parent / "continuity/materials.json")
    for k, (chapter, commodity, detail) in mapping["net"].items():
        matches = db.execute(
            """SELECT raw FROM minerals WHERE statistics='Net import reliance'
        AND period='2025' AND chapter=? AND commodity=? AND detail IS NOT DISTINCT FROM ?""",
            [chapter, commodity, detail],
        ).fetchall()
        if matches != [(values["net"][k],)]:
            raise ValueError(f"Check reliance series {k}")
    return len(mapping["net"])


def evidence(raw):
    extra = {
        "acdeal.html": [{"text": "SP8000-25-D-0007"}],
        "mcs2026.pdf": [
            {"text": "using imported feedstock", "page": 46},
            {"text": "8110.10.0000", "page": 46},
            {"text": "Flake containing at least 99.5% manganese", "page": 128},
            {"text": "8112.92.4000", "page": 138},
            {"text": "Sponge metal: Japan", "page": 200},
        ],
    }
    for name, metadata in exhibits().items():
        path = raw / name
        verify(path, metadata)
        if path.suffix in {".pdf", ".html"}:
            checks = metadata["checks"] + extra.get(name, [])
            anchors(path, dict(metadata, checks=checks))


def orders(db, raw):
    # Cross-check FY2025 changes against Treasury's own award summaries.
    observations = []
    notice = "SP8000-23-R-0007"
    listing = read(raw / "emm-list.json")
    (entry,) = listing["_embedded"]["opportunityAttachmentList"]
    public_files = {
        a["resourceId"]: a
        for a in entry["attachments"]
        if (a["accessLevel"], a["exportControlled"], a["deletedFlag"]) == ("public", "0", "0")
    }
    for suffix in ("sf1", "sf2", "sf3", "sow2"):
        file = exhibits()[f"emm-{suffix}.pdf"]
        resource = public_files[file["url"].split("/")[-2]]
        if resource["size"] != file["bytes"] or (
            suffix == "sow2" and resource["name"] != "Attachment A - SOW v2.pdf"
        ):
            raise ValueError("Check public statement of work")
    for name, meta in exhibits().items():
        if not name.startswith("SP8000") or not name.endswith(".json"):
            continue
        rec = read(raw / name)
        key = rec["generated_unique_award_id"]
        tx = rec["latest_transaction_contract_data"]
        label = rec["recipient"]["recipient_uei"]
        matches = db.execute(
            """SELECT DISTINCT uei,modification,origin, solicitation,
            signed_day,offers FROM current_actions WHERE award=? AND obligation>0""",
            [key],
        ).fetchall()
        if (
            len(matches) != 1
            or rec["date_signed"] != meta["signed"]
            or meta["solicitation"] != tx["solicitation_identifier"]
            or key not in meta["url"]
        ):
            raise ValueError("Check manganese award evidence")
        winner, change, origin, solicitation, day, count = matches[0]
        if (
            winner != label
            or change == "0"
            or day.isoformat() <= meta["signed"]
            or count != str(tx["number_of_offers_received"])
            or solicitation != meta["solicitation"]
        ):
            raise ValueError("Check current transaction against summary")
        base = db.execute(
            """SELECT uei,solicitation,signed_day::VARCHAR,offers,origin
            FROM vehicle_history WHERE modification='0' AND award=? AND obligation>0""",
            [key],
        ).fetchall()
        if base != [(winner, solicitation, meta["signed"], count, origin)]:
            raise ValueError("Check the original manganese selection")
        observations.append(
            {
                "signed": rec["date_signed"],
                "action": day.isoformat(),
                "origin": origin,
                "offers": int(count),
                "amended_specification": solicitation == notice.replace("-", ""),
            }
        )
    checks = db.execute("""SELECT count(DISTINCT uei),count(DISTINCT award)
           FROM current_actions WHERE vehicle='SP800025D0007'
           AND obligation>0 AND upper(detail) LIKE '%ANTIMONY METAL INGOTS%'""").fetchall()
    if checks != [(1, 1)]:
        raise ValueError("Check the filed antimony agreement")
    if sum(t["amended_specification"] for t in observations) != 1:
        raise ValueError("Recheck amended solicitation")
    return observations


def ferroniobium(db, raw):
    """Reconcile the original solicitation, agreement and orders without assuming delivery."""
    source = read(raw / "nb-idv.json")
    record = exhibits()["nb-idv.json"]
    tx = source["latest_transaction_contract_data"]
    instrument = source["generated_unique_award_id"]
    observed = single(
        db,
        """SELECT a.solicitation,a.signed_day::VARCHAR AS day,a.bids,
          count(DISTINCT t.award) AS linked_orders,count(DISTINCT w.waiver) AS filings,
          count(DISTINCT o.origin) AS origins,min(o.origin) AS origin,
          countif(o.origin IS NULL) AS unknown_origin
        FROM agreements a JOIN traced t USING(arrangement)
        JOIN awards o ON o.award=t.award AND o.arrangement=t.arrangement
           AND o.psc=t.psc AND o.industry=t.industry
        JOIN waiver_links w ON w.award=a.instrument AND w.uei=a.recipient
        WHERE a.instrument=? AND a.recipient=? AND a.office='SP8000'
          AND t.result='multiple' AND w.via='instrument' AND w.same_day AND w.same_pair
        GROUP BY a.solicitation,a.signed_day,a.bids""",
        [instrument, source["recipient"]["recipient_uei"]],
    )
    if (
        instrument not in record["url"]
        or observed["filings"] != 1
        or observed["linked_orders"] != 2
        or observed["day"] != source["date_signed"]
        or observed["day"] != record["signed"]
        or str(observed["bids"]) != tx["number_of_offers_received"]
        or observed["solicitation"] != tx["solicitation_identifier"]
        or observed["solicitation"] != record["solicitation"]
        or observed["solicitation"] != "SP8000-26-R-0001".replace("-", "")
    ):
        raise ValueError("Recheck the agreement, solicitation and orders")
    # The solicitation estimates pounds of product across five years, not contained niobium.
    mass = Decimal("1288081.96") * Decimal("0.45359237")
    return {
        **observed,
        "five_year_estimate_lb": "1288081.96",
        "five_year_estimate_kg": str(mass),
        "three_maxima_ppm": {"phosphorus": 200, "sulfur": 200, "silicon": 4000},
    }


def manganese(db):
    # Percent by mass converted to ppm. These ceilings and the calculated
    # requirement are checked in the versioned solicitation exhibits.
    label = single(
        db,
        """SELECT DISTINCT description FROM by_form
        WHERE code='8111004700' AND period='202610' AND unit='KG'""",
    )
    if "FLAKE AT LEAST 99.5%" not in label["description"]:
        raise ValueError("Recheck the statistical line for manganese flake")
    percentages = {
        "C": "0.040",
        "S": "0.050",
        "P": "0.005",
        "Fe_Si_Se": "0.205",
        "oxygen_no_discount": "0.400",
        "calculated": "99.7",
        "minimum_mass": "99.00",
        "flake_line": "99.5",
    }
    return {k: int(Decimal(v) * 10000) for k, v in percentages.items()}
