"""Replay the chamber bounds, supplier comparison and timing game without downloads."""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal
from fractions import Fraction
from math import sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "controlgame-files.json"
SAVED = HERE / "controlgame.json"
YEARS = range(2019, 2026)
PRODUCTS = {"刻蚀设备": "etch", "专用设备": "all", "MOCVD": "MOCVD", "LPCVD": "LPCVD"}
LAM = {f"{s}.html" for s in ("lam22", "lam24", "lam26", "dec21", "dec22", "dec24", "dec25")}
PROJECT = {"amec20", "amec21", "amec22", "half23", "half24", "amec24", "half25", "amec25"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def ledger():
    data = json.loads(LEDGER.read_bytes())
    docs = data["documents"]
    expected = {f"amec{year % 100}.pdf" for year in YEARS} | LAM
    expected.update(f"{name}.pdf" for name in PROJECT)
    expected.update(
        ["allen.pdf", "reinsch.pdf", "bis22.pdf", "wto.html", "tax.html", "fx23.html", "fx.html"]
    )
    require(data["version"] == "controlgame/v1" and docs.keys() == expected, "coverage")
    require({Path(k).stem for k, d in docs.items() if "project_page" in d} == PROJECT, "panel")
    for key, item in docs.items():
        require(
            key.endswith("." + item["format"])
            and item["checks"]
            and item["bytes"] > 0
            and re.fullmatch("[a-f0-9]{64}", item["sha256"])
            and item["url"].startswith("https://")
            and item["dated"] <= item["retrieved"][:10] <= "2026-12-27",
            key,
        )
    return docs


def numbers(row):
    return [int(x.replace(",", "")) for x in row]


def amec(pages):
    """Money in fen. Keep reported product scope, including its disappearance."""
    out = {}
    labels = {"revenue": "营业收入", "rd": "研发投入合计"}
    if "etch" in pages:
        labels.update(mainland="大陆地区", etch="刻蚀设备(?:销售约|收入为)")
    for key, label in labels.items():
        m = re.search(label + r"([\d,]+\.\d\d)", "".join(pages[key].split()))
        require(m, label)
        unit = 10**8 if key == "etch" else 1
        require(key != "etch" or m.string[m.end() :].startswith("亿元"), "etch unit")
        out[key] = int(Decimal(m[1].replace(",", "")) * 100 * unit)
    rows = re.findall(
        r"(刻蚀设备|专用设备|[A-Z]+)\s+腔\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\b",
        pages["chambers"],
    )
    out["chambers"] = {PRODUCTS[k]: numbers(v) for k, *v in rows}
    require(rows and len(out["chambers"]) == len(rows), "missing or duplicate chamber row")
    return out


def project(text):
    """Read the progress column only. An objective in the next column is not an outcome."""
    label = "用于5-3纳米逻辑芯片制造的ICP刻蚀机"
    compact = "".join(text.split())
    row = re.findall(label + r"(\d\.\d\d)(\d\.\d\d)(\d\.\d\d)(.+?)(?:研制成功|成功研制)", compact)
    require(len(row) == 1, "project row")
    _, current, cumulative, progress = row[0]
    stages = (
        ("在客户产线上量产", "production"),
        ("小量产", "small volume"),
        ("研发线上串线", "customer R&D"),
        ("客户端开展更多制程的验证", "validation"),
        ("开发阶段", "development"),
        ("研究阶段", "research"),
    )
    phase = next((stage for phrase, stage in stages if phrase in progress), None)
    require(phase, "project stage")
    return [phase, int(Decimal(current) * 100), int(Decimal(cumulative) * 100)]


def lam(text, annual):
    """Reconcile all seven regions with the reported total before selecting China."""
    heading = "Year Ended June" if annual else "Six Months Ended December"
    start = text.index(heading, text.index("by geographic region" + (" were" if annual else ":")))
    block = text[start : start + 750]
    dates = re.findall(r"(?:June|December) (\d+), (20\d\d)", block.split("thousands)")[0])
    n = 3 if annual else 4
    require(len(dates) == n and (annual or dates[:2] == dates[2:]), "periods")
    table = re.split(r"\(in thousands\) China ", block, flags=re.I)[1]
    values = numbers(re.findall(r"\b\d{1,3}(?:,\d{3})+\b", table)[: 8 * n])
    require(len(values) == 8 * n, "geographic table length")
    result = {}
    for i, (day, year) in enumerate(dates):
        require(sum(values[i:-n:n]) == values[-n + i], "geographic sum")
        if annual or i >= 2:
            period = date(int(year), 6 if annual else 12, int(day))
            result[period.isoformat()] = [values[i], values[-n + i]]
    return result


def extract(root, docs):
    from pypdf import PdfReader

    if not __package__ and str(HERE.parents[1]) not in sys.path:
        sys.path.insert(0, str(HERE.parents[1]))
    from data.evidence import Text, anchors, archived, normalized

    folder = root / "controlgame/v1"
    require({p.name for p in folder.iterdir()} == docs.keys(), "private file set")
    data = {"amec_fen": {}, "lam_usd_thousands": {}, "yuan_per_usd": {}, "project_rmb_m": {}}
    for name, item in docs.items():
        path = archived(folder, Path(name).stem, item)
        if item["format"] == "html":
            parser = Text()
            parser.feed(path.read_text(encoding=item.get("encoding", "utf-8")))
            parser.close()
            text = " ".join(" ".join(parser.parts).split())
            for check in item["checks"]:
                require(normalized(check["text"]) in normalized(text), name)
            if name in LAM:
                periods = lam(text, name.startswith("lam"))
                require(max(periods) == item["dated"], "filing period")
                rows = data["lam_usd_thousands"]
                for end, values in periods.items():
                    require(rows.setdefault(end, values) == values, "conflicting filings")
            if name.startswith("fx"):
                years = text.split("COUNTRY CURRENCY ")[1].split()[:4]
                rates = text.split("CHINA, P.R. YUAN ")[1].split()[:4]
                for year, rate in zip(years, rates, strict=True):
                    prior = data["yuan_per_usd"].setdefault(year, rate)
                    require(prior == rate, "conflicting exchange rates")
        else:
            anchors(path, item, compact=True)
            if not name.startswith(("amec", "half")):
                continue
            pdf = PdfReader(path)
            if "project_page" in item:
                row = project(pdf.pages[item["project_page"] - 1].extract_text())
                data["project_rmb_m"][Path(name).stem] = row
            if name.startswith("amec"):
                pages = {k: pdf.pages[i - 1].extract_text() for k, i in item["pages"].items()}
                data["amec_fen"]["20" + name[4:6]] = amec(pages)
    return data


def vintage(opening, made, sold, closing):
    """Assume a single pool and unobserved exits only. No first-in-first-out rule."""
    residual = opening + made - sold - closing
    require(min(opening, made, sold, closing, residual) >= 0, "pool needs extra inflows")
    return {
        "exit_residual": residual,
        "same_year": [max(0, sold - opening), min(sold, made)],
        "older": [max(0, sold - made), min(sold, opening)],
    }


def two_years(opening, first, second):
    """Sales from either year's production, counting first-year carryover once."""
    p, s, stock = first
    q, t, _ = second
    vintage(opening, *first)
    vintage(stock, *second)
    # Sell older units first for the lower bound. For the upper endpoint sell
    # fresh units first and pass any unsold new production into year two.
    older = min(opening, s + min(stock, t))
    fresh = min(s, p)
    carry = min(stock, p - fresh)
    return [s + t - older, fresh + min(t, q + carry)]


def game(gap, reserve, floor, software, *, tail=1000, aid=100, loss=40000):
    """Backward induction. One chamber price = 10,000. Tail is paid one year earlier."""
    require(min(gap, reserve, floor, aid, loss) >= 0 and 0 <= tail <= 10000, "game")
    require(0 <= software <= 1, "software cost fraction")

    # The late payment has present value 90% of face value. Accept on a tie.
    def reply(grant):
        feasible = 0 < gap <= reserve
        margin10 = tail + 10 * (grant - floor - 300 * software)
        early = feasible and margin10 >= 0
        delay = int(gap > 0 and not early)
        return {
            "delay": delay,
            "grant": grant,
            "accelerated": gap if early else 0,
            "china": -loss * delay - (gap * grant if early else 0),
            "us": 30000 * delay - 10000 - 5000 * software,
        }

    # China prefers no grant and the US prefers open on government ties.
    restricted = max((reply(0), reply(aid)), key=lambda r: r["china"])
    return {"restrict": restricted["us"] > 0, "if_restricted": restricted}


def selective(share, relative_visibility, software=0):
    """Only the supplier sees usable reserves. Support is contingent on performance."""
    require(0 <= share <= 1 and relative_visibility > 0, "selection")
    visible = share * relative_visibility / (1 - share + share * relative_visibility)
    high, low = [game(100, k, 180, software)["if_restricted"] for k in (205, 0)]

    def value(p):
        return p * high["us"] + (1 - p) * low["us"]

    return {
        "visible_share": str(visible),
        "us_true": str(value(share)),
        "us_from_reports": str(value(visible)),
    }


def pct(current, base):
    return round(100 * (current / base - 1), 2)


def calendar(rows):
    """June FY less its first half plus the following half. Keep 52/53 week boundaries."""
    periods = {(date.fromisoformat(d).year, date.fromisoformat(d).month): d for d in rows}
    expected = {(y, 6) for y in range(2020, 2027)} | {(y, 12) for y in range(2020, 2026)}
    require(len(rows) == len(periods) and periods.keys() == expected, "Lam coverage")
    result = {}
    for year in range(2021, 2026):
        a, b, c = periods[year - 1, 12], periods[year, 6], periods[year, 12]
        days = (date.fromisoformat(c) - date.fromisoformat(a)).days
        require(days in (364, 371), "week count")
        china, world = [j - i + k for i, j, k in zip(rows[a], rows[b], rows[c], strict=True)]
        require(0 < china < world, "Lam revenue")
        result[str(year)] = [days // 7, china, world - china, round(100 * china / world, 2)]
    return result


def domestic(firm, tolerance=10**8):
    """Overlap of mainland and etch revenue. Allow one million yuan either way."""
    total, mainland, etch = (firm[k] for k in ("revenue", "mainland", "etch"))
    require(0 <= mainland <= total and 0 <= etch <= total and tolerance >= 0, "margins")
    return max(0, mainland + etch - total - tolerance), min(mainland, etch + tolerance)


def comparison(firms, rates, lam_years):
    """Annual average FX, Lam as a scale, no common product denominator assumed."""
    require(rates.keys() == {str(y) for y in range(2020, 2026)}, "FX coverage")
    ratios = {}
    growth = {}
    for y, (weeks, china, _, _) in lam_years.items():
        denom = float(rates[y]) * 100_000 * china
        lo, hi = ratios[y] = [v / denom for v in domestic(firms[y])]
        if y != "2021":
            prev = str(int(y) - 1)
            a, b = ratios[prev]
            # Normalizing Lam to 52 weeks multiplies the relative ratio by weeks/52.
            growth[y] = [pct(lo, b), pct(hi, a), pct(lo * weeks, b * lam_years[prev][0])]
    return {
        "ratio_pct": {y: [round(100 * r, 3) for r in bounds] for y, bounds in ratios.items()},
        "growth_pct_low_high_weekly_low": growth,
        "post_cagr_pct": [
            pct((ratios["2025"][i] / ratios["2022"][1 - i]) ** (1 / 3), 1) for i in (0, 1)
        ],
        "last_year_trim_pct": round(100 * (1 - ratios["2024"][1] / ratios["2025"][0]), 2),
    }


def milestones(panel, docs):
    require(panel.keys() == PROJECT, "project observations")
    response = date.fromisoformat(docs["wto.html"]["dated"])
    elapsed = {}
    for key in sorted(panel, key=lambda k: docs[k + ".pdf"]["dated"]):
        stage = panel[key][0]
        if stage in ("small volume", "production"):
            released = date.fromisoformat(docs[key + ".pdf"]["dated"])
            elapsed.setdefault(stage, (released - response).days)
    return elapsed


def results(data):
    firms = data["amec_fen"]
    require(firms.keys() == {str(y) for y in YEARS}, "AMEC coverage")
    total = {}
    for y, firm in firms.items():
        scope = {"all"} if y < "2022" or y == "2025" else {"etch", "MOCVD"}
        if y == "2024":
            scope.add("LPCVD")
        rows = firm["chambers"]
        require(rows.keys() == scope, "product scope")
        total[y] = [sum(col) for col in zip(*rows.values(), strict=True)]
        require(len(total[y]) == 3 and min(total[y]) > 0, "counts")
    etch = {y: firms[y]["chambers"]["etch"] for y in ["2022", "2023", "2024"]}
    _, target, opening = etch["2022"]
    made, sold, reserve = etch["2023"]
    first = vintage(opening, *etch["2023"])
    second = vintage(reserve, *etch["2024"])
    cumulative = two_years(opening, etch["2023"], etch["2024"])
    pre = [(total["2021"][1] / total[y][1]) ** (1 / (2021 - int(y))) for y in ("2019", "2020")]
    low, high = first["same_year"]
    upper = total["2025"][1]
    lam_years = calendar(data["lam_usd_thousands"])
    halves = data["lam_usd_thousands"]
    h2 = [halves[d][0] for d in ("2022-12-25", "2023-12-24")]
    h1 = [lam_years[y][1] - v for y, v in zip(("2022", "2023"), h2, strict=True)]
    return {
        "days_from_challenge_to_disclosure": milestones(data["project_rmb_m"], ledger()),
        "growth_2023_pct": {
            **{k: pct(firms["2023"][k], firms["2022"][k]) for k in ["revenue", "rd"]},
            "etch_made": pct(made, etch["2022"][0]),
            "etch_sold": pct(sold, target),
        },
        "etch_2023": first,
        "etch_2024": second,
        "post_2022_sales_through_2024": cumulative,
        "pre_annual_sales_growth_pct": [pct(g, 1) for g in pre],
        "two_year_targets_at_pre_rates": [round(target * (g + g**2), 2) for g in pre],
        "break_even_growth_pct": [
            round(50 * (sqrt(1 + 4 * n / target) - 3), 3) for n in cumulative
        ],
        "gap_2023": [target - high, target - low],
        "older_pct_needed": [round(100 * (target - x) / (sold - x), 2) for x in [high, low]],
        "first_2024_miss": second["same_year"][0] - target + 1,
        "etch_2025_max_growth_pct": pct(upper, etch["2024"][1]),
        "listed_chambers": total,
        "lam_weeks_china_rest_share": lam_years,
        "lam_china_2023_half_changes_pct": [pct(h[1], h[0]) for h in (h1, h2)],
        "lam_rest_2023_pct": pct(lam_years["2023"][2], lam_years["2022"][2]),
        "relative_revenue": comparison(firms, data["yuan_per_usd"], lam_years),
        "selective": selective(Fraction(1, 2), 3),
        "lam_china_change_pct": [
            pct(lam_years[str(y)][1], lam_years[str(y - 1)][1]) for y in range(2023, 2026)
        ],
        "scenarios": {
            str(floor): [game(100, reserve, floor, z) for z in (1, 0)] for floor in (80, 180, 300)
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="private parent containing controlgame/v1")
    args = parser.parse_args()
    docs = ledger()
    saved = json.loads(SAVED.read_bytes())
    data = saved["inputs"]
    if args.root is not None:
        require(extract(args.root, docs) == data, "raw extraction disagrees")
        checks = sum(len(d["checks"]) for d in docs.values())
        print(f"{len(docs)} files, {checks} passage checks, raw aggregates reproduced")
    output = results(data)
    require(output == saved["results"], "published calculations changed")
    print("7 AMEC years, 8 project rows, 13 Lam periods, 5 revenue ratios, 2 etch cohorts, 6 games")
    print(
        "Same-year sales bounds", output["etch_2023"]["same_year"], output["etch_2024"]["same_year"]
    )


if __name__ == "__main__":
    main()
