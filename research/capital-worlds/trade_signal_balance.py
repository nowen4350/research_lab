"""Raw archive audit and exploratory follow-up. Current-year global shifts are outcomes."""

import argparse
import json
import shutil
from collections import Counter
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple
from zipfile import ZipFile

import duckdb
from tariff_inputs import bridge, geography
from trade_signal import CHECKS, compare
from trade_signal_data import CN, HERE, PRIVATE, inputs

RESULTS = HERE / "trade_signal_balance_results.json"
SQL = HERE / "trade_signal_balance.sql"


class Totals(NamedTuple):
    routes: int
    value: int
    us: int | None
    outside: int | None
    us_away: int
    others_away: int
    us_total: int
    others_total: int
    us_missing: int
    others_missing: int

    def measured(self, percent):
        return (
            self.us_total > 0
            and self.others_total > 0
            and 100 * self.us_missing <= percent * self.us_total
            and 100 * self.others_missing <= percent * self.others_total
        )


def slices(root):
    """Independent aggregation with no projection cache, one temporary CSV at a time."""
    inputs(root)
    geo, _ = geography(root)
    codes = {k for k, n in bridge(root).items() if n in geo}
    PRIVATE.mkdir(parents=True, exist_ok=True)
    result = {}
    with TemporaryDirectory(dir=PRIVATE) as temp, ZipFile(root / "baci.zip") as z:
        path = Path(temp) / "flows.csv"
        with duckdb.connect(
            config={"threads": 1, "temp_directory": temp, "memory_limit": "1GB"}
        ) as conn:
            for y in range(2017, 2025):
                with z.open(f"BACI_HS17_Y{y}_V202601.csv") as f, path.open("wb") as out:
                    shutil.copyfileobj(f, out, 1024 * 1024)
                raw = conn.execute(SQL.read_text(), {"filename": str(path), "year": y}).fetchall()
                annual = {k: Totals(*fields) for k, *fields in raw if k in codes}
                if y == 2017:
                    codes = {k for k, m in annual.items() if m.value}
                if len(codes) != 3836:
                    raise ValueError("Menu drift")
                result[y] = {k: m for k, m in annual.items() if k in codes and m.routes}
                print("Archive audit", y, len(result[y]), flush=True)
    return result


def audit(base, end):
    counts = Counter(menu_present=len(base))
    losses = []
    for k, m in base.items():
        if m.value < 100_000 or not m.us or m.us < 10_000:
            continue
        counts["exposed"] += 1
        if m.outside is None:
            continue
        counts["eligible"] += 1
        z = end.get(k)
        if not z or z.us is None:
            continue
        counts["observed_us"] += 1
        if 10 * z.us > 7 * m.us:
            continue
        counts["losses"] += 1
        if z.outside is None:
            continue
        counts["weighed_losses"] += 1
        counts["outside_up"] += int(z.outside > m.outside)
        counts["half"] += int(2 * z.outside + z.us >= 2 * m.outside + m.us)
        counts["full"] += int(z.outside + z.us >= m.outside + m.us)
        losses.append((k, m, z))
    return dict(counts), losses


def follow(losses, after):
    """New outside growth from the loss year and cumulative coverage from before it."""
    result = {state: Counter() for state in ("short", "covered")}
    for k, b, z in losses:
        d, g = b.us - z.us, z.outside - b.outside
        if d <= 0:
            raise ValueError("No original loss")
        c = result["covered" if g >= d else "short"]
        c["eligible"] += 1
        n = after.get(k)
        if not n or n.outside is None:
            continue
        h = n.outside - z.outside
        c["observed"] += 1
        c["rise"] += int(h > 0)
        c["new_half"] += int(2 * h >= d)
        c["new_full"] += int(h >= d)
        c["fixed_full"] += int(g + h >= d)
        c["both"] += int(h >= d and g + h >= d)
        c["lost_kg"] += d
        for label, value in (("initial", g), ("new", h), ("fixed", g + h)):
            c[label + "_credit_kg"] += max(0, min(d, value))
    return result


def abroad(losses, percent):
    """Separate realized US export contraction from the change among other exporters."""
    result = {}
    for _, b, z in losses:
        if (
            not b.measured(percent)
            or not z.measured(percent)
            or b.us_away < 10_000
            or b.others_away < 10_000
            or not z.us_away
            or not z.others_away
        ):
            continue
        us = "us_down" if 10 * z.us_away <= 7 * b.us_away else "rest"
        third = "others_down" if z.others_away < b.others_away else "others_flat_or_up"
        c = result.setdefault(us + "_" + third, Counter())
        d, g = b.us - z.us, z.outside - b.outside
        c["losses"] += 1
        c["rise"] += int(g > 0)
        c["half"] += int(2 * g >= d)
        c["full"] += int(g >= d)
        c["us_exit"] += int(z.value == 0)
        c["us_abroad_up_by_loss"] += int(z.us_away - b.us_away >= d)
        c["full_and_us_abroad_up_by_loss"] += int(g >= d and z.us_away - b.us_away >= d)
    return result


def summarize(data):
    original = json.loads(CHECKS.read_text())[str(CN)]
    losses = {}
    for t in range(2018, 2025):
        totals, losses[t] = audit(data[t - 1], data[t])
        if totals != original["annual"][str(t)]:
            raise ValueError("Direct annual replication", t)
    output = {
        "market_years": sum(map(len, data.values())),
        "verified_transitions": len(losses),
        "value_comparison": {
            str(t): {
                "weighed_losses": len(sample),
                "also_30pct_value_loss": sum(10 * z.value <= 7 * b.value for _, b, z in sample),
                "us_value_flat_or_higher": sum(z.value >= b.value for _, b, z in sample),
                "full_with_30pct_value_loss": sum(
                    10 * z.value <= 7 * b.value and z.us + z.outside >= b.us + b.outside
                    for _, b, z in sample
                ),
            }
            for t, sample in losses.items()
        },
    }
    for name, years in (("training", range(2019, 2022)), ("test", range(2022, 2025))):
        sample = [r for t in years for r in losses[t]]
        output[name] = {p: abroad(sample, Fraction(p)) for p in ("0", "0.1", "1")}
    output["annual"] = {str(t): follow(losses[t], data[t + 1]) for t in range(2018, 2024)}
    for name, start in (("later", 2021), ("test_loss_cohorts", 2022)):
        result = {k: Counter() for k in ("short", "covered")}
        for t in range(start, 2024):
            for k, c in output["annual"][str(t)].items():
                result[k].update(c)
        output[name] = result
    return output


def check(obj):
    ref = json.loads(CHECKS.read_text())[str(CN)]
    if obj["verified_transitions"] != 7 or len(obj["annual"]) != 6 or obj["market_years"] != 30524:
        raise ValueError("Missing transition")
    for t in range(2018, 2025):
        if (
            obj["value_comparison"][str(t)]["weighed_losses"]
            != ref["annual"][str(t)]["weighed_losses"]
        ):
            raise ValueError("Loss comparison")
    for name in ("training", "test"):
        wide, strict, exact = obj[name]["1"], obj[name]["0.1"], obj[name]["0"]
        if len(wide) != 4 or sum(c["losses"] for c in wide.values()) <= 0:
            raise ValueError("Missing external sales comparison")
        if any(c["losses"] > wide[g]["losses"] for g, c in strict.items()):
            raise ValueError("Non-nested external sales")
        if any(c["losses"] > strict[g]["losses"] for g, c in exact.items()):
            raise ValueError("Non-nested complete external sales")
    for name in ("later", "test_loss_cohorts"):
        for k, field in (("short", "catch_up"), ("covered", "retain")):
            expected = ref[name][field]
            m = obj[name][k]
            if (
                [m["eligible"], m["observed"], m["fixed_full"], m["rise"]]
                != [
                    expected["eligible"],
                    expected["observed"],
                    expected["full"],
                    expected["new_growth"],
                ]
                or not 0
                <= m["both"]
                <= m["new_full"]
                <= m["new_half"]
                <= m["rise"]
                <= m["observed"]
                or m["both"] > m["fixed_full"]
            ):
                raise ValueError("Following-year discrepancy")
    print(
        "China 7 annual transitions. Prior losses and new outside coverage",
        [(k, c["new_full"], c["observed"]) for k, c in sorted(obj["later"].items())],
    )


def run(root=None, draft=False):
    if draft and not root:
        raise ValueError("No original archive")
    obj = summarize(slices(root)) if root else json.loads(RESULTS.read_text())
    check(obj)
    compare(RESULTS, obj, draft)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="Read-only tariff-test/v1 directory")
    parser.add_argument("--draft", action="store_true", help="Write aggregates privately")
    args = parser.parse_args()
    run(args.root, args.draft)
