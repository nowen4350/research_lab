"""Recompute key denominators and identities independently of the projection and scoring paths."""

import re
from collections import Counter, defaultdict
from decimal import Decimal
from math import log, sqrt
from zipfile import ZipFile

from pypdf import PdfReader
from retaliation_data import BUYERS, CA, CN, TRADE
from retaliation_inputs import LOCAL, TARIFF
from tariff_inputs import bridge, geography
from trade_signal_data import US


def thousand(raw, status, field):
    out = 1000 * Decimal(raw.strip().decode())
    nearest = round(out)
    diff = abs(out - nearest)
    if diff > Decimal("0.00001"):
        raise ValueError("Non-integer base")
    if diff:
        status[field] += 1
        status["max_error"] = max(status["max_error"], diff)
    return nearest


def raw_panel(archive, year):
    """Streaming CSV filter, no DuckDB, no projected data or receipts."""
    routes = {i: {} for i in BUYERS}
    outside = {i: defaultdict(Counter) for i in BUYERS}
    sales = defaultdict(Counter)
    status = Counter()
    n = 0
    with archive.open(f"BACI_HS17_Y{year}_V202501.csv") as f:
        if f.readline().strip() != b"t,i,j,k,v,q":
            raise ValueError("Header changed")
        for row in f:
            if b",842," not in row and b",156," not in row and b",124," not in row:
                continue
            t, i, j, k, v, q = row.strip().split(b",")
            i, j = int(i), int(j)
            if i != US and j not in routes:
                continue
            if int(t) != year:
                raise ValueError("Incorrect year")
            n += 1
            k = k.decode()
            b = thousand(v, status, "usd")
            u = None if q.strip() in {b"", b"NA"} else thousand(q, status, "kg") or None
            if i == US:
                if j in routes:
                    if k in routes[j]:
                        raise ValueError("Duplicate US sale")
                    routes[j][k] = (b, u)
                rec = sales[k]
            else:
                rec = outside[j][k]
            rec["n"] += 1
            rec["usd"] += b
            rec["kg"] += u or 0
            if u is None:
                rec["unknown"] += b
    status["max_error"] = str(status["max_error"])
    return routes, outside, sales, n, dict(status)


def exposure_check(root, records):
    findings = {}
    with ZipFile(root / LOCAL / TRADE) as archive:
        base, _, _, n, fractions = raw_panel(archive, 2017)
        mapping = bridge(root / TARIFF)
        geo, _ = geography(root / TARIFF)
        initial = {k for k in base[CN] if mapping.get(k) in geo}
        if len(initial) != 3836:
            raise ValueError("First-year sales")
        findings.update(routes_2017=n, original=len(initial), fractional_2017=fractions)
        routes, outside, sales, n, fractions = raw_panel(archive, 2023)
        findings["routes_2023"] = n
        findings["fractional_2023"] = fractions
    for buyer in BUYERS:
        rows = records["2023"]["predictions"][str(buyer)]
        count = 0
        if len(rows) != 5066:
            raise ValueError("Stable roster")
        for r in rows:
            k = r["hs"]
            if r["original"] != (k in initial) or ("usd" in r) != (k in routes[buyer]):
                raise ValueError("Universe mismatch")
            if k not in routes[buyer]:
                continue
            value, mass = routes[buyer][k]
            a = outside[buyer][k]
            t = sales[k]
            market = value / (value + a["usd"])
            buyer_part = value / t["usd"]
            route = buyer_part
            if mass and not t["unknown"]:
                route = (route + mass / t["kg"]) / 2
            vulnerability = (sqrt(route) + min(1, log(1 + value / 1000) / log(100001))) / 2
            if (value, mass, a["kg"], a["n"], a["unknown"]) != tuple(
                r[k] for k in ("usd", "us_kg", "other_kg", "n", "unknown")
            ):
                raise ValueError("Route discrepancy")
            if (
                max(
                    abs(r[k] - v)
                    for k, v in (("s", market), ("t", buyer_part), ("v", vulnerability))
                )
                > 1e-11
            ):
                raise ValueError("Denominator discrepancy")
            count += 1
        if count < 3000:
            raise ValueError("Coverage collapsed")
        findings[str(buyer)] = count
    return findings


def lists(folder, rates, maps):
    result = {}
    for name, group in rates.items():
        all_codes = [
            k
            for page in PdfReader(folder / (name + ".pdf")).pages
            for k in re.findall(r"\d{8}", page.extract_text())
        ]
        if sorted(all_codes) != sorted(group):
            raise ValueError("Annex count discrepancy")
        result[name] = len(all_codes)
    raw = (folder / "canada-order-feb.html").read_text("latin1")
    previous = Counter(
        k.replace(".", "")[:6] for k in re.findall(r"<li>(\d{4}\.\d\d\.\d\d)</li>", raw)
    )
    first = Counter({k: v["listed"] for k, v in maps["canada"].items() if v["listed"]})
    if not first or previous != first:
        raise ValueError("Earlier and later orders differ")
    return {**result, "canada": sum(first.values())}


def annual_check(data, assignments, annual):
    """Independently use the World mass test, without computing a net gain variable."""
    out = Counter()
    for name, positions in assignments.items():
        buyer = CA if name.startswith("ca") else CN
        for period, first in (("test", 2024), ("earlier", 2023)):
            summary = Counter()
            for pair in positions:
                obs = []
                for k in pair:
                    rows = [data.get((buyer, y, k, j)) for y in (first, first + 1) for j in (US, 0)]
                    if any(not r or not r["netWgt"] for r in rows):
                        break
                    u, w, t, z = (Decimal(r["netWgt"]) for r in rows)
                    if u < 10000 or rows[0]["primaryValue"] < 100_000 or max(u - w, t - z) > 1:
                        break
                    loss = 10 * t <= 7 * u
                    obs.append((loss, loss and max(t, z) >= max(u, w)))
                if len(obs) != 2:
                    continue
                summary["complete"] += 1
                for i, (a, b) in enumerate(obs):
                    summary[i, "loss"] += int(a)
                    summary[i, "full"] += int(b)
            check = annual[name][period]
            if summary["complete"] != check["complete"] or any(
                check[label][key] != summary[i, key]
                for i, label in enumerate(("target", "control"))
                for key in ("loss", "full")
            ):
                raise ValueError("Annual outcome discrepancy")
            out["intervals"] += 1
            out["pairs_checked"] += len(positions)
            out["complete"] += summary["complete"]
    if not out["complete"]:
        raise ValueError("Nothing to compare")
    return dict(out)


def diagnostics(root, records, maps, rates, data, pairs, flows):
    return {
        "exposure": exposure_check(root, records),
        "notices": lists(root / LOCAL, rates, maps),
        "outcomes": annual_check(data, pairs, flows["annual"]),
    }


def september(folder):
    """Check how the original chapter screen differs from the eventual legal partition."""
    second = (folder / "ca-second.html").read_text("latin1")
    repeal = (folder / "canada-repeal.html").read_text("latin1")

    def groups(body):
        return [
            set(re.findall(r"<li>\s*(\d{4}\.\d\d\.\d\d)\s*</li>", group))
            for group in re.split(r"<h3>SCHEDULE&nbsp;\d+</h3>", body)[1:]
        ]

    other, steel, special = groups(second)
    # Each amendment names both the amending Schedule and the one it replaces.
    _, _, _, retained, _, _ = groups(repeal)
    if not (
        "9 Schedule&nbsp;1 to the Order is replaced by the Schedule&nbsp;1" in repeal
        and "all of the non-steel and non-aluminum goods" in repeal
        and (len(other), len(steel), len(special), len(retained)) == (274, 265, 14, 29)
        and {k[:2] for k in steel} == {"72", "73"}
        and {k[:2] for k in retained} == {"76"}
        and retained < other
        and not other & steel
    ):
        raise ValueError("Unexpected September amendment")
    removed = other - retained
    missed = {k for k in removed if k[:2] in {"72", "73", "76"}}
    if len(missed) != 5 or any(k[:2] != "73" for k in missed):
        raise ValueError("Changed scope of non-core goods")
    return len(removed), len(missed)
