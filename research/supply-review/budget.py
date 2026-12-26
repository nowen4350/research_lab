"""An actual earlier-only review budget, with non-returners still charged to the list."""

from fractions import Fraction

from chain_views import file_for, links, procure, results
from ledger_inputs import HERE, file_digest, read
from offer_models import digest, index, pair

BUDGET = 100
LOCK = HERE / "budget-lock.json"


def choose(rows, budget=BUDGET):
    index(rows)

    def take(candidates, order):
        ranked = sorted(candidates, key=lambda r: (*order(r), *pair(r)))
        return [pair(r) for r in ranked[:budget]]

    return {
        "few": take(rows, lambda r: (r["recipients"], -r["awards"])),
        "volume": take(rows, lambda r: (-r["known"],)),
        "fraction": take(
            [r for r in rows if r["known"] >= 5],
            lambda r: (-Fraction(r["one_bid"], r["known"]), -r["known"]),
        ),
        "repeat": take(
            [r for r in rows if r["known"] >= 20],
            lambda r: (-Fraction(r["one_bid"] + 2, r["known"] + 4), -r["known"]),
        ),
    }


def selections(db, path):
    procure(db, path)
    rows = results(db, "SELECT * FROM history WHERE awards>=10 ORDER BY psc,industry")
    return choose(rows), rows


def freeze(db, root):
    path = file_for(db, root, 2022)
    targets, rows = selections(db, path)
    return {
        "year": 2022,
        "pairs": len(rows),
        "budget": BUDGET,
        "protocol": file_digest(HERE / "budget-protocol.md"),
        "inputs": file_digest(root / "raw" / "contracts22.zip"),
        "history_sha256": digest(rows),
        "queues_sha256": digest(targets),
        "counts": {k: len(v) for k, v in targets.items()},
    }, targets


def grade(keys, observations):
    present = [observations[k] for k in keys if k in observations]
    return {
        "budget": len(keys),
        "absent": len(keys) - len(present),
        "sparse": sum(r["n"] < 5 for r in present),
        "scorable": sum(r["n"] >= 5 for r in present),
        "any_one": sum(r["singles"] > 0 for r in present),
        "unknown_offers": sum(r["missing"] for r in present),
        "hits": sum(r["n"] >= 5 and 2 * r["singles"] > r["n"] for r in present),
        "all_multi": sum(
            r["n"] + r["missing"] >= 5 and 2 * r["singles"] > r["n"] + r["missing"] for r in present
        ),
        "all_one": sum(
            r["n"] + r["missing"] >= 5 and 2 * r["singles"] + r["missing"] > r["n"] for r in present
        ),
    }


def decisions(grades):
    hits = {m: g["hits"] for m, g in grades.items()}
    tests = {
        "vs_few_and_volume": hits["repeat"] >= 10 + max(hits["few"], hits["volume"]),
        "vs_fraction": hits["repeat"] >= 5 + hits["fraction"],
    }
    supported = all(g["budget"] == BUDGET for g in grades.values())
    return {k: ("pass" if ok else "fail") if supported else "open" for k, ok in tests.items()}


def measure(targets, observed):
    observations = index(observed)
    grades = {m: grade(keys, observations) for m, keys in targets.items()}
    return {
        "rules": grades,
        "overlap": {m: len(set(targets["repeat"]) & set(targets[m])) for m in targets},
        "decisions": decisions(grades),
    }


def check_year(db, root, year):
    previous = file_for(db, root, year - 1)
    if year == 2023:
        receipt, targets = freeze(db, root)
        if receipt != read(LOCK):
            raise ValueError("Review queue changed")
    else:
        targets, _ = selections(db, previous)
    funnel, observed = links(db, file_for(db, root, year), previous)
    shorter = results(
        db,
        """SELECT psc,industry,count(offers) AS n,countif(offers=1) AS singles,
      countif(offers IS NULL) AS missing FROM recent
      WHERE NOT seen_key AND NOT seen_request AND month(first_day)<>9 GROUP BY psc,industry""",
    )
    return {
        "solicitations": funnel,
        "full": measure(targets, observed),
        "without_september": measure(targets, shorter),
        "by_month": results(
            db,
            """SELECT month(first_day) AS month_no,count(*) AS selections
            FROM recent WHERE NOT seen_key AND NOT seen_request GROUP BY 1 ORDER BY 1""",
        ),
    }


def validate_budget(receipt, report):
    if (
        receipt["protocol"] != file_digest(HERE / "budget-protocol.md")
        or receipt["budget"] != BUDGET
        or receipt["pairs"] < BUDGET
        or receipt["year"] != 2022
        or set(report) != {"2023", "2024", "2025", "2026"}
    ):
        raise ValueError("Check the fixed queue experiment")
    for row in report.values():
        n = sum(m["selections"] for m in row["by_month"])
        funnel = row["solicitations"]
        if n != funnel["observed"] + funnel["missing"] or n <= 0:
            raise ValueError("Missing outcome records")
        for window in ("full", "without_september"):
            rules = row[window]["rules"]
            if set(rules) != {"repeat", "volume", "few", "fraction"}:
                raise ValueError("Missing comparison")
            for name, score in rules.items():
                if (
                    score["budget"] != receipt["counts"][name]
                    or score["budget"] != BUDGET
                    or score["absent"] + score["sparse"] + score["scorable"] != BUDGET
                    or not 0 <= score["hits"] <= score["scorable"] <= BUDGET
                    or not 0 <= score["all_multi"] <= score["all_one"] <= BUDGET
                ):
                    raise ValueError("Check review coverage")
            if decisions(rules) != row[window]["decisions"]:
                raise ValueError("Check the comparison decisions")
    return {k: v["hits"] for k, v in report["2023"]["full"]["rules"].items()}
