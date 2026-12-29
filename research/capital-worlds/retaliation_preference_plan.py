"""Pin the exact alternative baskets and their inputs without inferring preferences."""

import json

from retaliation_data import HERE, digest, sha
from retaliation_exact import choice_sets
from retaliation_score import join, menu

PREMISES = (
    "retaliation-preference.md",
    "retaliation-lock.json",
    "retaliation_exact.py",
    "retaliation_lists.py",
    "retaliation_score.py",
    "retaliation_preference_plan.py",
)
SEAL = HERE / "retaliation-preference-lock.json"


def integer(value, places):
    units = 10**places
    n = round(value * units)
    if n / units != value:
        raise ValueError("Grid changed")
    return n


def population(rows):
    total, actual, choices = choice_sets(rows)
    base = {
        r["hs"]: (
            r["usd"],
            integer(r["s"], 12),
            integer(r["t"], 12),
            integer(r["scores"]["control"], 9),
            int(r["prior"] > 0),
            integer(r["loss"], 8),
            integer(r["coverage"], 8),
        )
        for r in rows
    }

    def totals(ids):
        return tuple(map(sum, zip(*(base[k][:5] for k in ids), strict=True)))

    B, S, T, C, H = totals(actual)
    near, tight = [], []
    for ids in choices:
        b, s, t, c, h = totals(ids)
        if len(ids) != len(actual) or 20 * abs(b - B) > B:
            raise ValueError("Incomparable alternative")
        if max(abs(s - S), abs(t - T)) <= len(actual) * 10**10:
            near.append(ids)
            if 100 * abs(b - B) <= B and c >= C and h >= H:
                tight.append(ids)
    inputs = {k: (v[0], *v[-2:]) for k, v in base.items()}
    subsets = {"near": near, "tight": tight}
    return {
        "selected": len(actual),
        "options": total,
        "within_budget": len(choices),
        "sizes": {k: len(v) for k, v in subsets.items()},
        "sha256": digest([base, actual, subsets]),
    }, (inputs, actual, subsets)


def stamp(records, maps):
    summary, cases = {}, {}
    for year in ("2023", "2022"):
        for case in ("feb", "mar"):
            rows = menu(join(records, maps, case, year), case, strict=True)
            key = year + "_" + case
            summary[key], cases[key] = population(rows)
    return {"methods": {k: sha(HERE / k) for k in PREMISES}, "menus": summary}, cases


def verify(records, maps):
    seal, menus = stamp(records, maps)
    if seal != json.loads(SEAL.read_bytes()):
        raise ValueError("Preference menu changed")
    return menus
