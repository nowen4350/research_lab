"""Pre-2025 inputs only. Rebuild two decision-date information sets before opening the lists."""

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from retaliation_data import (
    BUYERS,
    CN,
    EARLY,
    HERE,
    PRIVATE,
    SEAL,
    TRADE,
    digest,
    panel,
    sha,
    write,
)
from retaliation_inputs import LOCAL, classify, history, stable, verify
from trade_signal_events import event, exposed
from trade_signal_prior import band, summarize, tabulate

LOCKED = (
    "retaliation-protocol.md",
    "retaliation-comparisons.md",
    "retaliation-inputs.json",
    "retaliation_inputs.py",
    "retaliation_data.py",
    "retaliation_predict.py",
    "tariff_inputs.py",
    "target-inputs.json",
    "trade_signal_data.py",
    "trade_signal_events.py",
    "trade_signal_fit.py",
    "trade_signal_prior.py",
)
CONTROL = (
    "constant",
    "bill",
    "seller",
    "outside",
    "origins",
    "exposure",
    "repeat",
    "industry",
    "end",
    "control",
    "vulnerable",
    "static",
    "linear",
)
GAME = ("game", "no_reward", "cheap", "expensive", "relief")
SINGLE = ("risk", "cover", "risk_only", "cover_only", "band", "band_only", "actual")
PHYSICAL = ("tonnes", *SINGLE, "supply", "reverse", "local_cover", "easier")
RELEASES = {2023: TRADE, 2022: EARLY}


def logit(p):
    """Finite limit at a rounded endpoint of the frozen 1e-8 grid."""
    if not 0 <= p <= 1:
        raise ValueError("Outside probability range")
    p = min(1 - 5e-9, max(5e-9, p))
    return math.log(p / (1 - p))


def continuation(v, net, ceiling=1, reward=2.5):
    """Uniform concession cost after an immediate countertariff. Also works for a basket."""
    if not 0 <= v <= 1 or not ceiling > 0:
        raise ValueError("Invalid vulnerability or concession cost")
    q = min(1.0, 0.4 * v / ceiling)
    return net * (1 - 0.4 * q) + reward * q


def exposure(m, older, all_us):
    """Use market and exporter shares with full value denominators including all destinations."""
    b, u, n = m.us.usd, m.us.kg, len(m.outside)
    sale, mass = all_us
    if not 0 < b <= sale or (u and mass is not None and u > mass):
        raise ValueError("US totals inconsistent")
    s, t = b / (b + m.usd), b / sale
    sm = (s + u / (u + m.kg)) / 2 if u and not m.gap else s
    tm = (t + u / mass) / 2 if u and mass else t
    v = (math.sqrt(tm) + min(1.0, math.log1p(b / 1000) / math.log(100001))) / 2
    ratio = 0.5
    if older and not older.gap and not m.gap:
        ratio = (1000 + older.kg) / (2000 + older.kg + m.kg)
    p = 0.1 + 0.7 * (sm + 10 / (10 + n) + ratio) / 3
    return {
        "usd": b,
        "us_kg": u,
        "other_kg": m.kg,
        "unknown": m.gap,
        "s": s,
        "t": t,
        "n": n,
        "v": v,
        "p": p,
        "net": v - 2.5 * (0.1 + 0.9 * p),
        "market_fallback": int(not u or bool(m.gap)),
        "seller_fallback": int(not u or not mass),
    }


def opportunities(data, code, end):
    """Count actual opportunities separately from verified coverage and persistence."""
    out = dict.fromkeys(("at_risk", "falls", "weighed", "full", "later", "kept"), 0)
    for y in range(2018, end + 1):
        a, b = data[y - 1].get(code), data[y].get(code)
        if not exposed(a) or a.gap:
            continue
        loss = event(a, b)
        out["at_risk"] += int(loss.loss is not None)
        if not loss.loss:
            continue
        out["falls"] += 1
        if loss.change is None:
            continue
        out["weighed"] += 1
        if loss.covers():
            out["full"] += 1
            follow = data[y + 1].get(code) if y < end else None
            if follow and not follow.gap:
                out["later"] += 1
                out["kept"] += int(follow.kg - a.kg >= loss.fall)
    return out


def prior_rates(rows):
    bands = {}
    for b in rows["2019"]:
        c = Counter()
        for y in ("2019", "2020", "2021"):
            c.update(rows[y][b])
        bands[b] = summarize(c)["full_given_loss"]["rate"]
    return bands


def training(markets, menu):
    from trade_signal_fit import train

    trimmed = {y: {k: m for k, m in markets[y].items() if k in menu} for y in range(2017, 2022)}
    counts = tabulate(trimmed)
    fits, sizes = train(trimmed)
    return fits, {"samples": {k: list(v) for k, v in sizes.items()}, "counts": counts}


def physical(fits, data, end, rates):
    from trade_signal_fit import SCALE, predict

    # This operation sees exactly two consecutive prior slices. It reads no next year.
    pred = predict(fits, {y: data[y] for y in (end - 1, end)}, end + 1)
    risk = {r.hs: s["local"] / SCALE for r, s in pred["loss"]}
    return {
        r.hs: {
            "loss": risk[r.hs],
            "coverage": s["supply"] / SCALE,
            "local_full": s["sector"] / SCALE,
            "band_prior": rates[band(r.base.us.kg, r.base.kg)],
        }
        for r, s in pred["full"]
    }


def scores(r):
    b, v, n = r["usd"], r["v"], r["net"]
    bare = 0.2 * math.log(b) + r["t"] - r["s"]
    e = bare + 0.5 * r["food_consumer"]
    base = e + r["i"] + 0.5 * math.log1p(r["prior"])
    payoff = continuation(v, n)
    out = {
        "constant": 0.0,
        "bill": b,
        "seller": r["t"],
        "outside": 1 - r["s"],
        "origins": r["n"],
        "exposure": bare,
        "repeat": r["prior"],
        "industry": r["i"],
        "end": e,
        "control": base,
        "vulnerable": v,
        "static": base + n,
        "linear": base + n + v,
        "game": base + payoff,
        "no_reward": base + continuation(v, n, reward=0),
        "cheap": base + continuation(v, n, ceiling=0.5),
        "expensive": base + continuation(v, n, ceiling=2),
        "relief": -0.16 * v * n,
    }
    if "coverage" in r:
        risk, fill, prior = (logit(r[k]) / 2 for k in ("loss", "coverage", "band_prior"))
        actual = (r["full"] + 0.5) / (r["weighed"] + 1)
        out.update(
            tonnes=r["us_kg"],
            risk=r["loss"],
            cover=r["coverage"],
            risk_only=base + risk,
            cover_only=base + fill,
            band=r["band_prior"],
            band_only=base + prior,
            actual=base + 0.5 * logit(actual),
            supply=base + risk + fill,
            reverse=base + risk - fill,
            local_cover=r["local_full"],
            easier=base + risk + prior,
        )
    if set(out) != set(CONTROL + GAME + (PHYSICAL if "coverage" in r else ())):
        raise ValueError("Wrong set of alternatives")
    return {k: round(float(value), 9) for k, value in out.items()}


def group_rates(rows):
    """Prior listing fraction smoothed within production class, with four menu observations."""
    by_type = defaultdict(list)
    for row in rows:
        if "usd" in row:
            by_type[row["kind"]].append(row)
    for kind, subset in by_type.items():
        pool = sum(r["prior"] > 0 for r in subset) / len(subset)
        for field in ("family", "naics") if kind == "made" else ("family",):
            counts = Counter(r[field] for r in subset)
            listed = Counter(r[field] for r in subset if r["prior"])
            for r in subset:
                r[field + "_history"] = (listed[r[field]] + 4 * pool) / (counts[r[field]] + 4)
        for r in subset:
            r["i"] = (r["family_history"] + r.get("naics_history", r["family_history"])) / 2


def predict_market(buyer, data, sales, pre, policy, fitted, rates, end):
    keep, original, kinds, mapping, uses, geo = pre
    signals = physical(fitted, data, end, rates)
    rows = []
    for k in sorted(keep):
        m = data[end].get(k)
        a, z = policy
        r = {
            "hs": k,
            "family": k[:4],
            "chapter": k[:2],
            "naics": mapping.get(k, "-"),
            "kind": kinds.get(k, "other"),
            "use": uses.get(k, "other"),
            "food_consumer": int(uses.get(k) in ("0", "4")),
            "original": k in original,
            "old": a[k],
            "recent": z[k],
            "prior": a[k] + z[k],
        }
        if m and m.us.usd:
            r.update(exposure(m, data[end - 1].get(k), sales[end][k]))
            r.update(opportunities(data, k, end))
            if r["kind"] == "made" and k in signals:
                r.update(signals[k])
            if r["naics"] in geo:
                r["close_gop"] = geo[r["naics"]][4]
        rows.append(r)
    group_rates(rows)
    for r in rows:
        if "usd" in r:
            r["scores"] = scores(r)
            for key, val in r.items():
                if type(val) is float:
                    r[key] = round(val, 12)
    if not any("scores" in r and "supply" in r["scores"] for r in rows):
        raise ValueError("No shipment evidence", buyer)
    return rows


def code_hashes():
    return {name: sha(HERE / name) for name in LOCKED}


def snapshot(root, end, keep, past, private):
    data, sales = panel(root / LOCAL / RELEASES[end], private=private)
    if any(set(d) != set(range(2017, end + 1)) for d in data.values()):
        raise ValueError("Lookahead or missing observations")
    pre = (keep, *classify(root, data[CN][2017]))
    fitted, info = training(data[CN], pre[1])
    rates = prior_rates(info["counts"])
    payload = {}
    audit = {}
    for buyer in BUYERS:
        rows = predict_market(buyer, data[buyer], sales, pre, past[buyer], fitted, rates, end)
        payload[str(buyer)] = rows
        audit[str(buyer)] = {
            "eligible": len(rows),
            "positive": sum("usd" in r for r in rows),
            "signals": sum("coverage" in r for r in rows),
            "endpoints": {
                field: sum(r.get(field) in (0, 1) for r in rows) for field in ("loss", "coverage")
            },
            "scores": sum(len(r.get("scores", {})) for r in rows),
            "sha256": digest(rows),
        }
    receipt = {
        "original": len(pre[1]),
        "training": info["samples"],
        "counts_sha256": digest(info["counts"]),
        "markets": audit,
    }
    return receipt, {"predictions": payload, "training": info["counts"]}


def commit(root, private=PRIVATE):
    verify(root, "predictor")
    keep, past = stable(root / LOCAL), history(root)
    seal = {"files": code_hashes(), "release": {}}
    records = {}
    for end in RELEASES:
        stamp, obj = snapshot(root, end, keep, past, private)
        seal["release"][str(end)] = stamp
        records[str(end)] = obj
    return seal, records


def verify_lock(stamp, records, expected=None):
    if expected is None:
        expected = json.loads(SEAL.read_bytes())
    if stamp != expected or stamp["files"] != code_hashes():
        raise ValueError("Commitment or methods changed")
    if set(records) != set(map(str, RELEASES)):
        raise ValueError("Unexpected information sets")
    for year, info in stamp["release"].items():
        obj = records[year]
        if digest(obj["training"]) != info["counts_sha256"]:
            raise ValueError("Training counts changed")
        for country, market in info["markets"].items():
            if digest(obj["predictions"][country]) != market["sha256"] or not market["scores"]:
                raise ValueError("Reconstructed predictions differ")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    args = cli.parse_args()
    stamp, records = commit(args.root)
    if SEAL.exists():
        verify_lock(stamp, records)
    else:
        verify_lock(stamp, records, stamp)
        write(PRIVATE / "draft/lock.json", stamp)
    write(PRIVATE / "draft/dated.json", records)
    print(json.dumps(stamp["release"], indent=2))
