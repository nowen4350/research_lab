"""Country continuity and independent scope checks of the European gas numbers."""

import csv
import gzip
import re

from disruption import EU, QUARTERS, months, tseq
from pypdf import PdfReader

MAIN = "EU27_2020"
KEYS = {
    "ti": {"G3200,TOTAL": "lng", "G3200,QA": "qatar", "G3000,TOTAL": "all"},
    "cb": {
        "IC_OBS,G3000": "deliveries",
        "IMP,G3000": "imports",
        "EXP,G3000": "exports",
        "STK_CHG_MG,G3000": "injection",
    },
    "stk": {"STKOP_NAT,G3000": "start", "STKCL_NAT,G3000": "end"},
}
AUG = "2026-08"


def spanish(path):
    """CORES printed pages 36 & 41. The Spanish thousands separator is a dot."""
    pdf = PdfReader(path)

    def lines(n):
        return [
            " ".join(row.split())
            for row in pdf.pages[n - 1].extract_text(extraction_mode="layout").splitlines()
            if row.strip()
        ]

    sheet = lines(42)

    def extract(label, num=0):
        matches = [s for s in sheet if s.startswith(label)]
        if len(matches) != 1:
            raise ValueError(f"Ambiguous Spanish balance: {label}")
        fields = re.findall(r"-?[0-9.]+", matches[0])
        return int(fields[num].replace(".", ""))

    inp = extract("Entradas de gas natural")
    out = extract("Entradas de gas natural", 1)
    supply = extract("Importaciones GNL ")
    piped = extract("Importaciones GN ")
    gas = extract("Importaciones GNL ", 1)
    stock = -extract("Variación de existencias ")
    errors = extract("Pérdidas y diferencias estadísticas ")
    residue = inp - stock - out - gas - errors
    if abs(residue) > 1 or (path.name == "es-aug.pdf" and residue):
        raise ValueError(f"Gas balance failed in {path.name}: {residue} GWh")
    if path.name == "es-aug.pdf":
        partners = lines(37)
        if not any(x.startswith("Qatar - ") for x in partners):
            raise ValueError("Check August origins")
    return {
        k: 3600 * x
        for k, x in {
            "lng": supply,
            "imports": supply + piped,
            "exports": out,
            "deliveries": gas,
            "injection": stock,
            "production": inp - supply - piped,
            "other": errors,
            "rounding": residue,
        }.items()
    }


def members(root):
    rows = {}
    for name, keys in KEYS.items():
        with gzip.open(root / f"gas-{name}.tsv.gz", "rt", encoding="utf-8-sig") as stream:
            table = csv.reader(stream, delimiter="\t")
            _, *times = next(table)
            times = [x.strip() for x in times]
            for index, *cells in table:
                _, a, b, u, geo = index.split(",")
                code = keys.get(a + "," + b)
                if code is None or u != "TJ_GCV" or geo not in EU | {MAIN}:
                    continue
                for t, cell in zip(times, cells, strict=True):
                    if "2025-01" <= t <= "2026-10":
                        key = (geo, t, code)
                        if key in rows:
                            raise ValueError(key)
                        rows[key] = tseq(cell)
    return rows


def run(root, gas):
    raw = members(root)

    def get(country, time, k):
        return raw.get((country, time, k), (None, ""))[0]

    def add(countries, times, k):
        selected = [get(c, t, k) for c in countries for t in times]
        return None if None in selected else sum(selected)

    names = {AUG: "es-aug", "2025-08": "es-aug25", "2026-09": "es-sep"}
    independent = {t: spanish(root / f"{name}.pdf") for t, name in names.items()}
    es = independent[AUG]
    system = PdfReader(root / "es-aug-system.pdf")
    if "Demanda Mercado nacional 25.086" not in " ".join(system.pages[2].extract_text().split()):
        raise ValueError("Check August demand with the system operator")
    pairs = {}
    for t, x in independent.items():
        pairs[t] = {
            k: get("ES", t, k) - x[k]
            for k in ("lng", "imports", "exports", "deliveries", "injection")
        }
    nearby_break = get("ES", "2026-09", "start") - get("ES", "2026-07", "end")
    audit = {}
    timeline = months(2025, range(1, 13)) + months(2026, range(1, 11))
    for key in ("deliveries", "imports", "lng", "all"):
        missing = []
        lone_zero = []
        resid = []
        for c in sorted(EU):
            v = [get(c, t, key) for t in timeline]
            if v.count(0) == 1 and None not in v:
                lone_zero.append(c + "_" + timeline[v.index(0)])
            missing.extend([c + "_" + t for t in timeline if get(c, t, key) is None])
        for t in timeline:
            if (s := add(EU, [t], key)) is not None:
                resid.append(get(MAIN, t, key) - s)
        audit[key] = {
            "single_zeros": lone_zero,
            "missing": missing,
            "sums": len(resid),
            "max_abs_gj": max(map(abs, resid)) if resid else None,
        }
    patch = {}
    for label, period in QUARTERS.items():
        w = gas["windows"][label]
        b = gas["gas_balance"][label]["change"]
        hit = int(8 in period)
        relief = hit * es["lng"]
        paired = {}
        for key in ("lng", "deliveries"):
            a, z = (add(EU - {"ES", "BG"}, months(y, period), key) for y in (2025, 2026))
            paired[key] = {"base": a, "after": z, "pct": round(100 * z / a, 4)}
        patch[label] = {
            "published_pct": round(100 * w["after"] / w["base"], 4),
            "lng_with_es_pct": round(100 * (w["after"] + relief) / w["base"], 4),
            "lng_with_es_gj": w["after"] + relief,
            "other_change_gj": w["other_change"] + relief,
            "net_import_change_gj": b["net_imports"] + hit * (es["imports"] - es["exports"]),
            "stock_change_gj": b["STK_CHG_MG"] + hit * es["injection"],
            "deliveries_change_gj": b["IC_OBS"] + hit * es["deliveries"],
            "matched_ex_es_bg": paired,
        }
    bg = get("BG", "2025-10", "imports")
    early, late = gas["windows"]["early"], gas["windows"]["late"]
    advanced = late["after"] + es["lng"]
    return {
        "lagged_reporting_gj": {
            "minimum_added_to_improve": early["after"] * late["base"] // early["base"]
            + 1
            - late["after"],
            "minimum_added_to_reach_95": -(-19 * late["base"] // 20) - late["after"],
            "maximum_unreported_2025_lng_for_improvement_with_es": (advanced * early["base"] - 1)
            // early["after"]
            - late["base"],
        },
        "unit": "GJ, percentages where indicated",
        "spanish_balance": independent,
        "spanish_eurostat_minus_cores": pairs,
        "spanish_system_operator_demand": 25086 * 3600,
        "spanish_august_zero_keys": sorted(
            k for part in KEYS.values() for k in part.values() if get("ES", AUG, k) == 0
        ),
        "spanish_stock_gap": nearby_break,
        "spanish_stock_gap_minus_cores": nearby_break - es["injection"],
        "bulgaria_oct_2025_all_trade": get("BG", "2025-10", "all"),
        "bulgaria_oct_2025_balance_imports": bg,
        "late_floor_pct_if_all_bg_lng": round(
            100 * (late["after"] + es["lng"]) / (late["base"] + bg), 4
        ),
        "member_audit": audit,
        "scenarios": patch,
    }
