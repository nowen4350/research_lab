"""Deadline feasibility for two buyers with expiring annual installation slots."""

import argparse
import hashlib
import json
import re
from fractions import Fraction
from math import ceil
from pathlib import Path

from fleet import HERE, LEDGER, check_evidence, observed
from pypdf import PdfReader
from vintage import RESULT as VINTAGE
from vintage import age_counts, bounds

from data.evidence import anchors, read

RESULT = HERE / "robot-fleet.json"
LEAN = HERE.parents[1] / "proofs/Studies/RobotFleet.lean"
# IFR World Robotics 2026 press presentation. Reviewed thousands on slides 22 and 23.
IMAGES = {
    22: "cbec22e4a08f33369ad61ffac6918dfa8587ac2118c82cc9be79f35954e07eb1",
    23: "3ec7d5f4345811b227e85847b7c834fae2e5d1b19f156d20c258799eba5c74d6",
}
WORLD = (655000, 711000, 744000, 806000)
ASIA = (508000, 551000, 585000, 640000)
AMERICAS = (58000, 64000, 59000, 62000)
TARGET = (5000000, 1000000)
REGIONS_2025 = (457315, 57044)  # IFR executive summary, pp. 4 and 5.


def ceilings(periods):
    """Normalize each triple before pooling. Excess local capacity cannot move in time."""
    left = right = joint = 0
    for a, b, w in periods:
        if any(type(k) is not int or k < 0 for k in (a, b, w)):
            raise ValueError("Need whole nonnegative slots")
        left += min(a, w)
        right += min(b, w)
        joint += min(a + b, w)
    return left, right, joint


def extra(periods, x, y):
    """Smallest unrestricted final pool that makes the two whole orders attainable."""
    a, b, w = ceilings(periods)
    return max(0, x - a, y - b, x + y - w)


def years(regional, shift=0):
    for a, b, w in zip(ASIA, AMERICAS, WORLD, strict=True):
        if regional:
            yield a + shift, b + shift, w + shift
        else:
            yield (w + shift,) * 3


def historical(ages, need, low_need, high_need):
    """Overlapping historical windows, including a worst case for independent rounding."""
    flows = ages[::-1]
    rows = []
    for i in range(7):
        base = flows[i]
        count = sum(flows[i + 1 : i + 6])
        noise = 500 * min(5, 8 - i)
        rows.append(
            dict(
                base=2014 + i,
                multiple=round(count / (5 * base), 5),
                mean_increase=(count - 5 * base) / 5,
                clears=count * ages[0] >= need * base,
                robust=(count - noise) * ages[0] >= high_need * (base + 500),
                possible=(count + noise) * ages[0] >= low_need * (base - 500),
            )
        )
    return rows


def market(ages, target):
    k = 12 - 5
    retained = sum(ages[:k])
    lo, hi = bounds(ages, k)
    need = target - retained
    return dict(
        target=target,
        survived=retained,
        retained_interval=[lo, hi],
        total=need,
        annual=ceil(Fraction(need, 5)),
        multiple=round(need / (5 * ages[0]), 5),
        pace_unchanged=retained + 5 * ages[0],
        annual_2035=ceil(Fraction(target - sum(ages[:2]), 10)),
        replacement_annual=ceil(Fraction(target, 12)),
        history=historical(ages, need, target - hi, target - lo),
    )


def pool(retained, shift=0):
    c, u = (max(0, t - s) for t, s in zip(TARGET, retained, strict=True))
    p = list(years(True, shift))
    a = extra(p, c, 0)
    b = extra(p, 0, u)
    return dict(
        china=a,
        us=b,
        together=extra(p, c, u),
        global_only=extra(years(False, shift), c, u),
        us_five=extra(years(False, shift), 0, 5000000 - retained[1]),
    )


def constant_share(ages, path, region):
    """Hold the 2025 share each year. Carry the 2029 regional volume into 2030."""
    slots = [*path, path[-1]]
    buys = [w * ages[0] // region for w in slots]
    lo, hi = bounds(ages, 7)
    return dict(
        regional_2025=region,
        purchases=buys,
        final=sum(ages[:7]) + sum(buys),
        low=lo + sum((w - 500) * ages[0] // region for w in slots),
        high=hi + sum((w + 500) * ages[0] // region for w in slots),
    )


def build(data):
    ages = age_counts(data)
    stocks = [data["stock_2022_25"][c][-1] for c in ("CN", "US")]
    cases = {}
    for life in (12, 15, 16):
        k = life - 5
        pair = [ages[c] for c in ("CN", "US")]
        point = pool([sum(v[:k]) for v in pair])
        low = pool([bounds(v, k)[1] for v in pair], 500)
        high = pool([bounds(v, k)[0] for v in pair], -500)
        cases[str(life)] = point | {"joint_interval": [low["together"], high["together"]]}
    cases["retain_reported_stock"] = pool(stocks)
    return dict(
        targets={c: market(ages[c], t) for c, t in zip(("CN", "US"), TARGET, strict=True)},
        share_held={
            c: constant_share(ages[c], p, r)
            for c, p, r in zip(("CN", "US"), (ASIA, AMERICAS), REGIONS_2025, strict=True)
        },
        final_year=cases,
        through_2029=list(ceilings(years(True))),
        world_2026_29=sum(WORLD),
        last_world_benchmark=WORLD[-1],
    )


def verify_inputs(root, docs):
    check_evidence(root, docs)
    path = root / "robot-worlds/work/slides.pdf"
    checks = [
        dict(page=page, text=f"{volume:,} units") for page, volume in enumerate(REGIONS_2025, 4)
    ]
    anchors(path.with_name("wr26.pdf"), dict(format="pdf", checks=checks), compact=True)
    pages = PdfReader(path).pages
    for page, expected in IMAGES.items():
        obj = pages[page - 1]["/Resources"]["/XObject"]["/Im1"]
        if hashlib.sha256(obj.get_data()).hexdigest() != expected:
            raise ValueError(f"Review IFR slide {page} again")
    print("Verified two regional totals and two manually read outlook images.")


def check_bridge(src, stock):
    regions = [(int(a), int(b)) for a, b in re.findall(r"regional (\d+) (\d+)", src)]
    shared = list(map(int, re.findall(r"shared (\d+)", src)))
    if regions != list(zip(ASIA, AMERICAS, strict=True)) or shared != list(WORLD):
        raise ValueError("Check the Lean outlook against slides 22–23")
    x, y = TARGET
    clauses = [
        f"schedule (regions k) ({x} - c) ({y} - u)",
        f"({x} - c - {sum(ASIA)}) + ({y} - u - {sum(AMERICAS)}) ≤ k",
        f"schedule (worldwide k) x y ↔ x + y ≤ {sum(WORLD)} + k",
        f"survive : u ≤ {stock}",
        f"schedule (worldwide k) 0 ({x}-u)) : {x - stock - sum(WORLD)} ≤ k",
    ]
    if any(clause not in src for clause in clauses):
        raise ValueError("Check the Lean targets and initial stock")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", type=Path)
    ap.add_argument("--root", type=Path)
    args = ap.parse_args()
    docs = read(LEDGER)["documents"]
    if args.root:
        verify_inputs(args.root, docs)
    data = observed(docs)
    if data != read(VINTAGE)["observed"]:
        raise ValueError("Reconcile earlier vintage computation before reuse")
    check_bridge(LEAN.read_text(), data["stock_2022_25"]["US"][-1])
    result = build(data)
    if args.write:
        args.write.write_text(json.dumps(result, indent=2) + "\n")
    elif result != read(RESULT):
        raise ValueError("Check historical windows, retained cohorts and outlook")
    print("Checked 2 targets, 14 historical windows, 4 survival cases and both Lean calendars.")


if __name__ == "__main__":
    main()
