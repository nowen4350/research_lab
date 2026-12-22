"""Compare two equal windows without publishing text, recipient IDs or award keys."""

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path

import duckdb
from brand_rules import CONTROLS, EXCLUDE, MAKERS, PLACEBOS, RULES, TARGETS, together, token
from treasury_inputs import HERE, file_digest, ingest, results, single
from vintages import AUGUST

FORECAST = "At least one and the same target yields additional awards in both periods."
FILES = (
    "brand-protocol.md",
    "brand_rules.py",
    "brand-fields.sql",
    "brand-scope.sql",
    "brand-mentions.sql",
    "brand_read.py",
    "treasury_inputs.py",
    "vintages.py",
)


def freeze():
    return {
        "archive_rows_and_sha256": {str(y): list(info) for y, info in AUGUST.items()},
        "files": {name: file_digest(HERE / name) for name in FILES},
        "prediction": FORECAST,
        "prediction_sha256": hashlib.sha256(FORECAST.encode()).hexdigest(),
    }


def scope(db, year):
    db.execute((HERE / "brand-scope.sql").read_text(), [date(year - 1, 10, 1), date(year, 4, 1)])
    db.execute("""
        CREATE TEMP TABLE eligible AS
        WITH stable AS (
            SELECT award FROM positive WHERE award IS NOT NULL
            GROUP BY award
            HAVING count(DISTINCT buyer) = 1
                AND bool_and(coalesce(regexp_full_match(buyer, '[A-Z0-9]{12}'),false))
        )
        SELECT p.* FROM positive p SEMI JOIN stable USING (award)
    """)
    population = single(
        db,
        """
        SELECT count(*) AS positive_actions, countif(award IS NULL) AS no_award_key,
            countif(action_id IS NULL) AS no_action_key,
            count(action_id)-count(DISTINCT action_id) AS repeated_keys_beyond_first,
            countif(description='') AS blank_descriptions, count(DISTINCT award) AS awards
        FROM positive
    """,
    )
    population.update(
        single(
            db,
            """
        SELECT count(*) AS eligible_actions, count(DISTINCT award) AS eligible_awards,
            count(DISTINCT buyer) AS recipients, countif(description='') AS eligible_blanks
        FROM eligible
    """,
        )
    )
    population["unresolved_awards"] = population["awards"] - population["eligible_awards"]
    if not population["eligible_awards"]:
        raise ValueError("No eligible awards")
    return population


def mentions(db, brand):
    rows = results(
        db,
        (HERE / "brand-mentions.sql").read_text(),
        {
            "mark": token(brand),
            "product": together(brand),
            "exclude": EXCLUDE,
        },
    )
    leads = {
        (r["award"], r["buyer"]) for r in rows if r["narrow"] and r["named"] and not r["in_labels"]
    }
    counts = {
        field: sum(r[field] for r in rows)
        for field in ("in_labels", "mentioned", "with_product", "narrow")
    }
    counts.update(
        both=sum(r["narrow"] and r["in_labels"] for r in rows),
        unnamed=sum(r["narrow"] and not r["in_labels"] and not r["named"] for r in rows),
        additional_awards=len(leads),
        additional_recipients=len({buyer for _, buyer in leads}),
    )
    return counts, leads


def chips(db):
    row = single(
        db,
        """
        WITH hits AS (
            SELECT award, bool_or(description<>'') AS has_text,
                bool_or(regexp_matches(description,?)) AS mentioned
            FROM eligible WHERE psc IN ('5961','5962','5998') GROUP BY award
        )
        SELECT count(*) AS awards, count(*) FILTER (WHERE NOT has_text) AS blank,
            count(*) FILTER (WHERE mentioned) AS mentioned,
            count(*) FILTER (WHERE NOT mentioned) AS without_mark FROM hits
    """,
        [token("|".join(MAKERS))],
    )
    row["share_without_mark"] = (
        round(row["without_mark"] / row["awards"], 6) if row["awards"] else None
    )
    return row


def period(root, year):
    n, digest = AUGUST[year]
    archive = root / "industry/august" / f"FY{year}_097_Contracts_Full_20260806.zip"
    if file_digest(archive) != digest:
        raise ValueError(f"Changed FY{year} archive")
    ram = Path("/dev/shm")
    with duckdb.connect(config={"threads": 3, "memory_limit": "8GiB", "temp_directory": ""}) as db:
        ingest(
            db,
            archive,
            "annual",
            (HERE / "brand-fields.sql").read_text(),
            n,
            f"awarding_agency_code='097' AND action_date_fiscal_year='{year}'",
            scratch=ram if ram.is_dir() else None,
        )
        population = scope(db, year)
        db.execute("DROP TABLE annual")
        counts, private = {}, {}
        for brand in RULES:
            counts[brand], private[brand] = mentions(db, brand)
        chip_counts = chips(db)
        if not chip_counts["awards"]:
            raise ValueError("Empty chip comparison")
        return {"population": population, "brands": counts, "components": chip_counts}, private


def compare(first, second):
    """Only export intersection sizes, including when an award's recipient changes."""

    def overlap(a, b, i):
        return len({x[i] for x in a} & {x[i] for x in b})

    controls = all(any(window[x] for x in CONTROLS) for window in (first, second))
    placebos = not any(window[x] for x in PLACEBOS for window in (first, second))
    matched = [brand for brand in TARGETS if first[brand] and second[brand]]
    return {
        "positive_controls_pass": controls,
        "placebos_pass": placebos,
        "prediction_met": bool(matched) if controls and placebos else None,
        "additional_overlap": {
            brand: {
                "award_keys": overlap(first[brand], second[brand], 0),
                "recipient_ids": overlap(first[brand], second[brand], 1),
            }
            for brand in RULES
        },
    }


def run(root):
    if freeze() != json.loads((HERE / "brand-lock.json").read_bytes()):
        raise ValueError("Brand protocol or search changed")
    old, first = period(root, 2025)
    new, second = period(root, 2026)
    return {"2025": old, "2026": new, "comparison": compare(first, second)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--show", action="store_true")
    args = parser.parse_args()
    output = freeze() if args.freeze else run(args.root)
    if args.freeze or args.show:
        print(json.dumps(output, sort_keys=True, indent=2))
    elif output != json.loads((HERE / "brand-results.json").read_bytes()):
        raise ValueError("Brand counts changed")
    else:
        print("Both windows and controls match brand-results.json")
