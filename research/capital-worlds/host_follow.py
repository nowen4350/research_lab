"""Score the frozen service, allocation and transfer calls on later public reports."""

import argparse
import json
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path

from host_activity import PILOT, PRED, forecasts, load_pages
from host_load import market, solve, sweep
from host_quotes import CHOSEN, DIR, POLICIES, batch, choices, freeze
from transfer_panel import SEAL, group, seal, table

from data.evidence import read

OUT = DIR / "host-follow.json"


def timing(xs):
    if not xs:
        return []
    t = sorted(xs)
    return [t[0], t[(len(t) - 1) // 2], t[-1]]


def later(ta, tb, scale=1000):
    return ta is not None and tb is not None and tb - ta >= 1800 * scale


def quote_panel(old, new, known):
    grade = {}
    gaps = []
    for (slug, price, plans), x, y in zip(choices(old, known), old, new, strict=True):
        if not x.slug == slug == y.slug:
            raise ValueError("Match the same version")
        if x.stamp is not None and y.stamp is not None:
            gaps.append(y.stamp - x.stamp)
        fresh = later(x.stamp, y.stamp, 1)
        common = len(plans["cross"]) == 2
        quoted = {z.key: z for z in y.quotes}
        eligible = {k for k, z in quoted.items() if z.price <= Q(price)}
        tracked = {k for keys in plans.values() for k in keys}
        complete = bool(tracked) and all(
            k in quoted and quoted[k].uptime is not None for k in tracked
        )
        grade[slug] = {
            "group": x.group,
            "fresh": fresh,
            "common": common,
            "complete": complete,
            "files": x.complete and y.complete,
            "available": bool(eligible),
            "different": plans["recent"] != plans["cheap"],
            "reserves": plans["pair"] != plans["cross"],
            "reselect": any(quoted[k].reliable for k in eligible),
            "selected": {
                p: [
                    int(bool(keys)),
                    int(any(k in quoted for k in keys)),
                    int(any(k in eligible for k in keys)),
                    int(any(k in eligible and quoted[k].reliable for k in keys)),
                    int(any(k in eligible and quoted[k].verified for k in keys)),
                    int(any(k in eligible and quoted[k].uptime is None for k in keys)),
                ]
                for p, keys in plans.items()
            },
        }

    def compare(rows):
        def observed(p):
            return [sum(r["selected"][p][j] for r in rows) for j in range(6)]

        tot = {p: observed(p) for p in POLICIES}
        counts = {p: v[3] for p, v in tot.items()}
        changed = {
            p: [
                sum(r["selected"][p][3] > r["selected"]["cheap"][3] for r in rows),
                sum(r["selected"][p][3] < r["selected"]["cheap"][3] for r in rows),
            ]
            for p in POLICIES
        }
        return {
            "n": len(rows),
            "results": tot,
            "change": changed,
            "unknownFiles": sum(not r["files"] for r in rows),
            "changedSingle": sum(r["different"] for r in rows),
            "changedPair": sum(r["reserves"] for r in rows),
            "anyCurrent": sum(r["available"] for r in rows),
            "unlocked": sum(r["reselect"] for r in rows),
            "calls": quote_tests(counts) if rows else [None] * 3,
        }

    all_rows = list(grade.values())
    return {
        "dateLagSeconds": timing(gaps),
        "dated": len(gaps),
        "columns": ["chosen", "ordinary", "within", "uptime", "speed", "missingUptime"],
        "all": compare(all_rows),
        **{k: compare([r for r in all_rows if r[k]]) for k in ("common", "fresh", "complete")},
        **{g: compare([r for r in all_rows if r["group"] == g]) for g in ("C", "U")},
    }


def quote_tests(counts):
    return [
        counts["recent"] > counts["cheap"],
        counts["pair"] >= counts["cheap"] + 2,
        counts["cross"] >= counts["pair"],
    ]


def variation(weights, outcomes):
    if min(weights) < 0 or min(outcomes) < 0 or not sum(weights) or not sum(outcomes):
        raise ValueError("Shares require positive totals and nonnegative entries")
    sx, sy = sum(weights), sum(outcomes)
    return sum(abs(Q(a, sx) - Q(b, sy)) for a, b in zip(weights, outcomes, strict=True)) / 2


def score_row(eligible):
    """Each row has first price, first count, second count, previous speed."""
    p, earlier, final, speed = zip(*eligible, strict=True)
    if len(eligible) < 2 or not sum(earlier) or not sum(final):
        return None
    low = min(p)
    weights = {"prior": earlier, "uniform": [1] * len(p), "cheap": [int(a == low) for a in p]}
    if all(t is not None and t > 0 for t in speed):
        weights["speed"] = speed
    return {rule: variation(v, final) for rule, v in weights.items()}


def pair_stats(samples, a, b):
    keep = [x for x in samples if a in x and b in x]
    n = len(keep)
    if not n:
        return {"n": 0, "call": None}
    err = [sum(item[k] for item in keep) / n for k in (a, b)]
    return {
        "n": n,
        "mean_ppm": [round(v * 10**6) for v in err],
        "wins": sum(x[a] < x[b] for x in keep),
        "losses": sum(x[a] > x[b] for x in keep),
        "call": err[0] < err[1],
    }


def allocation(items, early, late, change=False, scope="all"):
    samples = []
    r = Counter()
    for x in items:
        if x.slug == PILOT or scope not in ("all", x.group):
            continue
        r["universe"] += 1
        ta, a = early[x.slug]
        tb, b = late[x.slug]
        if not later(ta, tb):
            continue
        r["fresh"] += 1
        keep = []
        for z in x.eligible():
            u, v = a.get(z.key), b.get(z.key)
            if u is None or v is None or u.requests is None or v.requests is None:
                continue
            r["same"] += int(u.requests == v.requests)
            if change and u.requests == v.requests:
                continue
            keep.append((z.price, u.requests, v.requests, u.speed))
        r["pairs"] += len(keep)
        if len(keep) >= 2:
            r["multiple"] += 1
            result = score_row(keep)
            if result:
                samples.append(result)
                r["scored"] += len(keep)
                r["a"] += sum(t[1] for t in keep)
                r["b"] += sum(t[2] for t in keep)
    return {
        "coverage": dict(r),
        **{
            name: pair_stats(samples, a, b)
            for name, a, b in (
                ("use", "prior", "uniform"),
                ("split", "uniform", "cheap"),
                ("speed", "prior", "speed"),
                ("extra", "speed", "uniform"),
            )
        },
    }


def load_tests(n, above, final, excess, miss):
    return [
        10 * above > n if n else None,
        10 * excess <= final if final else None,
        2 * miss <= excess if excess else None,
    ]


def excess_check(first, second, links):
    """Rebase both periods to matched routes. Match provider totals separately."""
    if not first or first.keys() != second.keys():
        raise ValueError("No common activity sample")
    a, b = group(first), group(second)
    n = sum(v > 0 for v in a.values())
    above = sum(b[i] > 2 * v and v > 0 for i, v in a.items())
    surplus = sum(max(0, b[i] - 2 * v) for i, v in a.items())
    demand = Counter()
    for (slug, name, _), v in second.items():
        if name not in links[slug]:
            raise ValueError("Missing original service")
        demand[slug] += v
    base = {name: 2 * a[name] for slug in demand for name in links[slug]}
    fit = solve(demand, base, links)
    final = sum(b.values())
    miss = final - fit.value
    if not 0 <= miss <= surplus <= final:
        raise ValueError("Unrestricted reallocation must weakly improve fit")
    small = [10, 100, 1000, 10000]
    return {
        "versions": len(demand),
        "routes": len(first),
        "providers": len(a),
        "positive": n,
        "zero": len(a) - n,
        "new": sum(v == 0 and b[i] > 0 for i, v in a.items()),
        "above": above,
        "initial": sum(a.values()),
        "final": final,
        "excess": surplus,
        "miss": miss,
        "positiveByMinimum": [
            [x, sum(v >= x for v in a.values()), sum(b[i] > 2 * v and v >= x for i, v in a.items())]
            for x in small
        ],
        "calls": load_tests(n, above, final, surplus, miss),
    }


def transfer(items, early, late):
    a, b = table(items, early), table(items, late)
    links = {x.slug: {z.name for z in x.quotes} for x in items}
    ok = {x.slug for x in items if later(early[x.slug][0], late[x.slug][0])}
    shared = {k for k in a.keys() & b.keys() if k[0] in ok}

    def summarize(keys):
        if not keys:
            return {"versions": 0, "calls": [None] * 3}
        return excess_check({k: a[k] for k in keys}, {k: b[k] for k in keys}, links)

    return {
        "common": summarize(shared),
        "changed": summarize({k for k in shared if a[k] != b[k]}),
        "nonpilot": summarize({k for k in shared if k[0] != PILOT}),
        "lagsMs": timing(
            [
                late[x.slug][0] - early[x.slug][0]
                for x in items
                if early[x.slug][0] is not None and late[x.slug][0] is not None
            ]
        ),
        "fresh": len(ok),
        "first": len(a),
        "second": len(b),
        "same": sum(a[k] == b[k] for k in shared),
        "zeros": sum(a[k] == b[k] == 0 for k in shared),
    }


def trials(data):
    return {
        "list": data["offers"]["all"]["calls"],
        "use": [data["allocation"]["all"][k]["call"] for k in ("use", "split", "speed")],
        "loads": data["transfer"]["common"]["calls"],
    }


def verify(data):
    if trials(data) != data["forecasts"]:
        raise ValueError("Forecast results changed")
    offers = data["offers"]
    if offers["all"]["n"] != 89 or offers["C"]["n"] != 66 or offers["U"]["n"] != 23:
        raise ValueError("Version denominator changed")
    for subset in ("all", "fresh", "complete", "common", "C", "U"):
        z = offers[subset]
        for row in z["results"].values():
            if not 0 <= row[4] <= row[3] <= row[2] <= row[1] <= row[0] <= z["n"]:
                raise ValueError("Selection, prices and service thresholds must be nested")
        if z["n"] and z["calls"] != quote_tests({k: v[3] for k, v in z["results"].items()}):
            raise ValueError("Price predictions changed")
    for subset in ("common", "changed", "nonpilot"):
        z = data["transfer"][subset]
        if z["versions"] and z["calls"] != load_tests(
            z["positive"], z["above"], z["final"], z["excess"], z["miss"]
        ):
            raise ValueError("Recheck transfer decisions")
    for z in data["allocation"].values():
        for key in ("use", "split", "speed", "extra"):
            cell = z[key]
            if not cell["n"]:
                if cell["call"] is not None:
                    raise ValueError("Missing forecast")
                continue
            a, b = cell["mean_ppm"]
            if min(a, b) < 0 or max(a, b) > 10**6 or cell["wins"] + cell["losses"] > cell["n"]:
                raise ValueError("Invalid probability comparison")
            if a != b and cell["call"] != (a < b):
                raise ValueError("Recheck forecast sign")
    for a in data["withdraw"].values():
        for path in a.values():
            n, top = path["demand"], path["atDouble"]
            _, _, x, y = path["cut"]
            if n - x + 2 * y != top or not path["kept"] <= top <= path["reachable"] <= n:
                raise ValueError("Capacity inconsistency")
    return {k: [v.count(True), len(v) - v.count(None)] for k, v in trials(data).items()}


def score(old, new, early, late, known):
    assignment = {
        "all": allocation(old, early, late),
        "changed": allocation(old, early, late, change=True),
        **{g: allocation(old, early, late, scope=g) for g in ("C", "U")},
    }
    tests = transfer(old, early, late)
    obs = quote_panel(old, new, known)
    results = {"offers": obs, "allocation": assignment, "transfer": tests}
    results["forecasts"] = trials(results)
    return results


def material(root):
    if freeze(root) != read(CHOSEN) or forecasts(root) != read(PRED) or seal(root) != read(SEAL):
        raise ValueError("Do not score any amended first-period forecast")
    first, one = batch(root, "a")
    second, two = batch(root, "b")
    early, a = load_pages(root, "a", first)
    late, b = load_pages(root, "b", first)
    if two["start"] - one["end"] < 1800 or b["start"] - a["end"] < 1800:
        raise ValueError("Overlapping collection periods")
    known = {r["name"] for r in read(root / "allproviders.json")["data"]}
    results = score(first, second, early, late, known)
    results["dates"] = {"firstAPI": one, "secondAPI": two, "firstPages": a, "secondPages": b}
    results["withdraw"] = {
        "pilotExcluded": sweep(market(first, late, drop={PILOT})),
        **{
            g + s: sweep(market(first, late, g, cap))
            for g in ("C", "U", "all")
            for s, cap in (("limited", Q(5, 4)), ("ordinary", None))
        },
    }
    return results


def run():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--build", type=Path)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--root", type=Path)
    a = p.parse_args()
    if a.root or a.build:
        data = material((a.root or a.build) / "open-capital/work")
        if a.build:
            OUT.write_text(json.dumps(data, indent=2) + "\n")
        elif data != read(OUT):
            raise ValueError("Follow-up results changed")
    else:
        data = read(OUT)
    print("Dated forecast hits and scored calls", verify(data))


if __name__ == "__main__":
    run()
