"""Score the frozen screen. Declines and increases in reported shortages score positive."""

import json
import re
from itertools import combinations
from statistics import mean

from openpyxl import load_workbook
from stop180_screen import IP, SCREEN, SHORTAGE, validate_screen


def quarter(path, year, q):
    wb = load_workbook(path, read_only=True, data_only=True)
    rows = list(wb["Table 3b"].values)
    wb.close()
    if (
        f"{year} Quarter {q}" not in rows[0][0]
        or rows[4][5] != "Insufficient supply of materials"
        or rows[4][8] != "Insufficient orders"
        or "at least one" not in rows[1][0]
    ):
        raise ValueError(f"Check capacity table {path.name}")

    def read(cell):
        if cell == "Z":
            return 0.05
        if cell in ("D", "S", None):
            return None
        if not isinstance(cell, int | float) or not 0 <= cell <= 100:
            raise ValueError(f"Review value {cell} in {path.name}")
        return cell

    data = {
        str(r[0]): [read(r[k]) for k in (5, 6, 8, 9)]
        for r in rows
        if str(r[0]) in SHORTAGE.values()
    }
    if len(data) != len(SHORTAGE):
        raise ValueError("Missing QPC sector")
    return data


def series(path, codes, years):
    panel = {}
    for line in path.read_text(encoding="latin1").splitlines():
        match = re.match(r'^"([A-Z0-9]+)"\s+(\d{4})\s+', line)
        if not match or match.group(1) not in codes or int(match.group(2)) not in years:
            continue
        key = match.group(1), int(match.group(2))
        if key in panel:
            raise ValueError("Repeated IP series")
        panel[key] = [float(v) for v in line.split()[2:]]
    if len(panel) != len(codes) * len(years) or any(
        len(v) != 12 or min(v) <= 0 for v in panel.values()
    ):
        raise ValueError("Incomplete industrial production coverage")
    return panel


def concordance(pred, observed):
    if len(observed) < 2:
        return None
    wins = ties = losses = 0
    for a, b in combinations(sorted(observed), 2):
        sign = (pred[a] - pred[b]) * (observed[a] - observed[b])
        wins += int(sign > 0)
        ties += int(sign == 0)
        losses += int(sign < 0)
    return {
        "right": wins,
        "ties": ties,
        "wrong": losses,
        "pct": round(100 * (wins + 0.5 * ties) / (wins + ties + losses), 3),
    }


def panel_score(table, observed, minimum):
    scores = {}
    for rule in ("world", "purchase_share", "omit_small", "direct"):
        pred = {k: d[rule] for k, d in table.items()}
        score = concordance(pred, observed)
        if score is None:
            raise ValueError("No informative comparisons")
        if len(observed) > 2:
            leave = [
                concordance(pred, {k: z for k, z in observed.items() if k != drop})["pct"]
                for drop in observed
            ]
            score["leave_one_out_pct"] = [min(leave), max(leave)]
        scores[rule] = score
    passed = (
        scores["world"]["pct"] >= 60 and scores["world"]["pct"] > scores["purchase_share"]["pct"]
    )
    return {
        "observations": observed,
        "scores": scores,
        "n": len(observed),
        "test": ("pass" if passed else "fail") if len(observed) >= minimum else "open",
    }


def compare(root):
    table = json.loads(SCREEN.read_text())
    validate_screen(root, table)
    years = [2023, 2024, 2025]
    raw = root / "stop180/raw"
    qpc = {
        (y, q): quarter((root / "trade-stop/v1" if y == 2025 else raw) / f"qpc{y}-{q}.xlsx", y, q)
        for y in years
        for q in [2, 3]
    }
    industrial = series(raw / "ip_sa.txt", set(IP.values()), years)
    report = {}
    for year in [2024, 2025]:
        change = {}
        for outcome, pos in [("material", 0), ("orders", 2)]:
            values = {}
            se = {}
            for code, k in SHORTAGE.items():
                cells = [qpc[y, q][k] for y in (year - 1, year) for q in (2, 3)]
                if all(r[pos] is not None for r in cells):
                    values[code] = round(
                        (sum(r[pos] for r in cells[2:]) - sum(r[pos] for r in cells[:2])) / 2, 4
                    )
                    se[code] = [r[pos + 1] for r in cells]
            change[outcome] = panel_score(table, values, 9) | {"reported_se_pp": se}
        decline = {
            c: round(
                100 * (1 - mean(industrial[k, year][4:10]) / mean(industrial[k, year - 1][4:10])), 6
            )
            for c, k in IP.items()
        }
        change["output"] = panel_score(table, decline, 12)
        report[str(year)] = change
    return report
