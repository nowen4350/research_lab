"""A menu of public, ordinary list prices for a fixed text request. No model execution."""

import argparse
import json
from collections import Counter
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from pathlib import Path

from host_plan import DIR, LOCK, digest, population, seal, sha

from data.evidence import read

CHOSEN = DIR / "host-choice.json"
SCRIPT = DIR / "host_quotes.py"
CAP = Q(5, 4)
POLICIES = ("cheap", "recent", "pair", "cross")
CN = frozenset({"CN"})
SG = frozenset({"CN", "SG"})
US = frozenset({"US"})


@dataclass(frozen=True)
class Offer:
    name: str
    tag: str
    country: str
    locations: tuple[str, ...]
    quant: str
    price: Q
    uptime: Q | None
    speed: Q | None
    tools: bool
    discount: bool
    override: bool

    @property
    def key(self):
        return self.name, self.tag

    @property
    def reliable(self):
        return self.uptime is not None and self.uptime >= 99

    @property
    def verified(self):
        return self.reliable and self.speed is not None and self.speed >= 20


@dataclass
class Item:
    slug: str
    group: str
    author: str
    quotes: tuple[Offer, ...]
    stamp: int | None
    complete: bool

    def eligible(self, cap=CAP):
        return affordable(self.quotes, cap)

    @property
    def ceiling(self):
        return min((z.price for z in self.quotes), default=Q(0)) * CAP


def affordable(rows, k=CAP):
    if k is None or not rows:
        return tuple(rows)
    bottom = min(z.price for z in rows)
    return tuple(z for z in rows if z.price <= k * bottom)


def asq(t):
    return Q(str(t))


def ordinary(e, companies, request=(4000, 1000)):
    left, right = request
    if min(request) < 1:
        raise ValueError("Positive token counts required")
    data = e["pricing"]
    if e["status"] != 0 or e["service_tier"] is not None or not e["tag"]:
        return None
    if e["context_length"] is None or e["context_length"] < left + right:
        return None
    for field, n in [("max_completion_tokens", right), ("max_prompt_tokens", left)]:
        if e[field] is not None and e[field] < n:
            return None
    x, y, z = asq(data["prompt"]), asq(data["completion"]), asq(data.get("request", 0))
    if min(x, y) <= 0 or z < 0:
        return None
    provider = e["provider_name"]
    owner = companies.get(provider, {})
    rate = e.get("throughput_last_30m")
    if isinstance(rate, dict):
        rate = rate.get("p50")
    up = e["uptime_last_30m"]
    if up is not None and not 0 <= asq(up) <= 100:
        raise ValueError("Uptime outside percentage range")
    return Offer(
        provider,
        e["tag"],
        owner.get("headquarters") or "",
        tuple(owner.get("datacenters") or []),
        e["quantization"] or "unknown",
        left * x + right * y + z,
        None if up is None else asq(up),
        None if rate is None else asq(rate),
        "tools" in e["supported_parameters"],
        bool(data.get("discount")),
        bool(data.get("overrides")),
    )


def batch(root, label, request=(4000, 1000)):
    lock = read(LOCK)
    if seal(root) != lock or label not in ("a", "b"):
        raise ValueError("Review population lock")
    rows = population(read(root / "models.json"))
    index = read(root / f"sample-{label}.json")
    if index["population"] != lock["population"] or len(index["responses"]) != len(rows):
        raise ValueError("Incomplete request record")
    companies = {r["name"]: r for r in read(root / "allproviders.json")["data"]}
    counts = Counter()
    items = []
    for i, (slug, group, author, ident, _) in enumerate(rows):
        name = f"offers-{label}-{i:03}.json"
        obs = index["responses"][name][-1]
        if not index["start"] <= obs["start"] <= obs["end"] <= index["end"]:
            raise ValueError("Inconsistent time log")
        if not obs["sha256"]:
            items.append(Item(slug, group, author, (), None, False))
            counts["missing"] += 1
            continue
        if obs["status"] != 200 or sha(root / name) != obs["sha256"]:
            raise ValueError("Changed response")
        data = read(root / name)["data"]
        if data["id"] != ident:
            raise ValueError("Canonical version not matched")
        stamp = obs["date"]
        if stamp is not None:
            stamp = int(stamp) - int(obs["age"] or 0)
            counts["dated"] += 1
            if abs(stamp - obs["start"]) <= 120:
                counts["nearRequest"] += 1
        offers = []
        for e in data["endpoints"]:
            if e["model_id"] != ident:
                raise ValueError("Wrong model on page")
            counts["endpoints"] += 1
            counts["uncatalogued"] += int(e["provider_name"] not in companies)
            row = ordinary(e, companies, request)
            if not row:
                continue
            counts["ordinary"] += 1
            counts["knownSpeed"] += int(row.speed is not None)
            counts["knownUp"] += int(row.uptime is not None)
            counts["knownHQ"] += int(bool(row.country))
            counts["knownSites"] += int(bool(row.locations))
            counts["promotion"] += int(row.discount)
            counts["schedule"] += int(row.override)
            offers.append(row)
        if len({t.key for t in offers}) != len(offers):
            raise ValueError("Ambiguous route")
        items.append(Item(slug, group, author, tuple(offers), stamp, True))
    counts["providers"] = len({z.name for item in items for z in item.quotes})
    counts["n"] = len(items)
    counts["start"] = index["start"]
    counts["end"] = index["end"]
    return items, dict(counts)


def sortkey(z):
    return z.price, z.name, z.tag, z.quant


def last(q):
    return (q is None, 0 if q is None else -q)


def choose(item, known):
    eligible = [x for x in item.eligible() if x.name in known]
    if not eligible:
        return {k: [] for k in POLICIES}
    first = min(eligible, key=sortkey)
    recent = min(eligible, key=lambda x: (last(x.uptime), last(x.speed), sortkey(x)))
    second = [x for x in eligible if x.name != first.name]
    cross = [x for x in second if x.country and first.country and x.country != first.country]

    def pair(options):
        return [first.key] + ([min(options, key=sortkey).key] if options else [])

    return {
        "cheap": [first.key],
        "recent": [recent.key],
        "pair": pair(second),
        "cross": pair(cross),
    }


def choices(first, known):
    return [[item.slug, str(item.ceiling), choose(item, known)] for item in first]


def freeze(root):
    first, stats = batch(root, "a")
    names = {row["name"] for row in read(root / "allproviders.json")["data"]}
    selected = choices(first, names)
    return {
        "first": sha(root / "sample-a.json"),
        "model": sha(SCRIPT),
        "plan": sha(LOCK),
        "policies": list(POLICIES),
        "versions": len(selected),
        "firstEnd": stats["end"],
        "selectedCounts": [sum(len(z[2][p]) for z in selected) for p in POLICIES],
        "predictionDigest": digest(selected),
    }


def screen(items, k=CAP):
    total = Counter()
    for item in items:
        rows = item.eligible(k)
        providers = {z.name for z in rows}
        places = {x.country for x in rows if x.country}

        def flags(group, places=places):
            return int(bool(group & places))

        total.update(
            {
                "versions": 1,
                "reported": int(item.complete),
                "any": int(bool(rows)),
                "us": flags(US),
                "cn": flags(CN),
                "sg": flags({"SG"}),
                "cnsg": flags(SG),
                "outsideCN": int(bool(places - CN)),
                "outsideCS": int(bool(places - SG)),
                "outsideUS": int(bool(places - US)),
                "elsewhere": int(bool(places - US - SG)),
                "both": flags(US) * flags(SG),
                "unknown": int(any(not z.country for z in rows)),
                "hostPair": int(len(providers) >= 2),
                "countryPair": int(len(places) >= 2),
                "singleUS": int(places == US),
                "singleCS": int(bool(places) and places <= SG),
                "usSite": int(any("US" in z.locations for z in rows)),
                "onlyUSSite": int(any(set(z.locations) == US for z in rows)),
                "cnSite": int(any("CN" in z.locations for z in rows)),
                "reliable": int(any(z.reliable for z in rows)),
                "reliablePair": int(len({z.name for z in rows if z.reliable}) >= 2),
                "strict": int(any(z.verified for z in rows)),
                "strictPair": int(len({z.name for z in rows if z.verified}) >= 2),
            }
        )
    return dict(total)


def subsetting(items, field):
    """Subset of affordable offers at the old ceiling, without rebasing to a more costly route."""
    return [replace(x, quotes=tuple(z for z in x.eligible() if field(z))) for x in items]


def comparisons(items):
    return {str(k): screen(items, k) for k in (Q(1), Q(5, 4), Q(2), None)}


def calls(tab):
    c, u = tab["C"], tab["U"]
    a, b = c["None"], u["None"]
    ac = c["5/4"]
    n = a["versions"]
    return [
        2 * a["us"] > n,
        2 * b["cnsg"] < b["versions"],
        10 * ac["outsideCN"] >= 9 * n,
        10 * (ac["outsideCN"] - ac["outsideCS"]) >= n,
        ac["outsideUS"] > ac["outsideCS"],
        2 * ac["strictPair"] < n,
    ]


def split(items):
    return {key: comparisons([x for x in items if x.group == key]) for key in ("C", "U")}


def initial(root):
    first, stats = batch(root, "a")
    central = split(first)
    forecasts = calls(central)
    by_author = {
        a: screen([x for x in first if x.author == a]) for a in sorted({x.author for x in first})
    }
    variants = {}
    for label, fn in (
        ("plain", lambda t: not (t.override or t.discount)),
        ("tool", lambda t: t.tools),
        ("uptime", lambda t: t.reliable),
    ):
        rows = subsetting(first, fn)
        variants[label] = {k: screen([z for z in rows if z.group == k], None) for k in ("C", "U")}
    for a, b in [(1000, 1000), (16000, 1000)]:
        tmp, _ = batch(root, "a", (a, b))
        variants[f"tokens-{a}-{b}"] = {
            k: screen([z for z in tmp if z.group == k]) for k in ("C", "U")
        }
    return {
        "stats": stats,
        "byBasket": central,
        "byAuthor": by_author,
        "alternative": variants,
        "calls": forecasts,
        "nominalPasses": sum(forecasts),
        "speedMeasurable": stats["knownSpeed"] > 0,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    opt = p.add_mutually_exclusive_group(required=True)
    opt.add_argument("--seal", action="store_true")
    opt.add_argument("--score", action="store_true")
    a = p.parse_args()
    d = a.root / "open-capital/work"
    if a.seal:
        print(json.dumps(freeze(d), indent=2))
    else:
        print(json.dumps(initial(d), indent=2))
