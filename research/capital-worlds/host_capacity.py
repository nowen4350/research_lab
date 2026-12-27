"""Hold model demand fixed. Change the permitted offers, pooling and spare service."""

import argparse
import json
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path

from host_activity import PILOT, load_pages
from host_load import MODES, multiple, solve
from host_quotes import DIR, batch

from data.evidence import read

OUT = DIR / "host-capacity.json"
DENOM = 10000


def redirect(items, stats, scope, policy, markup=None, rule="pooled", drop=()):
    """Commercial limits apply separately to each prior contract. Reassignment costs nothing."""
    group = MODES[policy]
    volumes = Counter()
    users = {}
    edges = {}
    total = 0
    if rule not in ("pooled", "dedicated", "committed", "global"):
        raise ValueError("Unknown capacity treatment")
    if markup is not None and markup < 1:
        raise ValueError("Use limits that allow incumbent service")
    for x in items:
        if scope not in (x.group, "all") or x.slug in drop:
            continue
        table = stats[x.slug][1]

        def active(z, group=group):
            return not group or bool(z.country and z.country not in group)

        def field(z, slug=x.slug, rule=rule):
            if rule == "global":
                return "any"
            return (slug, z.name) if rule == "dedicated" else z.name

        for z in x.quotes:
            t = table.get(z.key)
            n = 0 if not t or t.requests is None else t.requests
            if active(z):
                volumes[field(z)] += n
            if n == 0:
                continue
            total += n
            if rule == "committed" and active(z):
                continue
            ident = x.slug, z.key
            users[ident] = n
            edges[ident] = {
                field(o)
                for o in x.quotes
                if active(o) and (markup is None or o.price <= markup * z.price)
            }
    kept = sum(volumes.values())
    if total != sum(users.values()) + (kept if rule == "committed" else 0):
        raise ValueError("Reconcile all activity")
    return total, dict(volumes), users, edges


def rate_limit(supply, den):
    return {j: (n * den) // DENOM for j, n in supply.items()}


def limits(system, rule="pooled", precise=False):
    total, supply, users, links = system
    fixed = sum(supply.values()) if rule == "committed" else 0
    original = sum(supply.values())
    positive = sum(n for i, n in users.items() if any(supply[j] > 0 for j in links[i]))
    remaining = sum(n for i, n in users.items() if links[i])

    # A commitment consumes one unit of the multiplier before any reuse.
    def outcome(bp):
        cap = rate_limit(supply, bp - (DENOM if fixed else 0))
        return fixed + solve(users, cap, links).value

    doubles = outcome(2 * DENOM)
    if not original <= doubles <= fixed + positive <= fixed + remaining <= total:
        raise ValueError("Reassignment outside feasible set")
    result = {
        "total": total,
        "incumbent": original,
        "quoted": fixed + remaining,
        "positive": fixed + positive,
        "quarter": outcome(12500),
        "twice": doubles,
        "four": outcome(40000),
    }
    if precise:
        f, cut, steps = multiple(users, supply, links)
        if fixed:
            f += 1
        result["full"] = [str(f), list(cut), steps]
        target = (9 * total + 9) // 10
        result["target90"] = target
        if result["positive"] < target:
            result["floor90"] = None
        else:
            lo, hi = DENOM - 1, DENOM
            while outcome(hi) < target:
                hi *= 2
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if outcome(mid) >= target:
                    hi = mid
                else:
                    lo = mid
            result["floor90"] = [hi, outcome(hi - 1) if hi > DENOM else None, outcome(hi)]
    return result


def fixed(items, stats, scope, policy):
    out = {}
    for markup in (Q(1), Q(5, 4), Q(2), None):
        out[str(markup)] = {
            rule: limits(
                redirect(items, stats, scope, policy, markup, rule),
                rule,
                precise=rule == "pooled" and markup in (Q(5, 4), None),
            )
            for rule in ("pooled", "dedicated", "committed")
        }
    out["universal"] = limits(redirect(items, stats, scope, policy, None, "global"))
    return out


def curves(items, stats):
    cuts = {}
    for group in ("C", "U", "all"):
        cuts[group] = {
            policy: fixed(items, stats, group, policy) for policy in ("withoutUS", "withoutCS")
        }
    # A version-level comparison keeps all usage except the earlier one-model pilot or
    # a whole author at a time. This changes both demand and initial supplier volume.
    samples = {"pilot": [PILOT]}
    for author in sorted({x.author for x in items if x.group == "C"}):
        samples[author] = [x.slug for x in items if x.author == author]
    omit = {
        key: limits(redirect(items, stats, "C", "withoutUS", drop=drop))
        for key, drop in samples.items()
    }
    return {"prices": cuts, "omit": omit, "certificates": certificates(cuts)}


def certificates(cuts):
    rows = {}
    for name, label in (("US", "withoutUS"), ("CS", "withoutCS")):
        series = cuts["C"][label]
        for key, mark in (("limited", "5/4"), ("open", "None")):
            p = series[mark]["pooled"]
            need = p["target90"] - p["incumbent"]
            floor = p["floor90"] or []
            # If each added request slot can be assigned to any eligible
            # provider we can keep incumbents, then add one slot per old request
            # served elsewhere. No assumption of flexible existing slots.
            directed = [max(0, need)] if p["quoted"] >= p["target90"] else []
            rows[key + name] = [
                p["total"],
                p["incumbent"],
                p["target90"],
                p["quoted"],
                p["positive"],
                p["twice"],
                *floor,
                *directed,
            ]
    return rows


def verify(a):
    if a["certificates"] != certificates(a["prices"]):
        raise ValueError("Check threshold rows")
    checked = 0
    for family in a["prices"].values():
        for paths in family.values():
            last = 0
            for k in ("1", "5/4", "2", "None"):
                cell = paths[k]
                z = cell["pooled"]
                if (
                    z["total"] != paths["universal"]["total"]
                    or not last <= z["twice"] <= paths["universal"]["twice"]
                ):
                    raise ValueError("Different workloads or failed nesting")
                for target in ("dedicated", "committed"):
                    if cell[target]["twice"] > z["twice"]:
                        raise ValueError("Invalid lower comparison")
                if "target90" in z:
                    q = z["floor90"]
                    if not q and z["positive"] >= z["target90"]:
                        raise ValueError("Check the missing threshold")
                    if q and (q[2] < z["target90"] or (q[1] is not None and q[1] >= z["target90"])):
                        raise ValueError("Threshold is not minimal")
                last = z["twice"]
                checked += 1
    return checked


def material(folder, label="a"):
    items, _ = batch(folder, "a")
    stats, _ = load_pages(folder, label, items)
    return curves(items, stats)


def run():
    p = argparse.ArgumentParser(description=__doc__)
    flags = p.add_mutually_exclusive_group(required=True)
    flags.add_argument("--build", type=Path)
    flags.add_argument("--root", type=Path)
    flags.add_argument("--check", action="store_true")
    args = p.parse_args()
    if args.build or args.root:
        data = material((args.build or args.root) / "open-capital/work")
        if args.build:
            OUT.write_text(json.dumps(data, indent=2) + "\n")
        elif data != read(OUT):
            raise ValueError("Fixed demand results changed")
    else:
        data = read(OUT)
    print(verify(data), "fixed-demand price cases with three policies each")


if __name__ == "__main__":
    run()
