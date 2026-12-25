"""Quarterly tests and independent bridges from gross LNG to observed gas consumption."""

import csv
import gzip
import json
from collections import Counter
from decimal import Decimal

from predictions import Window, compare, decide

EU = frozenset(
    [
        "AT",
        "BE",
        "BG",
        "HR",
        "CY",
        "CZ",
        "DK",
        "EE",
        "FI",
        "FR",
        "DE",
        "EL",
        "HU",
        "IE",
        "IT",
        "LV",
        "LT",
        "LU",
        "MT",
        "NL",
        "PL",
        "PT",
        "RO",
        "SK",
        "SI",
        "ES",
        "SE",
    ]
)
GAS_SERIES = {
    "ti": "siec,partner",
    "te": "siec,partner",
    "cb": "nrg_bal,siec",
    "stk": "stk_flow,siec",
}
QUARTERS = {"early": (4, 5, 6), "late": (8, 9, 10), "combined": tuple(range(4, 11))}
EQUIPMENT = "841510"
COMPRESSOR = "841430"
START = 2022


def tseq(value):
    """Publication unit is TJ, retained here as integer GJ."""
    v, *flags = value.strip().split()
    if v == ":":
        return None, " ".join(flags)
    n = Decimal(v) * 1000
    if n != int(n):
        raise ValueError("Finer than GJ")
    return int(n), " ".join(flags)


def gas_table(path, table):
    result = {}
    with gzip.open(path, "rt", encoding="utf-8-sig") as f:
        rows = csv.reader(f, delimiter="\t")
        keys, *periods = next(rows)
        if keys != "freq," + GAS_SERIES[table] + r",unit,geo\TIME_PERIOD":
            raise ValueError(keys)
        periods = [k.strip() for k in periods]
        if len(set(periods)) != len(periods):
            raise ValueError("Duplicate periods")
        for key, *values in rows:
            if not key.endswith(",TJ_GCV,EU27_2020"):
                continue
            freq, a, b, _, _ = key.split(",")
            if (a, b) in result or freq != "M":
                raise ValueError("Series collision or wrong frequency")
            result[a, b] = {
                k: tseq(v) for k, v in zip(periods, values, strict=True) if k[:4] >= "2013"
            }
    return result


def total(series, keys):
    if series is None or any(series.get(k, (None, ""))[0] is None for k in keys):
        return None
    return sum(series[k][0] for k in keys)


def months(year, which):
    return [f"{year}-{m:02d}" for m in which]


def checked_window(a, b):
    return None if a is None or b is None else Window(a, b)


def imports(table, year, which, product="G3200", src="QA"):
    keys = months(year, which)
    return checked_window(
        total(table.get((product, "TOTAL")), keys), total(table.get((product, src)), keys)
    )


def gas_change(table, year, which):
    return compare(imports(table, year - 1, which), imports(table, year, which))


def gas_supply(data, year, which):
    t = data["ti"]
    keys = months(year, which)

    def trade(kind, p, country):
        return total(data[kind][p, country], keys)

    def balance(code):
        return total(data["cb"][code, "G3000"], keys)

    def stock(kind):
        return total(data["stk"][kind, "G3000"], keys)

    components = {
        k: balance(k)
        for k in (
            "IPRD",
            "TOS",
            "IMP",
            "EXP",
            "INTMARB",
            "STK_CHG_MG",
            "STK_CHG_CG",
            "IC_CAL_MG",
            "STATDIFF",
            "IC_OBS",
            "FC_IND",
            "TI_EHG_MAP",
        )
    }
    if any(v is None for v in components.values()):
        raise ValueError("Incomplete gas balance")
    components["net_imports"] = components["IMP"] - components["EXP"]
    components["balance_residual"] = (
        components["IPRD"]
        + components["TOS"]
        + components["net_imports"]
        - components["INTMARB"]
        - components["STK_CHG_MG"]
        - components["STK_CHG_CG"]
        - components["IC_CAL_MG"]
    )
    components["observed_residual"] = (
        components["IC_CAL_MG"] - components["STATDIFF"] - components["IC_OBS"]
    )
    components["stock_residual"] = (
        stock("STKCL_NAT") - stock("STKOP_NAT") - components["STK_CHG_MG"]
    )
    components["close"] = total(data["stk"]["STKCL_NAT", "G3000"], keys[-1:])
    components["open"] = total(data["stk"]["STKOP_NAT", "G3000"], keys[:1])
    components["breaks"] = components["close"] - components["open"] - components["STK_CHG_MG"]
    for product in ("G3200", "G3000"):
        all_legs = {p: trade("ti", s, p) for s, p in t if s == product and p != "TOTAL"}
        gross = trade("ti", product, "TOTAL")
        components[product] = gross
        components[product + "_exports"] = trade("te", product, "TOTAL")
        components[product + "_unassigned"] = gross - sum(
            x for x in all_legs.values() if x is not None
        )
        components[product + "_n_missing"] = sum(x is None for x in all_legs.values())
        components[product + "_EU"] = sum(
            v for k, v in all_legs.items() if k in EU and v is not None
        )
        for k in ("QA", "US", "RU", "NO", "DZ", "NSP", "AE", "NG"):
            components[product + "_" + k] = all_legs[k]
    return components


def gas(root):
    data = {k: gas_table(root / f"gas-{k}.tsv.gz", k) for k in GAS_SERIES}
    t = data["ti"]
    obs = {k: gas_change(t, 2026, which) for k, which in QUARTERS.items()}
    bridges = {}
    for label, which in QUARTERS.items():
        yr = {y: gas_supply(data, y, which) for y in (2025, 2026)}
        difference = {
            k: yr[2026][k] - v if v is not None and yr[2026][k] is not None else None
            for k, v in yr[2025].items()
        }
        bridges[label] = {"2025": yr[2025], "2026": yr[2026], "change": difference}
    flag = Counter()
    for partner in ("QA", "TOTAL"):
        for y in (2025, 2026):
            for period in months(y, (4, 5, 6, 8, 9, 10)):
                flag[t["G3200", partner][period][1] or "unflagged"] += 1
    return {
        "unit": "GJ gross calorific value",
        "flags_in_decisions": dict(flag),
        "windows": obs,
        "monthly": {str(i): gas_change(t, 2026, [i]) for i in range(1, 11)},
        "same_windows": {
            str(y): [gas_change(t, y, QUARTERS[k]) for k in ("early", "late")]
            for y in range(2017, 2026)
        },
        "gas_balance": bridges,
    }


def read_month(path, period):
    doc = json.loads(path.read_bytes(), parse_float=Decimal)
    rows = doc["data"]
    if doc["count"] != len(rows) or len(rows) >= 500:
        raise ValueError("Record count")
    found = {}
    checks = {
        "freqCode": "M",
        "typeCode": "C",
        "reporterCode": 842,
        "partner2Code": 0,
        "flowCode": "M",
        "period": period,
        "customsCode": "C00",
        "motCode": 0,
        "mosCode": "0",
        "classificationCode": "H6",
    }
    for r in rows:
        key = r["cmdCode"], r["partnerCode"]
        if key[0] not in {EQUIPMENT, COMPRESSOR} or key[1] not in {0, 156, 764}:
            raise ValueError(key)
        v = r["qty"]
        valid = all(r[k] == check for k, check in checks.items())
        if (
            key in found
            or not valid
            or r["qtyUnitCode"] != 5
            or r["isQtyEstimated"] is not False
            or v is None
            or v < 0
            or v != int(v)
        ):
            found[key] = None
        else:
            found[key] = int(v)
    return found


def equipment_series(root):
    rows = {f.stem[2:]: read_month(f, f.stem[2:]) for f in sorted(root.glob("ac??????.json"))}

    def get(code, year, which, partner):
        values = [rows.get(f"{year}{m:02d}", {}).get((code, partner)) for m in which]
        return sum(values) if None not in values else None

    def window(code, year, which):
        return checked_window(get(code, year, which, 0), get(code, year, which, 156))

    def comparison(code, year, which):
        result = compare(window(code, year - 1, which), window(code, year, which))
        if result:
            th0, th1 = (get(code, y, which, 764) for y in (year - 1, year))
            result["thai_change"] = th1 - th0 if th0 is not None and th1 is not None else None
        return result

    return {
        "months": len(rows),
        "may_july": {
            str(y): {c: comparison(c, y, (5, 6, 7)) for c in (EQUIPMENT, COMPRESSOR)}
            for y in range(START + 1, 2027)
        },
        "monthly": {
            c: {k: [r.get((c, p)) for p in (0, 156, 764)] for k, r in rows.items()}
            for c in (EQUIPMENT, COMPRESSOR)
        },
    }


def run(root):
    e, g = equipment_series(root), gas(root)
    ac = e["may_july"]["2025"]
    return {
        "decisions": decide(
            ac[EQUIPMENT], ac[COMPRESSOR], g["windows"]["early"], g["windows"]["late"]
        ),
        "gas": g,
        "goods": e,
    }
