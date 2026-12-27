"""Rebuild a frozen forecast test, a transfer test and a denominator audit."""

import argparse
import json
import logging
from pathlib import Path

import firm_plan as plan
import firm_scores as scores
import firm_survey as survey
import pooled_firms as pool

from data.evidence import anchors, read

LEDGER = plan.HERE / "firm-evidence.json"
OUT = plan.HERE / "firm-outcomes.json"


def require(b, msg):
    if not b:
        raise ValueError(msg)


def sources(root, records):
    for name, doc in records.items():
        f = root / name
        require(plan.sha(f) == doc["sha256"], f"Review {name}")
        if name == "app.js":
            require(
                "Beginning with the October 19, 2026 collection" in f.read_text(),
                "Check wording date",
            )
        elif not name.endswith(".xlsx"):
            anchors(f, doc, compact=True)
    return sum(len(d.get("checks", [])) for d in records.values())


def locks(records):
    x, y = read(plan.LOCK), read(pool.LOCK)
    require(x["joint"] == y["source"] == records["joint.xlsx"]["sha256"], "Different vintages")
    for group, key, path in (
        (x, "plan", plan.DOC),
        (x, "program", plan.CODE),
        (y, "program", pool.CODE),
        (y, "protocol", pool.PLAN),
    ):
        require(group[key] == plan.sha(path), "Revisit protocol")
    return x, y


def build(root, records, loader=plan.catalog):
    t = loader(root / "joint.xlsx")
    e = loader(root / "joint.xlsx", 1)
    require(
        locks(records) == (plan.freeze(root, t), pool.freeze(root, t, e)),
        "Check forecasts before scoring",
    )
    return {
        "primary": {str(h): scores.primary(t, h) for h in plan.HORIZONS},
        "sizes": scores.gaps(t, e),
        "transfer": scores.sensitivity(t, e),
        "supplement": survey.supplement(root / "ai26.xlsx"),
        "response": survey.responses(root),
        "separate": survey.separate(root, loader),
    }


def review(data, records):
    """Fast public checks on aggregates. Individual errors require the private rebuild."""
    x, y = locks(records)
    cert = {}
    for horizon, issued in zip(plan.HORIZONS, x["cells"], strict=True):
        h = data["primary"][str(horizon)]
        n, m = h["n"], h["missing"]
        u, f, mid, later = h["sums"]
        a, b, c = h["absolute"]
        require(n + m == issued and n > 0 and u + f == 2 * mid, "Check forecast counts")
        require(
            2 * c <= a + b and min(a, b, c) >= 0 and abs(f - later) <= b, "Absolute errors disagree"
        )
        require(
            h["radius"] % 2 == 0 and 0 <= h["intention_missing"] <= 20000 * m, "Bad missing data"
        )
        cert["h" + str(horizon)] = [n, m, a, b, c, h["radius"], f, later, h["intention_missing"]]
    g = data["sizes"]
    u, v = g["manufacturing"]
    require(g["coverage"][0] == len(x["sectors"]) and min(u[0], v[0]) >= 4, "Check sizes")
    require(0 <= g["force_narrow"] <= g["allow_narrow"] <= g["coverage"][1], "Bad ranges")
    cert["industries"] = [*g["coverage"], g["narrow"], g["force_narrow"], g["allow_narrow"]]
    cert["blocks"] = [*u, *v]
    h = data["primary"]["13"]
    a, b, c = h["absolute"]
    calls = [
        a < b,
        c < min(a, b),
        h["sums"][1] > h["sums"][3],
        2 * g["narrow"] > g["coverage"][1],
        (u[2] - u[1]) * v[0] > (v[2] - v[1]) * u[0],
    ]
    transfer = data["transfer"]
    allrows, noisy = transfer["overall"], transfer["noisy"]
    require(
        allrows["n"] + allrows["missing"] == y["population"]
        and transfer["columns"] == y["methods"],
        "Check transfer sample",
    )
    require(transfer["mse_std"]["4"] == allrows["mse"][4:], "Check dispersion")
    z = allrows["mse"]
    later_calls = [z[4] < z[j] for j in (1, 3, 5)] + [noisy["mse"][4] < noisy["mse"][1]]
    for name, r in (("transfer", allrows), ("noisy", noisy)):
        n, m = r["n"], r["missing"]
        require(
            n > 0
            and len(r["mse"]) == len(r["mae"]) == 6
            and all(
                (a - 1) ** 2 <= (b + 1) * 10**6 for a, b in zip(r["mae"], r["mse"], strict=True)
            ),
            "Invalid mean losses",
        )
        cert[name] = [n, m, *r["mse"]]
        for j, (lo, hi) in zip((1, 3, 5), r["delta"], strict=True):
            require(
                (lo - 1) * (n + m) <= (r["mse"][4] - r["mse"][j]) * n <= (hi + 1) * (n + m),
                "Invalid bounds on total error differences",
            )
    lower = allrows["delta"]
    cert["distance"] = [-lower[0][1], lower[1][0], -lower[2][1], -noisy["delta"][0][1]]
    require(min(cert["distance"]) > 0, "Revisit robust order")
    cert.update(survey.shop(data["supplement"], survey.china(records)))
    return {"first_calls": calls, "later_calls": later_calls, "certificates": cert}


def finish(data, records):
    return {**data, **review(data, records)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--root", type=Path)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--build", type=Path, help="Private root to regenerate aggregate file")
    args = parser.parse_args()
    records = read(LEDGER)["documents"]
    require(len(records) == 21, "Check input count")
    root = args.root or args.build
    if root:
        folder = root / "scale-firms/work"
        logging.getLogger("pypdf").setLevel(logging.ERROR)
        n = sources(folder, records)
        print(f"Verified {len(records)} documents and {n} passages plus wording change", flush=True)
        result = finish(build(folder, records), records)
        if args.build:
            OUT.write_text(json.dumps(result, indent=2) + "\n")
        else:
            require(result == read(OUT), "Input replay mismatch")
    else:
        data = read(OUT)
        result = finish(data, records)
        require(result == data, "Aggregate check failed")
    print(
        "Pre-revision and transfer calls",
        sum(result["first_calls"]),
        "/5,",
        sum(result["later_calls"]),
        "/4,",
        len(result["certificates"]),
        "certificate rows",
    )


if __name__ == "__main__":
    main()
