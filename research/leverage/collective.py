"""Reconcile two labor sources, then solve a separate sequential game."""

import argparse
import json
import re
from fractions import Fraction as F
from math import ceil
from pathlib import Path

from pypdf import PdfReader

from data.evidence import anchors, archived, read

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "collective-files.json"
RESULT = HERE / "collective.json"
PERIODS = [
    ("Depression", 1930, 1939),
    ("WWII & aftermath", 1940, 1947),
    ("Post-WWII Golden Years", 1948, 1970),
]


def work(text):
    # The scan has thousands separators read as spaces or periods on three rows.
    n = r"(?:\d[ ,.]\d{3}|\d{1,3})"
    pat = rf"^(19\d\d)[_ -]+({n})\s+\d+\.\d\s+\S+\s+({n})\s+\S+\s+(\d{{1,3}}[,.]\d{{3}})\s"
    rows = []
    for match in re.finditer(pat, text, re.M):
        year = int(match[1])
        if 1930 <= year <= 1970:
            rows.append([year, *[int(re.sub(r"\D", "", v)) for v in match.groups()[1:]]])
    if [r[0] for r in rows] != list(range(1930, 1971)):
        raise ValueError("Need one BLS row for every year 1930 through 1970")
    return rows


def regional(text):
    rows = {}
    for name, start, end in PERIODS:
        match = re.search(re.escape(name) + r" ((?:\d+ ){5})(\d+\.\d)", text)
        if not match:
            raise ValueError("Missing death row")
        *regions, total = map(int, match[1].split())
        if sum(regions) != total or round(total / (end - start + 1), 1) != float(match[2]):
            raise ValueError("Period totals do not reconcile")
        rows[name] = regions
    return rows


def rebuild(root):
    ledger = read(LEDGER)
    paths = {}
    for k, source in ledger.items():
        path = archived(root / "collective/v1", k, source)
        anchors(path, source, compact=True)
        paths[k] = path
    strikes = " ".join(PdfReader(paths["strikes"]).pages[34].extract_text().split())
    table = PdfReader(paths["bls"]).pages[14].extract_text()
    return {"bls_year_starts_workers_k_days_k": work(table), "deaths_ne_mw_w_s": regional(strikes)}


def outcome(b, h, s, c, p):
    """b is the contested transfer. h and s are losses when force is used."""
    if b <= 0 or min(h, s, c) < 0 or not 0 <= p <= 1:
        raise ValueError("Invalid utility or probability")
    resists = (1 - p) * b > p * h
    gain = p * (b - s) if resists else b
    if gain <= c:
        return "ordinary", F(0)
    return ("resistance", p) if resists else ("yield", F(0))


def regional_bound(early, late, starts, later_starts):
    """Bound late exposure in regions retaining at least q of the old rate."""
    if len(early) != 4 or len(late) != 4 or min(early) <= 0 or min(late) < 0:
        raise ValueError("Need four matched regions with positive early deaths")
    cap = max(F(y, x) for x, y in zip(early, late, strict=True)) * starts
    return [
        {
            "threshold": str(q),
            "max_starts_at_or_above": min(later_starts, int(cap / q)),
            "min_starts_below": max(0, later_starts - int(cap / q)),
        }
        for q in [F(1), F(1, 2), F(1, 5)]
    ]


def report(data):
    rows = data["bls_year_starts_workers_k_days_k"]
    if [r[0] for r in rows] != list(range(1930, 1971)):
        raise ValueError("Unexpected coverage")
    results = []
    for name, start, end in PERIODS:
        years = end - start + 1
        deaths = sum(data["deaths_ne_mw_w_s"][name])
        starts, workers, days = [
            sum(r[i] for r in rows if start <= r[0] <= end) for i in range(1, 4)
        ]
        results.append(
            dict(
                period=[start, end],
                deaths=deaths,
                starts=starts,
                workers_k=workers,
                days_k=days,
                starts_per_year=round(starts / years, 3),
                deaths_per_year=round(deaths / years, 4),
                per_thousand_starts=round(1000 * deaths / starts, 5),
                per_million_worker_involvements=round(1000 * deaths / workers, 5),
                per_million_idle_days=round(1000 * deaths / days, 5),
            )
        )
    a, _, b = results
    extra = ceil(F(a["deaths"] * b["starts"], a["starts"])) - b["deaths"]
    counts = data["deaths_ne_mw_w_s"]
    cases = []
    for c, p in [(32, F(1, 4)), (8, F(1, 4)), (8, F(3, 4)), (8, F(0))]:
        branch, prob = outcome(100, 100, 20, c, p)
        cases.append(dict(cost=c, p=str(p), choice=branch, incident=str(prob)))
    return {
        "evidence": data,
        "periods": results,
        "extra_for_parity_per_start": extra,
        "regional_bound": regional_bound(
            counts[PERIODS[0][0]], counts[PERIODS[-1][0]], a["starts"], b["starts"]
        ),
        "game": {"stake": 100, "harm": 100, "sanction": 20, "cases": cases},
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path)
    p.add_argument("--print-json", action="store_true")
    args = p.parse_args()
    obs = rebuild(args.root) if args.root else read(RESULT)["evidence"]
    got = report(obs)
    if args.print_json:
        print(json.dumps(got, indent=2))
        return
    if got != read(RESULT):
        raise ValueError("Checked estimates changed")
    print(
        "Verified 41 years, 3 regional rows and 4 game outcomes"
        + (" from five archived documents" if args.root else " using published inputs")
    )


if __name__ == "__main__":
    main()
