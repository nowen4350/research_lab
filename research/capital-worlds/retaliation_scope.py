"""Identify national item constraints on sealed HS6 comparisons before evaluating payoff."""

import json
from collections import Counter, defaultdict

from retaliation_data import CN, HERE, digest, sha
from retaliation_preference_plan import verify

SEAL = HERE / "retaliation-scope-lock.json"
RULES = (
    "retaliation-scope.md",
    "retaliation_scope.py",
    "retaliation-preference-lock.json",
    "retaliation_preference.py",
    "retaliation-inputs.json",
)
SCOPES = ("uniform", "slots", "heading", "industry")


def filters(positions, original, choices, info, national, rates):
    full = defaultdict(set)
    for k in national:
        full[k[:4]].add(k)
    observed = set(original)
    allowed = {s: [] for s in SCOPES}
    if any(national[k]["listed"] == 0 or k not in info for k in observed):
        raise ValueError("Incorrect national scope")
    for ids in choices:
        old = observed - set(ids)
        new = set(ids) - observed
        change = old | new
        if (
            not change <= positions
            or not old
            or any(national[k]["listed"] for k in new)
            or Counter(k[:2] for k in old) != Counter(k[:2] for k in new)
        ):
            raise ValueError("Invalid national basket")
        if any(not national[k]["all"] for k in old):
            continue
        by_chapter = defaultdict(set)
        for k in old:
            if not rates.get(k):
                raise ValueError("Missing rate")
            by_chapter[k[:2]].update(rates[k])
        if any(len(values) > 1 for values in by_chapter.values()):
            continue
        allowed["uniform"].append(ids)
        gap = Counter()
        for k in change:
            gap[k[:2]] += national[k]["lines"] * (1 if k in old else -1)
        if any(gap.values()):
            continue
        allowed["slots"].append(ids)
        if all(full[k[:4]] <= change for k in change):
            allowed["heading"].append(ids)
        if Counter(info[k] for k in old) == Counter(info[k] for k in new):
            allowed["industry"].append(ids)
    return allowed


def stamp(menus, records, maps, rates):
    cases, locks = {}, {}
    for key, (inputs, actual, options) in menus.items():
        year, case = key.split("_")
        info = {
            r["hs"]: r["naics"] for r in records[year]["predictions"][str(CN)] if r["hs"] in inputs
        }
        taxes = defaultdict(set)
        for amount in (10, 15):
            for k in rates[case + str(amount)]:
                taxes[k[:6]].add(amount)
        screens = {
            label: filters(set(inputs), actual, choices, info, maps[case], taxes)
            for label, choices in options.items()
        }
        locks[key] = {
            "sha256": digest(screens),
            "counts": {
                label: {s: len(v) for s, v in sets.items()} for label, sets in screens.items()
            },
        }
        cases[key] = (inputs, actual, screens)
    return {"methods": {k: sha(HERE / k) for k in RULES}, "menus": locks}, cases


def prepare(records, maps, rates):
    menus = verify(records, maps)
    seal, cases = stamp(menus, records, maps, rates)
    if seal != json.loads(SEAL.read_bytes()):
        raise ValueError("National constraints changed")
    return menus, cases
