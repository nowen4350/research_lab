"""Post-score audit of all five US window/wall AC lines. Keep the time and origin axes."""

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from zipfile import ZipFile

from research.reallocation.trade_tape import CHINA, member, tables

PERIODS = ("2404", "2407", "2504", "2506", "2507", "2604", "2606", "2607")
# Public Census country groupings. Other is the remainder, including any special codes.
GROUPS = {
    "china": CHINA,
    "indonesia": b"5600",
    "mexico": b"2010",
    "thailand": b"5490",
    "vietnam": b"5520",
}
COLUMNS = ("GEN_QY1_YR", "GEN_QY1_MO", "CON_QY1_YR", "CON_QY1_MO")


def air_tape(root, period):
    with ZipFile(root / f"IMDB{period}.ZIP") as z:
        names = {
            r[:4]: r[11:].strip().lower() for r in z.read(member(z, "COUNTRY.TXT")).splitlines()
        }
        if any(names[code] != key.encode() for key, code in GROUPS.items()):
            raise ValueError("Check country legend")
        expected, legend = {}, {}
        f, table, _ = tables(z, "IMP_COMM")
        with z.open(table) as source:
            for row in source:
                if row.startswith(b"841510"):
                    code = row[f["COMMODITY"]]
                    if row[f["UNIT_QY1"]].strip() != b"NO" or code in expected:
                        raise ValueError("Check AC unit or split")
                    legend[code] = row[f["COMM_DESC"]].strip()
                    expected[code] = tuple(int(row[f[k]]) for k in COLUMNS)
        f, table, width = tables(z, "IMP_DETL")
        if f["COMMODITY"] != slice(0, 10) or len(expected) != 5:
            raise ValueError("Check AC codes")
        data = [Counter() for _ in COLUMNS]
        with z.open(table) as source:
            for row in source:
                if not row.startswith(b"841510"):
                    continue
                key = (row[:10], row[f["CTY_CODE"]])
                stamp = row[f["YEAR"]] + row[f["MONTH"]]
                if (
                    len(row) != width + 2
                    or stamp != ("20" + period).encode()
                    or key[0] not in expected
                ):
                    raise ValueError("Check AC detail")
                for col, counts in zip(COLUMNS, data, strict=True):
                    counts[key] += int(row[f[col]])
        for code, totals in expected.items():
            if any(by_code(t)[code] != n for t, n in zip(data, totals, strict=True)):
                raise ValueError("AC totals did not reconcile")
    return legend, data


def by_code(counts):
    out = Counter()
    for (code, _), units in counts.items():
        out[code] += units
    return out


def origins(counts):
    groups = {k: sum(n for (_, c), n in counts.items() if c == v) for k, v in GROUPS.items()}
    groups["other"] = counts.total() - sum(groups.values())
    return {"total": counts.total(), **groups}


def carry(early, july):
    # Counter subtraction keeps only positive entries. Surpluses cannot cover another code.
    return min(early.total(), july.total()), (early & july).total()


def reserve(rows):
    """Rows contain alternating 2025 target and 2026 cumulative receipts at three dates."""
    return max([0] + [sum(r[i] - r[i + 1] for r in rows) for i in (0, 2, 4)])


def certificates(tapes, codes):
    keys = sorted(codes)
    if [k[-4:] for k in keys] != [b"3040", b"3060", b"3080", b"6000", b"9000"]:
        raise ValueError("Check five tariff suffixes")
    stamps = ("2504", "2604", "2506", "2606", "2507", "2607")
    dates = [by_code(tapes[s][0]) for s in stamps]
    rows = [[d[k] for d in dates] for k in keys]
    for row in rows:
        if not (row[0] <= row[2] <= row[4] and row[1] <= row[3] <= row[5]):
            raise ValueError("Negative arrivals")
    per_code = [reserve([r]) for r in rows]
    return {
        "cumulative": rows,
        "per_code": per_code,
        "stock": [
            reserve(rows),
            reserve(rows[:3]) + sum(per_code[3:]),
            sum(per_code),
        ],
        "july_only_deadline": sum(max(0, r[4] - r[5]) for r in rows),
    }


def audit(root, lists, events):
    with ProcessPoolExecutor(max_workers=2) as pool:
        records = dict(
            zip(PERIODS, pool.map(air_tape, [root] * len(PERIODS), PERIODS), strict=True)
        )
    codes = records["2507"][0]
    if any(legend != codes for legend, _ in records.values()):
        raise ValueError("Changed AC descriptions")
    tapes = {m: t for m, (_, t) in records.items()}
    report = {}
    for y in ("24", "25", "26"):
        april, july = tapes[y + "04"], tapes[y + "07"]
        report[y] = {
            "jan_apr": origins(april[0]),
            "jan_jun_inferred": origins_june(july),
            "jul": origins(july[1]),
            "jan_jul": origins(july[0]),
            "consumption_jan_jul": july[2].total(),
            "consumption_jul": july[3].total(),
        }
        if y != "24":
            june = tapes[y + "06"]
            report[y]["jan_jun_direct"] = origins(june[0])
            revisions = []
            for idx in (0, 2):
                residual = july[idx].copy()
                residual.subtract(june[idx])
                residual.subtract(july[idx + 1])
                revisions.append(sum(map(abs, residual.values())))
            report[y]["june_absolute_revisions"] = revisions

    past = by_code(tapes["2506"][0])
    now = by_code(tapes["2606"][0])
    first, last = (by_code(tapes[period][1]) for period in ("2507", "2607"))
    surplus, deficit = now - past, first - last
    pooled, matched = carry(surplus, deficit)
    group = {k.decode() for k in codes}
    picks = {name: set(keys[: len(keys) // 10]) & group for name, keys in lists.items()}
    return {
        "years": report,
        "capacity": certificates(tapes, codes),
        "early_gains": surplus.total(),
        "early_declines": (past - now).total(),
        "july_gross_loss": deficit.total(),
        "july_gains": (last - first).total(),
        "pooled_gross_cover": pooled,
        "same_code_cover": matched,
        "declines": len(group & events),
        "checks": {k: [len(v), len(v & events)] for k, v in picks.items()},
    }


def origins_june(july):
    first_six = july[0].copy()
    first_six.subtract(july[1])
    return origins(first_six)
