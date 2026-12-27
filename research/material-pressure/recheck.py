"""Repeat three previously published analyses on their pinned inputs and a corrected view."""

import argparse
import json
import logging
from pathlib import Path

import annual_mines
import declines
import pooled_reserve
import sectors
from repair import ARCHIVE, repaired
from risk_rules import HERE, digest

from data.evidence import read

TARGET = HERE / "prior.json"


def previous():
    return {k: read(ARCHIVE / (k + ".json")) for k in ("declines", "sectors", "pooled_reserve")}


def policies(folder):
    # Preserve the full series identifier to compare assignments, including replacements
    # of missing labels. It is finer than the table used to estimate the peer rate.
    rows = list(pooled_reserve.observations(folder))
    keys = {}
    for key, series in annual_mines.mines(folder)[0].items():
        for _, _, _, year, *_ in annual_mines.risk_set({key: series}):
            if year > 2014:
                keys.setdefault(year, []).append((year, key))
    schedules = {}
    for flag in (False, True):
        for year, labels, forecasts, _ in pooled_reserve.predict(rows, flag):
            if len(set(keys[year])) != len(labels):
                raise ValueError("Repeated or missing assignment key")
            for pct in (5, 10, 20):
                shares = pooled_reserve.reserve(forecasts["partial10"], pct * len(labels) // 100)
                plan = schedules.setdefault(("flag" if flag else "plain") + str(pct), {})
                plan.update(zip(keys[year], shares, strict=True))
    return schedules


def compare_assignments(before, after):
    if not before or set(before) != set(after):
        raise ValueError("Unmatched policy sets")
    out = {}
    for name, prior in before.items():
        current = after[name]
        changes = [current.get(k, 0) - prior.get(k, 0) for k in (current.keys() | prior.keys())]
        lost = -sum(min(0, d) for d in changes)
        added = sum(max(0, d) for d in changes)
        if added - lost != sum(current.values()) - sum(prior.values()):
            raise ValueError("Coverage failed to balance")
        out[name] = {
            "out": str(lost),
            "in": str(added),
            "modified": sum(d != 0 for d in changes),
            "new": len(current.keys() - prior.keys()),
            "removed": len(prior.keys() - current.keys()),
        }
    return out


def run(folder, *, known=4530):
    return {
        "declines": declines.build(folder),
        "sectors": sectors.build(folder),
        "pooled_reserve": pooled_reserve.summary(
            list(pooled_reserve.observations(folder)), expected_known=known
        ),
    }


def harvest(root):
    old = run(root / "continuity/v1")
    for k, v in previous().items():
        if digest(v) != digest(old[k]):
            raise ValueError("Mismatch in " + k)
    print("Reproduced all three prior records", flush=True)
    with repaired(root) as (temp, audit):
        new = run(temp, known=4574)
        changes = compare_assignments(policies(root / "continuity/v1"), policies(temp))
    if new["declines"]["primary"] != new["sectors"]["metals"]["primary"]:
        raise ValueError("Different primary results")
    if new["declines"]["coverage"] != old["declines"]["coverage"]:
        raise ValueError("Changed conflict source")
    # Reuse unchanged coverage and publish no country lists.
    changed = {}
    for name in old:
        changed[name] = {k: v for k, v in new[name].items() if digest(old[name][k]) != digest(v)}
    return {
        "correction": audit,
        "source": digest(old),
        "rerun": digest(new),
        "changes": changed,
        "allocations": changes,
        "certificates": certificates(new),
    }


def certificates(res):
    c = {}
    for key in sectors.DOMAINS:
        vals = res["sectors"][key]["primary"]["counts"]
        if key == "metals":
            c["training"] = sum((vals["train"][k] for k in ("00", "01", "10", "11")), [])
        c[key] = sum((vals["test"][k] for k in ("00", "01", "10", "11")), [])
    return c


def reproduce(inp):
    x = previous()
    if digest(x) != inp["source"]:
        raise ValueError("Original reports changed")
    for k, v in inp["changes"].items():
        x[k].update(v)
    if certificates(x) != inp["certificates"] or digest(x) != inp["rerun"]:
        raise ValueError("Correction changed")
    return x


if __name__ == "__main__":
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--root", type=Path)
    mode.add_argument("--check", action="store_true")
    parser.add_argument("--private-output", type=Path)
    opt = parser.parse_args()
    inp = harvest(opt.root) if opt.root else read(TARGET)
    after = reproduce(inp)
    if opt.private_output:
        opt.private_output.write_text(json.dumps(inp, indent=2) + "\n")
    elif inp != read(TARGET):
        raise ValueError("Check corrected archive")
    for sector in sectors.DOMAINS:
        print(sector, after["sectors"][sector]["primary"]["gain"])
    print(after["pooled_reserve"]["totals"])
