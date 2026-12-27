"""Track a changing intermediate separately from imported finished modules."""

from collections import defaultdict
from zipfile import ZipFile

from research.advantage.pv import CODES
from research.reallocation.trade_tape import CHINA, member, tables

KENYA = b"7790"
CSPV = b"8541420010"
OTHER = b"8541420080"
MODULE = b"8541430010"
FIELDS = tuple(
    f"{flow}_QY{measure}_{period}"
    for period in ("MO", "YR")
    for flow in ("GEN", "CON")
    for measure in ("1", "2")
)


def slices(fields):
    return [fields[k] for k in FIELDS]


def read_solar(path, period):
    expected = period.encode()
    with ZipFile(path) as z:
        names = {r[:4]: r[11:].strip() for r in z.read(member(z, "COUNTRY.TXT")).splitlines()}
        if names[KENYA] != b"KENYA" or names[CHINA] != b"CHINA":
            raise ValueError("Check reported territory")
        summary, t, width = tables(z, "IMP_COMM")
        targets = {}
        with z.open(t) as f:
            for line in f:
                c = line[summary["COMMODITY"]]
                if not c.startswith((b"854142", b"854143")):
                    continue
                if (
                    len(line) != width + 2
                    or c in targets
                    or line[summary["YEAR"]] + line[summary["MONTH"]] != expected
                    or line[summary["UNIT_QY1"]].strip() != b"NO"
                    or line[summary["UNIT_QY2"]].strip() != b"W"
                ):
                    raise ValueError("Solar unit, month or coverage")
                targets[c] = [int(line[i]) for i in slices(summary)]
        if set(targets) != CODES:
            raise ValueError("Revisit solar codes")
        m, t, length = tables(z, "IMP_DETL")
        if m["COMMODITY"] != slice(0, 10):
            raise ValueError("First field changed")
        totals = {code: defaultdict(lambda: [0] * len(FIELDS)) for code in CODES}
        seen = 0
        with z.open(t) as f:
            for line in f:
                if not line.startswith((b"854142", b"854143")):
                    continue
                code = line[:10]
                country = line[m["CTY_CODE"]]
                if (
                    code not in CODES
                    or country not in names
                    or len(line) != length + 2
                    or line[m["YEAR"]] + line[m["MONTH"]] != expected
                ):
                    raise ValueError("Unexpected solar entry")
                for i, at in enumerate(slices(m)):
                    totals[code][country][i] += int(line[at])
                seen += 1
        for c in CODES:
            if [sum(col) for col in zip(*totals[c].values(), strict=True)] != targets[c]:
                raise ValueError("Reconcile solar quantities to commodity table")
    return totals, seen


def report(totals, k):
    def count(code, country=None, col=1):
        rows = totals[code]
        if country is None:
            return sum(data[k + col] for data in rows.values())
        return rows.get(country, [0] * len(FIELDS))[k + col]

    return {
        "cspv_w": count(CSPV),
        "cspv_entry_w": count(CSPV, col=3),
        "cspv_no": count(CSPV, col=0),
        "china_w": count(CSPV, CHINA),
        "china_entry_w": count(CSPV, CHINA, 3),
        "kenya_w": count(CSPV, KENYA),
        "kenya_entry_w": count(CSPV, KENYA, 3),
        "kenya_no": count(CSPV, KENYA, 0),
        "kenya_other_cell_w": count(OTHER, KENYA),
        "kenya_finished_w": count(MODULE, KENYA),
    }


def link(panel):
    """The early balance only uses raw cells. A monthly total and a YTD
    difference disagree if previous records are revised between releases."""
    rows = [panel[m]["month"] for m in range(1, 11)]
    ytd = panel[10]["ytd"]
    diff = {k: ytd[k] - sum(r[k] for r in rows) for k in ytd}
    max_rev = {
        k: max(abs(panel[m]["ytd"][k] - sum(r[k] for r in rows[:m])) for m in range(1, 11))
        for k in ytd
    }
    if not ytd["cspv_w"] > 0 or not 0 <= ytd["kenya_w"] <= ytd["cspv_w"] - ytd["china_w"]:
        raise ValueError("Invalid origin amounts")
    return {
        "october_minus_months_w_or_no": diff,
        "max_running_revision": max_rev,
        "reported_pct": {
            name: round(100 * ytd[name] / ytd["cspv_w"], 6) for name in ("china_w", "kenya_w")
        },
        "kenya_entry_pct": round(100 * ytd["kenya_entry_w"] / ytd["cspv_entry_w"], 6),
    }


def routes(root):
    panel = {}
    seen = 0
    for m in range(1, 11):
        p = f"2026{m:02}"
        data, n = read_solar(root / "stop180/raw" / f"IMDB{p[2:]}.ZIP", p)
        seen += n
        panel[m] = {"month": report(data, 0), "ytd": report(data, 4)}
    previous, n = read_solar(root / "reallocation/v1/IMDB2512.ZIP", "202512")
    return {
        "2025": report(previous, 4),
        "monthly_2026": [p["month"] for p in panel.values()],
        "jan_oct_2026": panel[10]["ytd"],
        "rows": seen + n,
        **link(panel),
    }


def dispatch(path, rate, stock):
    """Expiring daily production slots. No post-shortage catch-up."""
    missed = 0
    for receipts in path:
        stock += receipts
        served = min(stock, rate)
        stock -= served
        missed += rate - served
    return missed


def path_loss(months, pace, local, stock, affected, field):
    """Matched May 1 through October 27. Uniform deliveries within each month.
    Keep any existing deficit out of the incremental attribution."""
    from calendar import monthrange

    normal = []
    restricted = []
    for m, row in enumerate(months[4:], 5):
        days = monthrange(2026, m)[1]
        total = row["cspv" + field]
        removed = 0 if affected is None else row["china" + field] + affected * row["kenya" + field]
        if not 0 <= removed <= total:
            raise ValueError("Overlapping or invalid import masses")
        normal.extend([local + total / days] * days)
        restricted.extend([local + (total - removed) / days] * days)
    if len(normal) != 184:
        raise ValueError("Missing historical dates")
    base = dispatch(normal[:180], pace, stock)
    lost = dispatch(restricted[:180], pace, stock)
    if lost + 1e-4 < base:
        raise ArithmeticError("Restricted flow increased completions")
    return base, lost - base


def route_test(data, panel):
    """Only two specified origins vary in this diagnostic. This is not
    additional to a global wafer cap, which already includes those routes."""
    results = {}
    for name, rate in [
        ("year", panel["modules_kw"] * 1000 / 365),
        ("spring", panel["q1_kw"] * 1000 / 90),
    ]:
        for use, field in [("general", "_w"), ("consumption", "_entry_w")]:
            for source, local in [("capacity", panel["cell_capacity_gw"] * 1e9 / 365), ("none", 0)]:
                for stock_name, stock in [("empty", 0), ("march", panel["march_kw"] * 1000)]:
                    values = [
                        path_loss(data["monthly_2026"], rate, local, stock, p, field)
                        for p in (0, 0.5, 1)
                    ]
                    results["_".join([name, use, source, stock_name])] = {
                        "no_stop_deficit_gw": round(values[0][0] / 1e9, 6),
                        "extra_loss_gw": [round(d / 1e9, 6) for _, d in values],
                        "extra_pct_of_target": [
                            round(d / (180 * rate) * 100, 5) for _, d in values
                        ],
                    }
    return results
