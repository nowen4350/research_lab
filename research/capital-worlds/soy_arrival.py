"""Chinese soybean imports in kg from reported net weights and rounded monitors."""

import json
import re
from collections import Counter
from functools import lru_cache

from pypdf import PdfReader
from soy_annual import trade
from soy_inputs import manifest, verify
from soy_routes import BR, CN, US, require, tonnes

WORLD, OUTSIDE = 0, -1
LABELS = {US: "US", BR: "Brazil", OUTSIDE: "outside", WORLD: "total"}
SCOPE = "大豆（12019011,12019019,12019020,12019030,12019090）"


def table(text, p):
    """UIBE grain monitor tables 5 and 9/10. Keep current and cumulative columns apart."""
    y, m = divmod(p, 100)
    compact = re.sub(r"\s", "", text)
    require(
        "中国海关总署" in compact and (SCOPE in compact or p == 202505),
        "Missing product definition",
    )
    early = p < 202510
    unit, kg = ("万吨", 10**6) if early else ("千吨", 10**5)
    prefix = f"{y} 年 {m} 月中国"
    totals = f"表 5：{prefix}粮食分产品进口量情况（{unit}）"
    by_country = (
        f"表 9：{prefix}大豆前十大粮食进口来源地" if early else f"表 10：{prefix}大豆进口来源地"
    ) + f"（{unit}）"

    def values(title, label, pair):
        require(text.count(title) == 1, "Monitor heading or unit")
        lines = text.split(title)[1].splitlines()[1:12]
        require(f"{m}月当月1至{m}月累计" in "".join(lines[:2]).replace(" ", ""), "Month order")

        def number(index, col):
            vals = [s[col] for line in lines if len(s := line.split()) > col and s[index] == label]
            if (
                (not vals or vals == ["-"])
                and label == "美国"
                and col == 1
                and 202509 <= p <= 202512
            ):
                return None
            (v,) = vals
            require(re.fullmatch(r"\d+\.\d", v), "Monitor quantity precision")
            return int(v.replace(".", "")) * kg

        return number(0, 1), number(4 if pair else 0, 5 if pair else 4)

    result = {
        WORLD: values(totals, "大豆", False),
        US: values(by_country, "美国", True),
        BR: values(by_country, "巴西", True),
    }
    monthly = {k: x[0] for k, x in result.items() if x[0] is not None}
    ytd = {k: x[1] for k, x in result.items()}
    vector(ytd[US], ytd[BR], ytd[WORLD])
    return ytd, monthly


def un_months(folder, y):
    reported, est, rows = {}, 0, 0
    cumulative = Counter()
    for m in range(1, 13):
        p = y * 100 + m
        data, _, stats = trade(folder, CN, p)
        est += stats["estimated"]
        rows += stats["records"]
        cumulative.update(data)
        reported[p] = {US: cumulative[US], BR: cumulative[BR], WORLD: sum(cumulative.values())}
    return reported, est, rows, cumulative


@lru_cache(maxsize=1)
def monthly(folder):
    """Use the original reports available here. No private intermediate cache."""
    ui, reported = {}, {}
    for name in manifest("arrival"):
        if not name.startswith("uibe-"):
            continue
        p = int(name[5:11])
        pdf = PdfReader(folder / name)
        pages = [2, 3, 5, 6, 9, 10] if p < 202510 else [2, 3, 6, 7, 11, 12]
        text = "\n".join(pdf.pages[i - 1].extract_text() for i in pages)
        ui[p], reported[p] = table(text, p)
    require(len(ui) == 31 and len(reported) == 31, "Monitor coverage")
    official, est, _, c = un_months(folder, 2024)
    require(est == 0 and c == trade(folder, CN, 2024)[0], "UN 2024 monthly reconciliation")
    return ui | official, ui, reported


def vector(us, br, total):
    require(us >= 0 and br >= 0 and total >= us + br, "Negative monthly balance")
    return {WORLD: total, US: us, BR: br, OUTSIDE: total - us}


def span(d, y, m, n):
    """Inclusive months from a specified set of cumulative endpoints."""
    require(1 <= m <= n <= 12, "Invalid monthly interval")

    def diff(k):
        return d[100 * y + n][k] - (d[100 * y + m - 1][k] if m > 1 else 0)

    return vector(diff(US), diff(BR), diff(WORLD))


def join(a, b):
    return {k: a[k] + b[k] for k in LABELS}


def period(d, y, m, n):
    if m <= n:
        return span(d, y, m, n)
    return join(span(d, y, m, 12), span(d, y + 1, 1, n))


def comparison(a, b):
    return {name: tonnes(b[k] - a[k]) for k, name in LABELS.items()}


def deadline(core, edges):
    """Independent unknown partial months, no distributional assumptions.

    For missing US origins on a boundary use the maximum compatible US mass
    and the maximum outside mass separately. They need not occur together.
    """
    bands = {}
    for k in LABELS:
        change = core[1][k] - core[0][k]
        lo = change - sum(e[k] for e in edges[0])
        hi = change + sum(e[k] for e in edges[1])
        bands[k] = (lo, hi)
    dmin, dmax = (-bands[US][1], -bands[US][0])
    gmin, gmax = bands[OUTSIDE]
    out = {name: [tonnes(x) for x in bands[k]] for k, name in LABELS.items()}
    out["filled"] = [tonnes(max(0, min(d, g))) for d, g in ((dmin, gmin), (dmax, gmax))]
    out["unfilled"] = [
        tonnes(max(0, min(d, -t))) for d, t in ((dmin, bands[WORLD][1]), (dmax, bands[WORLD][0]))
    ]
    return out


def bunching(core, edges, k):
    """One series at a time. Break point in the allowed difference of date shares."""
    lower = upper = core[1][k] - core[0][k]
    width = 0
    for a, b in zip(*edges, strict=True):
        lower += min(0, b[k] - a[k])
        upper += max(0, b[k] - a[k])
        width += min(a[k], b[k])
    slack = max(lower, -upper, 0)
    return {
        "same_fraction": [tonnes(lower), tonnes(upper)],
        "zero_reachable_ppm": round(10**6 * slack / width)
        if width and slack <= width
        else (0 if not slack else None),
    }


def start(d, year):
    core = [span(d, y, 4, 8) for y in (year - 1, year)]
    edges = [[span(d, y, m, m) for m in (3, 9)] for y in (year - 1, year)]
    return {
        "180d": deadline(core, edges),
        "timing": {LABELS[k]: bunching(core, edges, k) for k in (US, WORLD)},
    }


def peak(d, y, first):
    """Minimum end-of-month gap from equal import pace, omitting absent dates."""
    changes = {
        m: span(d, y, first, m)[WORLD] - span(d, y - 1, first, m)[WORLD]
        for m in range(first, 13)
        if y * 100 + m in d
    }
    m = min(changes, key=changes.get)
    return {"through_month": m, "shortfall": tonnes(max(0, -changes[m]))}


def exact(folder, y):
    partners = trade(folder, CN, y)[0]
    return vector(partners[US], partners[BR], sum(partners.values()))


def launch_path(d):
    """March 10 start, exact month end. Only March's split is missing."""
    march = [span(d, y, 3, 3) for y in (2024, 2025)]
    rows = {}
    for m in range(4, 13):
        prior, now = (span(d, y, 4, m) for y in (2024, 2025))
        band = deadline((prior, now), [(v,) for v in march])
        # Independent extremes put every earlier (or every later) March tonne in-window.
        joint = sum(now[k] - prior[k] for k in (US, BR))
        rows[f"{m:02}"] = [
            *band["US"],
            *band["total"],
            tonnes(joint - march[0][US] - march[0][BR]),
            tonnes(joint + march[1][US] + march[1][BR]),
        ]
    return rows


def earlier(folder):
    """2017 estimated monthly kg conflict with the annual report. Keep both."""
    prior, est, n17, _ = un_months(folder, 2017)
    later, e18, n18, all18 = un_months(folder, 2018)
    jan, _, sample = trade(folder, CN, 201901)
    require(
        est == n17 and not e18 and not sample["estimated"] and all18 == trade(folder, CN, 2018)[0],
        "Historic monthly scope",
    )
    national = json.loads((folder / "national-201707.json").read_bytes())
    require(
        national["count"] == 9
        and all(t["qtyUnitAbbr"] == "N/A" and not t["netWgt"] for t in national["data"]),
        "July tariff quantities",
    )
    known = exact(folder, 2017)
    estimated = span(prior, 2017, 1, 12)

    def components(r):
        return r[US], r[BR], r[OUTSIDE] - r[BR]

    def match_year(row):
        u, b, r = (
            round(x * y / z)
            for x, y, z in zip(
                components(row), components(known), components(estimated), strict=True
            )
        )
        return vector(u, b, u + b + r)

    after = span(later, 2018, 8, 12)
    edges = [
        (span(prior, 2017, 7, 7), span(later, 2018, 1, 1)),
        (span(later, 2018, 7, 7), vector(jan[US], jan[BR], sum(jan.values()))),
    ]

    def scenario(f):
        core = (f(span(prior, 2017, 8, 12)), after)
        boundary = ((f(edges[0][0]), edges[0][1]), edges[1])
        return {
            "Jul-Dec": comparison(f(span(prior, 2017, 7, 12)), span(later, 2018, 7, 12)),
            "180d": deadline(core, boundary),
            "timing_total": bunching(core, boundary, WORLD),
        }

    return {
        "monthly_rows": n17 + n18 + sample["records"],
        "estimated_2017": est,
        "monthly_less_annual_2017": comparison(known, estimated),
        "reported": scenario(lambda x: x),
        "rescale_2017_groups_to_annual": scenario(match_year),
    }


def reported_changes(d, ui, reported):
    """How far do standalone month estimates differ from YTD differences?"""

    def max_change(y, k):
        return max(
            abs(a[k] - (ui[t][k] - ui[t - 1][k]))
            for t, a in reported.items()
            if t // 100 == y and t - 1 in ui and k in a
        )

    def total(months, k):
        return sum(reported[202500 + m][k] for m in months)

    single = vector(*(total(range(4, 9), k) for k in (US, BR, WORLD)))
    return {
        "max_month_vs_difference": {
            str(y): {LABELS[k]: tonnes(max_change(y, k)) for k in (US, BR, WORLD)}
            for y in (2024, 2025, 2026)
        },
        "max_abs_monitor_UN_2024_ytd": {
            LABELS[k]: tonnes(max(abs(d[t][k] - v[k]) for t, v in ui.items() if t // 100 == 2024))
            for k in (US, BR, WORLD)
        },
        "unavailable_US_months": [p for p, a in reported.items() if US not in a],
        "Sep_Dec_US_by_ytd": tonnes(span(d, 2025, 9, 12)[US]),
        "Apr_Aug_individual_months": comparison(span(d, 2024, 4, 8), single),
    }


def compute(folder):
    verify(folder, manifest("arrival"))
    for name in ("china-month.json", "china-tar-month.json"):
        rows = json.loads((folder / name).read_bytes())["data"]
        require(
            all(r["reporterCode"] == CN and r["freqCode"] == "M" for r in rows)
            and max(int(r["period"]) for r in rows) == 202412,
            "Earlier UN monthly vintage",
        )
    sept = json.loads((folder / "un-156-202509.json").read_bytes())
    require(
        not sept["error"] and sept["count"] == 0 and not sept["data"], "New UN monthly coverage"
    )
    d, ui, reported = monthly(folder)
    a, b = (period(d, y, 10, 9) for y in (2024, 2025))
    # Keep the two years' cumulative levels. Check annual customs and printed flows separately.
    alt = d | {202512: exact(folder, 2025)}
    flows = {
        k: d[202602][k] + sum(reported[p][k] for p in range(202603, 202610))
        for k in (US, BR, WORLD)
    }
    with_jan = d | {
        y * 100 + 1: {k: ui[y * 100 + 2][k] - reported[y * 100 + 2][k] for k in (US, BR, WORLD)}
        for y in (2025, 2026)
    }

    def window(m, n):
        return comparison(period(d, 2024, m, n), period(d, 2025, m, n))

    return {
        "unit": "tonnes, 2025 start less 2024 start unless labeled",
        "reports": len(ui),
        "UN_2024_rows": un_months(folder, 2024)[2],
        "annual_monitor_less_UN": {
            str(y): comparison(exact(folder, y), span(ui, y, 1, 12)) for y in (2023, 2024, 2025)
        },
        "vintage": reported_changes(d, ui, reported),
        "2024_calendar_monitors": comparison(span(ui, 2023, 1, 12), span(ui, 2024, 1, 12)),
        "periods": {
            f"{m:02}-{n:02}": window(m, n)
            for m, n in (
                (1, 2),
                (1, 4),
                (3, 4),
                (3, 8),
                (4, 8),
                (1, 8),
                (9, 12),
                (1, 12),
                (9, 2),
                (10, 3),
                (9, 8),
            )
        },
        "Feb_Aug": comparison(span(d, 2024, 2, 8), span(with_jan, 2025, 2, 8)),
        "Feb_Jan": comparison(*(period(with_jan, y, 2, 1) for y in (2024, 2025))),
        "2026_Jan-Aug": comparison(span(d, 2025, 1, 8), span(d, 2026, 1, 8)),
        "October_start": {
            "2024_levels": {name: tonnes(a[k]) for k, name in LABELS.items()},
            "2025_levels": {name: tonnes(b[k]) for k, name in LABELS.items()},
            "change": comparison(a, b),
            "using_2025_UN_annual": comparison(a, period(alt, 2025, 10, 9)),
            "using_2026_months_after_Feb": comparison(a, period(d | {202609: flows}, 2025, 10, 9)),
        },
        "max_deficit_since": {str(m): peak(d, 2025, m) for m in (1, 3, 4, 9)},
        "launch": start(d, 2025),
        "month_end_columns": "March 10 through month end, min and max of US, total, US plus Brazil",
        "month_end": launch_path(d),
        "monitor_Sep_end": launch_path(ui)["09"],
        "launch_monitor_only": start(ui, 2025),
        "2018": earlier(folder),
    }
