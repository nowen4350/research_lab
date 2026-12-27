"""US desk work in 2023. Public calculations, optional offline reconstruction."""

import argparse
import json
from pathlib import Path

from desk_sources import ACTIVITY, BEA, CORE, DETAIL, HERE, SECTORS, WIDE, extract

INPUTS = HERE / "desk.json"
SCOPES = ("developers", "core", "wide")
PROJECT = (*SCOPES, "strict", "loose")
PRICE = 0.001


def extreme(cells, fraction, expensive):
    """Pay of the cheapest or dearest fraction of a basket's hours, splitting ties."""
    if not cells or not 0 <= fraction <= 1 or any(h <= 0 or p < 0 for h, p in cells):
        raise ValueError("Need positive hours, nonnegative pay and a valid fraction")
    left = fraction * sum(h for h, _ in cells)
    cost = 0.0
    for hours, pay in sorted(cells, key=lambda row: row[1] / row[0], reverse=expensive):
        used = min(hours, left)
        cost += used * pay / hours
        left -= used
    return cost


def substitute(pay, hours, review, sigma):
    """Cost-minimizing input demands inside the labor bundle at fixed workload."""
    if not (0 <= pay <= 1 and 0 <= hours <= 1 and review >= 0 and sigma >= 0):
        raise ValueError("Invalid labor shares or technology")
    price = PRICE + review
    if sigma == 1:
        cost = price**pay
    else:
        cost = (1 - pay + pay * price ** (1 - sigma)) ** (1 / (1 - sigma))
    other = cost**sigma
    replaced = (cost / price) ** sigma
    human = (1 - hours) * other + hours * review * replaced
    return {
        "cost": cost,
        "human": human,
        "service": replaced,
        "other": other,
        "volume_for_old_hours": 1 / human if human else None,
    }


def exposure(row):
    total, developer, *pairs, residual = row
    by_soc = dict(zip(WIDE, pairs, strict=True))
    jobs, rate = total
    pay = jobs * rate
    output = {"jobs": jobs, "wage_bill": pay, "residual": residual[1] / pay}
    for scope, selected in (
        ("developers", [developer]),
        ("core", [by_soc[k] for k in CORE]),
        ("wide", pairs),
    ):
        present = [p for p in selected if p]
        output[scope] = {
            "jobs": sum(n for n, w in present),
            "pay": sum(n * w for n, w in present) / pay,
            "missing": len(selected) - len(present),
        }
    return output


def production(data):
    industries = {k: exposure(row) for k, row in data["oews"].items()}
    if set(industries) != {"US", *SECTORS, *BEA, *DETAIL} or set(data["activity"]) != set(
        industries
    ):
        raise ValueError("Unexpected OEWS coverage")
    if set(data["bea"]) != {"US", *BEA, *DETAIL}:
        raise ValueError("Unexpected BEA coverage")
    if abs(sum(industries[k]["jobs"] for k in SECTORS) - industries["US"]["jobs"]) > 100:
        raise ValueError("Overlapping or incomplete sector totals")
    for k, industry in industries.items():
        for name in ACTIVITY:
            count, jobs, wages = data["activity"][k][name]
            industry[name] = {"codes": count, "jobs": jobs, "pay": wages / industry["wage_bill"]}
        if not 0 < industry["strict"]["pay"] <= industry["rated"]["pay"] <= 1:
            raise ValueError("Activity coverage invalid")
        industry["strict"]["all_unmatched_pay"] = (
            industry["strict"]["pay"] + 1 - industry["rated"]["pay"]
        )
    for k in (*BEA, *DETAIL):
        labor, inputs, gross = data["bea"][k]
        industries[k]["comp_share"] = labor / gross
        strict = industries[k]["strict"]
        strict["all_unmatched_gross"] = strict["all_unmatched_pay"] * (1 - PRICE) * labor / gross
        for scope in PROJECT:
            item = industries[k][scope]
            saving = (1 - PRICE) * item["pay"] * labor
            item.update(million=saving, gross=saving / gross, purchased=saving / (labor + inputs))
    total_labor, _, total_gross = data["bea"]["US"]
    covered_labor, _, covered_gross = (sum(data["bea"][k][i] for k in BEA) for i in range(3))
    mapped = {
        "compensation": covered_labor,
        "gross": covered_gross,
        "coverage": covered_labor / total_labor,
        "all_employee_ceiling": (1 - PRICE) * total_labor / total_gross,
    }
    for scope in PROJECT:
        saving = sum(industries[k][scope]["million"] for k in BEA)
        # Leave the remaining industries completely free, conditional on the matched inputs.
        upper = saving + (1 - PRICE) * (total_labor - covered_labor)
        mapped[scope] = {
            "million": saving,
            "share": saving / covered_gross,
            "national_range": [saving / total_gross, upper / total_gross],
        }
    return industries, mapped


def manufacturing(accounts, industries):
    """Re-estimate after separating computer and electronic products from other factories."""
    whole, part = industries["31-33"], industries["334"]
    labor, _, gross = [a - b for a, b in zip(accounts["31-33"], accounts["334"], strict=True)]
    base = whole["wage_bill"] - part["wage_bill"]
    result = {"electronics_output_share": accounts["334"][2] / accounts["31-33"][2]}
    for key in PROJECT:
        wages = whole["wage_bill"] * whole[key]["pay"] - part["wage_bill"] * part[key]["pay"]
        if not (0 < wages <= base and 0 < labor < gross):
            raise ValueError("Invalid manufacturing remainder")
        other = (1 - PRICE) * labor * wages / base
        combined = other + part[key]["million"]
        result[key] = {
            "other_gross": other / gross,
            "combined_gross": combined / accounts["31-33"][2],
            "electronics_saving_share": part[key]["million"] / combined,
        }
    return result


def household(cps):
    rows = {int(k): r for k, r in cps["occupation"].items()}
    if set(rows) != set(range(11, 54, 2)) or len(cps["months"]) != 12 or min(cps["months"]) <= 0:
        raise ValueError("Incomplete CPS coverage")
    n, workers, pay, known, hours, same_pay, allocated, top = map(
        sum, zip(*rows.values(), strict=True)
    )
    if n != sum(cps["months"]) or n != cps["split"]["US.all"][0]:
        raise ValueError("CPS denominators disagree")
    totals = {
        "n": n,
        "workers": workers,
        "weekly_pay": pay,
        "known": known,
        "hours": hours,
        "same_pay": same_pay,
        "allocated": allocated,
        "top": top,
    }
    for key, group in (("core", CORE), ("wide", WIDE), ("trimmed", set(WIDE) - {11, 25, 41})):
        cells = [(rows[k][4], rows[k][5]) for k in group]
        covered = sum(p for _, p in cells) / same_pay
        totals[key] = {
            "workers": sum(rows[k][1] for k in group),
            "pay": sum(rows[k][2] for k in group) / pay,
            "hours": sum(h for h, _ in cells) / hours,
            "same_pay": covered,
            "half": [
                extreme(cells, 0.5, False) / same_pay,
                covered / 2,
                extreme(cells, 0.5, True) / same_pay,
            ],
        }
    totals["bands"] = {
        k: {
            "worker_share": count / workers,
            "core_workers": narrow / count,
            "wide_workers": wide / count,
            "core_pay": low_pay / bill,
            "wide_pay": high_pay / bill,
            "share_of_wide_pay": high_pay / (totals["wide"]["pay"] * pay),
        }
        for k, (_, count, narrow, wide, bill, low_pay, high_pay) in cps["bands"].items()
    }
    return totals


def comparison(cps, industries):
    result = {}
    for sample in ("all", "reported", "private", "cap", "uncensored", "Q1", "Q2", "Q3", "Q4"):
        rows = {}
        for k in ("US", "5411", "5415"):
            n, workers, pay, core, wide = cps["split"][f"{k}.{sample}"]
            row = {"n": n, "worker_months": workers, "core": core / pay, "wide": wide / pay}
            if k != "US":
                row["gross"] = (1 - PRICE) * row["core"] * industries[k]["comp_share"]
            rows[k] = row
        result[sample] = rows
    return result


def quotes(electronics):
    """Illustrative equal-quality quotes. The rival's saving is deliberately unknown."""
    pay = electronics["strict"]["pay"] * electronics["comp_share"]
    original_us, original_china = 120, 100
    full = original_us * (1 - pay * (1 - PRICE))
    partial = original_us * (1 - pay * 0.5 * (1 - PRICE - 0.10))
    return {
        "us_full": full,
        "us_half_with_review": partial,
        "china_cut_for_tie": 1 - full / original_china,
    }


def results(data):
    industries, mapped = production(data)
    cps = household(data["cps"])
    compare = comparison(data["cps"], industries)
    tech = {}
    for key in ("core", "wide"):
        pay, hours = cps[key]["same_pay"] / 2, cps[key]["hours"] / 2
        tech[key] = {
            f"{review}/{sigma}": substitute(pay, hours, review, sigma)
            for review in (0, 0.1, 0.5)
            for sigma in (0, 0.5, 1)
        }
    return {
        "industries": industries,
        "mapped": mapped,
        "cps": cps,
        "compare": compare,
        "ces": tech,
        "manufacturing": manufacturing(data["bea"], industries),
        "quotes": quotes(industries["334"]),
    }


def report(result):
    firms = result["industries"]
    usa, cps = firms["US"], result["cps"]
    print(f"2023 US | {usa['jobs']:,} OEWS jobs | {cps['n']:,} CPS reports")
    print("Shares of annualized OEWS pay and matched gross output at the 99.9% cut")
    for scope in PROJECT:
        item = result["mapped"][scope]
        print(f"{scope:<11} {usa[scope]['pay']:7.2%} pay  {item['share']:7.2%} gross")
    print("Direct dollars per $100 of gross output, including four nested comparisons")
    print("NAICS       developers     core    wide   strict    loose")
    for k in (*BEA, *DETAIL):
        values = "".join(f"{firms[k][s]['gross'] * 100:9.2f}" for s in PROJECT)
        print(f"{k:<12}{values}")
    for key in ("core", "wide"):
        low, flat, high = cps[key]["half"]
        scenario = result["ces"][key]["0.1/0"]
        print(
            f"Half of {key} hours covers {low:.2%} to {high:.2%} of usual pay, "
            f"{flat:.2%} uniformly. With 10% review, {scenario['human']:.2%} of hours remain."
        )


def compact(value, depth=0):
    """Keep each row of the input tables on its own line."""
    if not isinstance(value, dict):
        return json.dumps(value)
    pad = "  " * depth
    lines = [f"{pad}  {json.dumps(k)}: {compact(v, depth + 1)}" for k, v in value.items()]
    return "{\n" + ",\n".join(lines) + "\n" + pad + "}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, help="check 19 local inputs and reconstruct aggregates"
    )
    parser.add_argument("--emit-inputs", action="store_true", help="print rebuilt sums for review")
    parser.add_argument("--json", action="store_true", help="full results and sensitivity checks")
    args = parser.parse_args()
    if args.emit_inputs and not args.root:
        parser.error("--emit-inputs needs --root")
    if args.root:
        rebuilt = extract(args.root)
        if args.emit_inputs:
            print(compact(rebuilt))
            return
        if rebuilt != json.loads(INPUTS.read_bytes()):
            raise ValueError("Private reconstruction differs from the approved sums")
    result = results(json.loads(INPUTS.read_bytes()))
    if args.json:
        print(json.dumps(result, indent=2, allow_nan=False))
    else:
        report(result)


if __name__ == "__main__":
    main()
