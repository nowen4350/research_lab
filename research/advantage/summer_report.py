"""Rebuild aggregate checks for the May 2022 interruption. No network access."""

import argparse
import hashlib
import json
import subprocess
from datetime import date, timedelta
from pathlib import Path

import daily_cover as inventory
import gas_series as gas
import summer
import summer_audit
from gas_series import JULY, check

from data.evidence import anchors

ROOT = Path(__file__).parent
SUMMER = summer.days(2022)
START = date(2022, 5, 21)


def read(name):
    return json.loads((ROOT / (name + ".json")).read_bytes())


def sources(root):
    lock = summer.lock()
    check(lock == read("summer-lock"), "different predictions")
    files = read("summer-files")["documents"]
    check(len(files) == 21 and files["plan.html"]["sha256"] == lock["plan"], "source inventory")
    checks = 0
    for name, doc in files.items():
        checks += len(doc.get("checks", []))
        if root is not None:
            path = root / name
            with path.open("rb") as f:
                check(
                    path.stat().st_size == doc["bytes"]
                    and hashlib.file_digest(f, "sha256").hexdigest() == doc["sha256"],
                    "changed input " + name,
                )
            if doc.get("checks"):
                anchors(path, doc, compact=True)
    check(checks == 37, "text checks")
    if root is not None:
        print(len(files), "source digests,", checks, "passages")
        gas.calendars(root / "plan.html")


def summarize(days, pairs):
    out = inventory.cover(pairs)
    first = next((d.isoformat() for d, (x, y) in zip(days, pairs, strict=True) if x < y), None)
    return dict(out, first=first)


def case(store, key, days, pairs):
    """Keep the daily arguments in memory for the optional Lean check."""
    check(key not in store and len(pairs) == len(days), "shape")
    result = summarize(days, pairs)
    store[key] = {"days": pairs, "result": result}
    return result


def season(store, y, load, rates):
    days = summer.days(y)

    def take(name, rule):
        return case(store, f"{y}/{name}", days, [(rule(d), load[d]) for d in days])

    result = {
        "peak": max(load.values()),
        "july": sum(load[d] for d in days if d.month == 7),
        "july_low": min(load[d] for d in days if d.month == 7),
        "P": take("P", summer.published),
        "S": take("S", lambda _: summer.S),
    }
    if y in (2021, 2022):
        result["without_july"] = take(
            "without_july", lambda d: 0 if d.month == 7 else summer.published(d)
        )
        result["later_rates"] = take("later_rates", lambda d: rates[d.replace(year=2022)])
    return result


def description(x, window):
    v = [x[d] for d in window]
    return {
        "total": sum(v),
        "days": len(v),
        "positive": sum(a > 0 for a in v),
        "min": min(v),
        "max": max(v),
    }


def operations(rows):
    v = {key: gas.as_kwh(rows[key]) for key in ["imatra", "baltic", "firm", "july"]}
    before = gas.span(date(2022, 5, 1), START)
    after = gas.span(START, date(2022, 9, 1))
    return {
        "imatra_before": description(v["imatra"], before),
        "imatra_after": description(v["imatra"], after),
        "imatra_last": v["imatra"][START - timedelta(days=1)],
        "baltic": description(v["baltic"], SUMMER),
        "july": description(v["july"], JULY),
        "over": sum(v["july"][d] > summer.JULY for d in JULY),
        "firm": description(v["firm"], SUMMER),
        "firm_july": description(v["firm"], JULY),
        "above_firm": sum(v["baltic"][d] > v["firm"][d] for d in SUMMER),
    }


def upstream(store, rows):
    """Extreme allocation scenario. No identity between border flow and ultimate use."""
    src = rows["conexus-entry"]
    entry, exit_ = rows["baltic"], rows["exit"]
    out = {
        "luhamaa_missing": sum(rows["luhamaa"][d] is None for d in JULY),
        "luhamaa_entry": description(src, JULY),
        "luhamaa_exit": description(rows["conexus-exit"], JULY),
        "varska": description(rows["varska"], JULY),
        "estonian_exit": description(exit_, JULY),
        "exit_over": sum(exit_[d] > summer.JULY * 1000 for d in JULY),
        "abs_difference": sum(abs(entry[d] - exit_[d]) for d in JULY),
        "max_difference": max(abs(entry[d] - exit_[d]) for d in JULY),
    }
    for key, target in (("entry", entry), ("exit", exit_)):
        for lag in [-1, 0, 1]:
            label = f"{key}_{lag}"
            out[label] = case(
                store,
                "border/" + label,
                JULY,
                [(src[d - timedelta(days=lag)], target[d]) for d in JULY],
            )
    return out


def build(root):
    rows = gas.ent_records(root)
    annual = gas.demands(root / "load.xlsx")
    loads = {y: {d: records[d] for d in summer.days(y)} for y, records in annual.items()}
    prior = {}
    for y in (2021, 2022):
        a = annual[y]
        prior[str(y)] = {
            "first_quarter": sum(a[d] for d in gas.span(date(y, 1, 1), date(y, 4, 1))),
            "april_to_cut": sum(a[d] for d in gas.span(date(y, 4, 1), date(y, 5, 21))),
            "end_may": sum(a[d] for d in gas.span(date(y, 5, 21), date(y, 6, 1))),
            "full_year": sum(a.values()),
        }
    entry = {d: v for d, v in gas.as_kwh(rows["july"]).items() if d in JULY}
    decisions = summer.score(loads[2021], loads[2022], entry)
    rates = gas.as_kwh(rows["firm"])
    store = {}
    years = {str(y): season(store, y, x, rates) for y, x in loads.items()}
    result = {
        "unit": "kWh except upstream in Wh",
        "decisions": decisions,
        "loads": years,
        "comparison": prior,
        "entry": operations(rows),
        "upstream": upstream(store, rows),
        "enumeration": inventory.enumerate_short(),
    }
    return result, store


def verify_public(r):
    check(r["enumeration"] == inventory.enumerate_short(), "short schedules")
    check(set(r["loads"]) == set(map(str, range(2020, 2027))), "load years")
    for year, season in r["loads"].items():
        for profile in season.values():
            if isinstance(profile, dict):
                check(
                    0
                    <= profile["opening"]
                    <= profile["capacity"]
                    <= profile["miss"]
                    <= profile["order"],
                    "storage bounds",
                )
                check(
                    (profile["miss"] == 0)
                    == (profile["failures"] == 0)
                    == (profile["first"] is None),
                    "coverage",
                )
                check(profile["order"] == season["S"]["order"], "different demand")
                check(profile["order"] <= profile["available"] + profile["opening"], "total supply")
        check(season["S"]["available"] == summer.S * 92, "contingency total")
        check((season["peak"] <= summer.S) == (season["S"]["failures"] == 0), "peak test")
        check(
            season["P"]["available"] == sum(map(summer.published, summer.days(int(year)))),
            "scheduled total",
        )
    a, b = r["loads"]["2021"], r["loads"]["2022"]
    p, s = b["P"], b["S"]
    check(
        b["july_low"] > summer.JULY and b["peak"] <= 45_600_000,
        "check arithmetic hypotheses",
    )
    check(p["miss"] == b["july"] - 31 * summer.JULY and p["failures"] == 31, "July arithmetic")
    actual = r["entry"]
    check(
        actual["july"]["days"] == 31
        and actual["over"] == 31
        and actual["july"]["min"] > summer.JULY,
        "entry scope",
    )
    check(
        r["decisions"]
        == {
            "cover": b["peak"] <= summer.S < a["peak"],
            "reversal": p["available"] > p["order"] and p["miss"] > s["miss"],
            "use": actual["over"] > 0,
        },
        "reported decisions",
    )
    for y, tenths in [("2021", 251), ("2022", 119)]:
        check(
            (r["comparison"][y]["full_year"] + 50_000_000) // 100_000_000 == tenths,
            "annual load rounding",
        )
    upstream_ = r["upstream"]
    e = upstream_["entry_0"]
    check(
        e["order"] == actual["july"]["total"] * 1000
        and e["available"] == upstream_["luhamaa_entry"]["total"],
        "Wh conversion",
    )
    check(upstream_["exit_0"]["order"] == upstream_["estonian_exit"]["total"], "operator check")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path)
    p.add_argument(
        "--lean",
        action="store_true",
        help="also pipe the daily calendars into the compiled proof definitions",
    )
    a = p.parse_args()
    if a.lean and a.data is None:
        p.error("--lean needs --data")
    sources(a.data)
    public = read("summer-result")
    verify_public(public)
    if a.data:
        result, store = build(a.data)
        check(result == public, "summer rebuild changed")
        summer_audit.audit_load(a.data / "load.xlsx", public["loads"])
        summer_audit.audit_border(a.data, public["upstream"])
        print("Second read matched 644 calendar dates and two border series")
        print(
            "Rebuilt 7 summers, 184 locked loads, 31 July flows and",
            len(store),
            "inventory calculations",
        )
        if a.lean:
            subprocess.run(
                ["lake", "env", "lean", "--run", "CheckSummer.lean"],
                cwd=ROOT.parents[1] / "proofs",
                check=True,
                input=json.dumps(store),
                text=True,
            )
    print("Three decisions", public["decisions"], "and", public["enumeration"])


if __name__ == "__main__":
    main()
