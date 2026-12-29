"""Select a complete customs roster from the prior basket digests."""

import json

from retaliation_data import CN, HERE, digest, sha
from retaliation_observations import queries, urlhash
from retaliation_plan import YEARS
from retaliation_scope import prepare

LOCK = HERE / "retaliation-mobility-lock.json"
FILES = (
    "retaliation-mobility.md",
    "retaliation_mobility_plan.py",
    "retaliation-preference-lock.json",
    "retaliation-scope-lock.json",
    "retaliation-flow-lock.json",
    "retaliation-lock.json",
)


def latest(menus, national):
    result = {}
    for key in ("2023_feb", "2023_mar"):
        inputs, actual, alternatives = menus[key]
        groups = national[key][2]
        options = {}
        for label, selected in alternatives.items():
            options[label] = selected
            for t in ("slots", "industry"):
                options[label + "_" + t] = groups[label][t]
        result[key] = inputs, actual, options
    return result


def stamp(menus, national, requests):
    baskets = latest(menus, national)
    base = set(requests["156-A"][1])
    codes = set()
    summaries = {}
    for k, (inputs, actual, groups) in baskets.items():
        allkeys = set(actual) | {h for choice in groups["near"] for h in choice}
        if not set(actual) <= base or not allkeys <= inputs.keys():
            raise ValueError("Unrecognized basket")
        if codes & allkeys:
            raise ValueError("Overlapping rounds")
        codes.update(allkeys)
        summaries[k] = {
            "n": len(allkeys),
            "new": len(allkeys - base),
            "sha256": digest([{h: inputs[h] for h in allkeys}, actual, groups]),
        }
    if len(codes - base) != 6 or len(codes) >= 240 or codes & {"710812", "970510"}:
        raise ValueError("Unexpected remaining observations")
    query = {f"{CN}-A": (YEARS, sorted(codes))}
    return (
        {
            "methods": {k: sha(HERE / k) for k in FILES},
            "products": len(codes),
            "previous": len(codes & base),
            "menus": summaries,
            "years": YEARS,
            "requests": {name: urlhash(url) for name, url, *_ in queries(query)},
        },
        query,
        baskets,
    )


def validate(menus, national, requests):
    seal, req, selected = stamp(menus, national, requests)
    if seal != json.loads(LOCK.read_bytes()):
        raise ValueError("Changed basket coverage check")
    return req, selected


def archive(root, records, requests):
    from retaliation_lists import orders

    maps, rates = orders(root)
    menus, national = prepare(records, maps, rates)
    return stamp(menus, national, requests)
