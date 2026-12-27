"""Ordered US, China. Reproduce the committed test and the national extrapolation separately."""

import argparse
import hashlib
import html
import json
import re
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE / "automakers"
MAKERS = ("Toyota", "Honda", "Nissan")


def read(suffix):
    return json.loads((HERE / ("automakers" + suffix)).read_text())


def require(ok, name):
    if not ok:
        raise ValueError(name)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pair_sum(rows):
    return [sum(c) for c in zip(*rows, strict=True)]


def lock():
    item = read("-lock.json")
    saved = item.pop("sha256")
    require(
        saved == hashlib.sha256(json.dumps(item, sort_keys=True).encode()).hexdigest(),
        "Prediction digest",
    )
    require(item["plan_sha256"] == digest(HERE / "automakers-plan.md"), "Plan digest")
    require(item["order"] == ["US", "China"] and item["years"] == [2023, 2024, 2025], "order")
    for m in MAKERS:
        a, _, c = item["observations"][m]
        require(
            item["predictions"][m]
            == dict(scale=c, twice_trend=[3 * y - x for x, y in zip(a, c, strict=True)]),
            m,
        )
    return item


def toyota(path, year):
    from openpyxl import load_workbook

    book = load_workbook(path, read_only=True, data_only=True)
    rows = list(book.worksheets[4].values)
    book.close()
    require("Toyota (incl. Lexus)" in rows[0][1] and "Production" in rows[0][1], "Production sheet")
    result = {}
    for r, code in [(6, "U.S."), (28, "China")]:
        row = rows[r]
        require(row[2].split("/")[-1] == code, code)
        for y, k in zip(range(year - 2, year + 1), (10, 35, 60), strict=True):
            require(rows[2][k] == f"Jan.{y}" and rows[2][k + 18] == f"Oct.{y}", "calendar")
            months = 10 if y == 2026 else 12
            vals = row[k : k + 2 * months : 2]
            col = k + 24 if y != year else (85 if year == 2025 else 82)
            require(str(y) in str(rows[2][col]) and sum(vals) == row[col], str((code, y)))
            result.setdefault(str(y), []).append(list(vals))
    return result


def rows(path):
    for tr in re.findall(r"<tr\b[^>]*>(.*?)</tr>", path.read_text(), re.S):
        yield " ".join(html.unescape(re.sub("<[^>]*>", " ", tr)).split())


def nissan(path):
    prod = []
    for row in rows(path):
        cols = row.replace(",", "").split()
        if cols[:2] == ["Global", "sales"]:
            prod.clear()
        if cols[:2] == ["Global", "production"]:
            require(len(prod) == 2, "US and China")
            return [list(x) for x in zip(*prod, strict=True)]
        if cols and cols[0] in ("US", "China"):
            require(cols[0] == ("US", "China")[len(prod)] and len(cols) == 6, "production columns")
            prod.append([int(cols[3]), int(cols[5])])
    raise ValueError("Missing production table")


def rebuild(root, manifest):
    base = root / manifest["directory"]
    for k, p in manifest["documents"].items():
        require(digest(base / k) == p["sha256"], k)
    a = toyota(base / "toyota-25.xlsx", 2025)
    b = toyota(base / "toyota-26.xlsx", 2026)
    require(a["2025"] == b["2025"] and a["2024"] == b["2024"], "Toyota vintage")
    t = {y: [sum(v) for v in vs] for y, vs in a.items()}
    t["2026-10"] = [sum(v) for v in b["2026"]]
    t["2025-10"] = [sum(v[:10]) for v in b["2025"]]
    n25, n24 = nissan(base / "nissan-25.html")
    check24, n23 = nissan(base / "nissan-24.html")
    require(n24 == check24, "Nissan vintage")
    now, then = nissan(base / "nissan-26.html")
    n = {"2023": n23, "2024": n24, "2025": n25, "2025-10": then, "2026-10": now}
    cn = {}
    for label, k in [("2025-10", "cn10"), ("2026-10", "cn26"), ("2025", "cn25")]:
        (entry,) = [
            r for r in rows(base / (k + ".html")) if r.startswith("Motor Vehicles (10,000 sets)")
        ]
        cn[label] = int(F(entry.split()[-2]) * 10000)
    us = {
        r.split()[0][:7]: r.split()[1]
        for r in rows(base / "us.html")
        if re.match(r"202[56]-\d\d-01 ", r) and r[:7] <= "2026-10"
    }
    return dict(Toyota=t, Nissan=n, nbs=cn, us_millions_annual_rate=us)


def inputs(raw, manifest, frozen):
    h = manifest["honda"]
    require(h["2025"]["previous"] == h["2024"]["volumes"], "Honda vintage")
    rows = {k: raw[k] for k in ("Toyota", "Nissan")}
    rows["Honda"] = {y: h[y]["volumes"] for y in ("2023", "2024", "2025")}
    for key, measure in [("2026-10", "volumes"), ("2025-10", "previous")]:
        rows["Honda"][key] = pair_sum(
            [h[m][measure] for m in ("Jan", "Feb", "Mar", "Apr-Sep", "Oct")]
        )
    for m, r in rows.items():
        require(frozen["observations"][m] == [r[str(y)] for y in frozen["years"]], m)
    rates = raw["us_millions_annual_rate"]
    country = {}
    for period in raw["nbs"]:
        count = 10 if period.endswith("-10") else 12
        us = sum(F(rates[f"{period[:4]}-{m:02}"]) for m in range(1, count + 1)) * 1000000 / 12
        country[period] = [us, raw["nbs"][period]]
    return rows, country


def share(pair):
    a, b = pair
    return F(b, a + b)


def score(predicted, actual):
    def pool(d):
        return {**d, "Pool": pair_sum(list(d.values()))}

    a, b = pool(predicted), pool(actual)
    err = {m: abs(share(a[m]) - share(b[m])) for m in a}
    return dict(
        pooled_error_pp=round(float(100 * err["Pool"]), 6),
        mean_firm_error_pp=round(float(100 * sum(err[m] for m in MAKERS) / len(MAKERS)), 6),
        leaders_hit={
            m: (a[m][1] > a[m][0]) - (a[m][0] > a[m][1])
            == (b[m][1] > b[m][0]) - (b[m][0] > b[m][1])
            for m in a
        },
        predicted_china_pct={m: round(float(100 * share(v)), 5) for m, v in a.items()},
    )


def cutoff(group, national):
    us, cn = group
    u, c = national
    require(0 <= us <= u and 0 <= cn <= c and c - cn > u - us, "nested and larger residual")
    return F(us - cn, (c - cn) - (u - us))


def analyze(raw, manifest):
    frozen = lock()
    r, country = inputs(raw, manifest, frozen)
    actual = {m: v["2026-10"] for m, v in r.items()}
    scores = {
        k: score({m: frozen["predictions"][m][k] for m in MAKERS}, actual)
        for k in ("scale", "twice_trend")
    }
    series = {p: pair_sum([v[p] for v in r.values()]) for p in r["Honda"]}
    p = "2026-10"
    g = series[p]
    national = country[p]
    w = cutoff(g, national)
    residual = [x - y for x, y in zip(national, g, strict=True)]
    lean = (HERE.parents[1] / "proofs/Studies/ActiveLines.lean").read_text()
    require(
        3 * national[0] == 26690425 and national[1] == 26412000 and g == [2570081, 1693530],
        "Lean values",
    )
    require(w == F(2629653, 55175228) and "(2629653:ℝ)/55175228" in lean, "Lean cutoff")
    require(all(a > b for a, b in actual.values()), "group dominance")
    return dict(
        panel=series,
        observed=actual,
        score=scores,
        posthoc_same_months=score({m: v["2025-10"] for m, v in r.items()}, actual),
        output_at_one_pct={
            str(permille): [
                float((a + F(permille, 1000) * b) / 100) for a, b in zip(g, residual, strict=True)
            ]
            for permille in (0, 40, 50, 250, 1000)
        },
        national_proxy={k: [float(v[0]), v[1]] for k, v in country.items()},
        share_pct=round(100 * float(share(g)), 6),
        same_weight=str(w),
        china_outside_even_if_us_full=float((national[0] - g[1]) / residual[1]),
        asymmetric_intercept=float(F(g[0] - g[1], residual[1])),
        asymmetric_slope=float(residual[0] / residual[1]),
        stress_corners=[
            float(cutoff(g, [a * national[0], b * national[1]]))
            for a in [F(9, 10), F(11, 10)]
            for b in [F(9, 10), F(11, 10)]
        ],
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path)
    cli.add_argument("--save", action="store_true")
    a = cli.parse_args()
    manifest = read("-files.json")
    raw = rebuild(a.root, manifest) if a.root else read(".json")["inputs"]
    result = dict(inputs=raw, results=analyze(raw, manifest))
    if a.save:
        require(a.root, "Need inputs")
        BASE.with_suffix(".json").write_text(json.dumps(result, indent=2) + "\n")
    else:
        require(result == read(".json"), "Changed totals or scores")
    print(json.dumps(result["results"], indent=2))
    if a.root:
        print("9 archived files. 8 Honda tables use transcriptions only.")


if __name__ == "__main__":
    main()
