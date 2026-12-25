"""Benchmark origin identification on public CPSC recalls. Offline after `fetch`.

Every command takes the private input directory:
  replay DIR | fetch DIR | split DIR | tune DIR | predict DIR | score DIR
`split` separates model inputs from reported countries. `tune` reads labels before 2024 only.
`predict` writes private predictions with a candidate lock. `score` checks the committed lock.
"""

import argparse
import hashlib
import json
import math
import random
import re
import urllib.request
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).parent
LOCK, RESULT = HERE / "recall_lock.json", HERE / "recall_results.json"
URL = (
    "https://www.saferproducts.gov/RestWebServices/Recall?format=json"
    "&RecallDateStart=1973-01-01&RecallDateEnd=2026-12-31"
)
RAW = "recall-cpsc-all.json"
VALIDATION, TEST = "2022-01-01", "2024-01-01"
FOCUS = "China"
ROLES = {"manufacturer": "Manufacturers", "importer": "Importers", "distributor": "Distributors"}

COUNTRIES = """
Andorra|Argentina|Australia|Austria|Bangladesh|Barbados|Belgium|Bosnia and Herzegovina|Brazil|
Bulgaria|Cambodia|Canada|Chile|China|Colombia|Costa Rica|Croatia|Czech Republic|Denmark|
Dominican Republic|Ecuador|Egypt|El Salvador|Estonia|Finland|France|Germany|Greece|Guatemala|
Haiti|Honduras|Hong Kong|Hungary|Iceland|India|Indonesia|Ireland|Israel|Italy|Japan|Jordan|
Kenya|Kosovo|Latvia|Lithuania|Luxembourg|Macau|Madagascar|Malaysia|Malta|Mauritius|Mexico|
Moldova|Morocco|Nepal|Netherlands|New Zealand|Nicaragua|Norway|Pakistan|Peru|Philippines|
Poland|Portugal|Romania|Russia|Serbia|Singapore|Slovakia|Slovenia|South Africa|South Korea|
Spain|Sri Lanka|Sweden|Switzerland|Taiwan|Thailand|Tunisia|Turkey|Ukraine|United Arab Emirates|
United Kingdom|United States|Uruguay|Vietnam
""".replace("\n", "").split("|")
ALIASES = {
    "korea": "South Korea",
    "england": "United Kingdom",
    "scotland": "United Kingdom",
    "great britain": "United Kingdom",
    "uk": "United Kingdom",
    "united state": "United States",
    "usa": "United States",
    "us": "United States",
    "puerto rico": "United States",
    "bosnia": "Bosnia and Herzegovina",
    "bosnia herzegovina": "Bosnia and Herzegovina",
    "macao": "Macau",
    "viet nam": "Vietnam",
    "czechia": "Czech Republic",
    "holland": "Netherlands",
    "turkiye": "Turkey",
}
NAMES = {name.lower(): name for name in COUNTRIES} | ALIASES
DEMONYMS = set(
    re.split(
        r"\s+",
        """american chinese taiwanese vietnamese mexican indian canadian italian german japanese
korean french british english swedish swiss danish austrian spanish turkish thai""",
    )
)
STATES = """alabama al ala|alaska ak|arizona az ariz|arkansas ar ark|california ca calif cal|
colorado co colo|connecticut ct conn|delaware de del|florida fl fla|georgia ga|hawaii hi|idaho id|
illinois il ill|indiana in ind|iowa ia|kansas ks kan|kentucky ky|louisiana la|maine me|maryland md|
massachusetts ma mass|michigan mi mich|minnesota mn minn|mississippi ms miss|missouri mo|
montana mt mont|nebraska ne neb|nevada nv nev|new-hampshire nh|new-jersey nj|new-mexico nm|
new-york ny|north-carolina nc|north-dakota nd|ohio oh|oklahoma ok okla|oregon or ore|
pennsylvania pa penn|rhode-island ri|south-carolina sc|south-dakota sd|tennessee tn tenn|
texas tx tex|utah ut|vermont vt|virginia va|washington wa wash|west-virginia wv|
wisconsin wi wis wisc|wyoming wy wyo|dc"""
STATES = {s.replace("-", " ") for s in re.split(r"[|\s]+", STATES) if s}
LEGAL = set(
    re.split(
        r"\s+",
        """inc incorporated llc ltd limited co company corp corporation gmbh ag ab bv srl spa sa lp
plc the and pty kg oy""",
    )
)
STOP = {
    "the",
    "and",
    "of",
    "for",
    "with",
    "in",
    "a",
    "an",
    "to",
    "by",
    "on",
    "or",
    "s",
    "sold",
    "only",
}
FAMILIES = {
    "electrical and appliances": r"heater|refrigerat|freezer|range|oven|cooktop|dishwasher|washer|"
    r"dryer|microwave|dehumidif|air condition|humidif|fan|fryer|cooker|blender|coffee|kettle|"
    r"toaster|iron|vacuum|lamp|light|charger|batter|power|adapter|generator|furnace|boiler|"
    r"thermostat|alarm|detector|computer|laptop|phone|speaker|grill",
    "children and toys": r"toy|doll|baby|infant|child|crib|stroller|high ?chair|bassinet|playset|"
    r"playground|swing|magnet|pajama|sleepwear|robe|nightgown|costume|kids|toddler",
    "vehicles and sport": r"vehicle|atv|utv|rov|motorcycle|bike|bicycle|scooter|snowmobile|mower|"
    r"tractor|helmet|crossbow|treestand|treadmill|kayak|golf|scuba|climbing|ski|skateboard",
    "furniture and home": r"chair|table|dresser|chest|stool|bed|mattress|sofa|bench|desk|cabinet|"
    r"rug|candle|mug|bowl|glass|ladder|blind|shade|mirror|drawer",
}


def words(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower().replace(".", "")).split()


def label_countries(values):
    """Return canonical countries, unparsed strings and whether a component was annotated."""
    found, bad = set(), []
    component = False
    for value in values:
        component |= "(" in value or "assembled" in value.lower()
        clean = re.sub(r"\([^)]*\)", "", value)
        clean = re.sub(r"(?i)\bassembled in\b|\bthe\b", " ", clean)
        if clean.strip().lower() in NAMES:
            found.add(NAMES[clean.strip().lower()])
            continue
        for part in re.split(r",|\band\b|/|&", clean):
            part = " ".join(part.split()).lower()
            if part in NAMES:
                found.add(NAMES[part])
            elif part:
                bad.append(part)
    return sorted(found), bad, component


def address_country(name):
    """Read a trailing location. City-only and missing locations remain unknown."""
    clean = re.sub(r"\([^)]*\)", " ", name)
    parts = re.split(r"(?i),?\s+of\s+|,", clean)
    if len(parts) < 2:
        return None
    tail = " ".join(words(re.sub(r"(?i)\bof\b", " ", parts[-1])))
    tail = re.sub(r"\b([a-z]) ([a-z])$", r"\1\2", tail)
    for size in (3, 2, 1):
        end = " ".join(tail.split()[-size:])
        if end in STATES:
            return "United States"
        if end in NAMES:
            return NAMES[end]
    return None


def firm_key(name):
    clean = re.sub(r"\([^)]*\)", " ", name)
    clean = re.split(r"(?i),?\s+of\s+(?!america\b)|\bd/?b/?a\b|, a division", clean)[0]
    tokens = [w for w in words(clean) if w not in LEGAL]
    return " ".join(tokens) if len("".join(tokens)) > 2 else ""


def brand_key(title):
    title = re.sub(r"^CPSC(,| and)\s*", "", title)
    match = re.match(r"(.+?)\s+(?:Expands? |Reannounces? |Announces? )?Recalls?\b", title)
    return firm_key(match[1]) if match else ""


def product_words(products):
    drop = STOP | DEMONYMS | {w for n in NAMES for w in n.split()}
    return sorted({w for p in products for w in words(p) if w not in drop and not w.isdigit()})


def split_record(raw):
    """Keep fields allowed in a model apart from the reported manufacture country."""
    inputs = {
        "id": raw["RecallID"],
        "date": raw["RecallDate"][:10],
        "title": raw["Title"],
        "products": [p["Name"] or "" for p in raw["Products"]],
        "firms": {role: [f["Name"] or "" for f in raw[field]] for role, field in ROLES.items()},
    }
    labels = {
        "id": raw["RecallID"],
        "reported": [c["Country"] or "" for c in raw["ManufacturerCountries"]],
    }
    return inputs, labels


def features(row):
    firms = row["firms"]
    return {
        "id": row["id"],
        "date": row["date"],
        "words": product_words(row["products"]),
        "brand": [k for k in [brand_key(row["title"])] if k],
        "keys": {r: sorted({firm_key(n) for n in firms[r]} - {""}) for r in ROLES},
        "places": {r: [address_country(n) for n in firms[r]] for r in ROLES},
    }


def all_keys(row):
    return {k for keys in row["keys"].values() for k in keys} | set(row["brand"])


def place_state(places, country):
    if not places:
        return "absent"
    if country in places:
        return "focus"
    if any(p and p != "United States" for p in places):
        return "other"
    return "United States" if "United States" in places else "unresolved"


def logit(p):
    return math.log(p / (1 - p))


def sigmoid(x):
    return 1 / (1 + math.exp(-max(-35, min(35, x))))


class History:
    """Link normalized names to dated labels. A notice counts once however many names match."""

    def __init__(self, rows, labels):
        self.links, self.labels = defaultdict(list), labels
        for row in rows:
            if labels[row["id"]]:
                for key in all_keys(row):
                    self.links[key].append((row["date"], row["id"]))

    def match(self, keys, before):
        return {i for key in keys for date, i in self.links.get(key, ()) if date < before}


class Model:
    """Estimate P(country in reported set) with name words, disclosures and shrunken links."""

    def __init__(self, rows, labels, country, temperature):
        self.country, self.temperature = country, temperature
        rows = [r for r in rows if labels[r["id"]]]
        truth = [country in labels[r["id"]] for r in rows]
        size = Counter(truth)
        self.prior = logit((size[True] + 1) / (len(rows) + 2))
        tokens = Counter((y, w) for r, y in zip(rows, truth, strict=True) for w in r["words"])
        self.tokens = {
            w: math.log((tokens[True, w] + 1) / (size[True] + 2))
            - math.log((tokens[False, w] + 1) / (size[False] + 2))
            for w in {w for _, w in tokens}
            if tokens[True, w] + tokens[False, w] > 1
        }
        self.states = {}
        for channel in ("manufacturer", "trade"):
            seen = Counter((y, self.state(r, channel)) for r, y in zip(rows, truth, strict=True))
            for state in ("absent", "focus", "other", "United States", "unresolved"):
                self.states[channel, state] = math.log(
                    (seen[True, state] + 0.5) / (size[True] + 2.5)
                ) - math.log((seen[False, state] + 0.5) / (size[False] + 2.5))

    def state(self, row, channel):
        places = row["places"]
        if channel == "manufacturer":
            return place_state(places["manufacturer"], self.country)
        return place_state(places["importer"] + places["distributor"], self.country)

    def predict(self, row, channels, history, before, strength):
        x = self.prior
        if "text" in channels:
            x += self.temperature * sum(self.tokens.get(w, 0) for w in row["words"])
        if "trade_place" in channels:
            x += self.states["trade", self.state(row, "trade")]
        if "maker_place" in channels:
            x += self.states["manufacturer", self.state(row, "manufacturer")]
        p, seen = sigmoid(x), set()
        for channel, keys in (
            ("brand_link", row["brand"]),
            ("trade_link", row["keys"]["importer"] + row["keys"]["distributor"]),
            ("maker_link", row["keys"]["manufacturer"]),
        ):
            if channel in channels:
                linked = history.match(keys, before) - seen
                seen |= linked
                hits = sum(self.country in history.labels[i] for i in linked)
                p = (hits + strength * p) / (len(linked) + strength)
        return min(max(p, 1e-6), 1 - 1e-6)


BASE = ("text", "brand_link", "trade_link", "trade_place")
VARIANTS = {
    "prior": (),
    "text": ("text",),
    "text+brand+trade links": ("text", "brand_link", "trade_link"),
    "no manufacturer evidence": BASE,
    "+manufacturer history": (*BASE, "maker_link"),
    "+manufacturer place": (*BASE, "maker_place"),
    "full": (*BASE, "maker_link", "maker_place"),
    "full minus text": tuple(c for c in (*BASE, "maker_link", "maker_place") if c != "text"),
    "full minus importer place": ("text", "brand_link", "trade_link", "maker_link", "maker_place"),
    "full minus all links": ("text", "trade_place", "maker_place"),
    "names only": ("text", "brand_link", "trade_link", "maker_link"),
}


def address_rule(row):
    """A US firm address implies US manufacture. Otherwise use foreign firm addresses."""
    places = {p for ps in row["places"].values() for p in ps if p}
    return ["United States"] if "United States" in places else sorted(places)


def link_rule(row, history, before, minimum, share, roles=("manufacturer", "trade", "brand")):
    """Return countries meeting the share in the first linked role that yields any."""
    keys = {
        "manufacturer": row["keys"]["manufacturer"],
        "trade": row["keys"]["importer"] + row["keys"]["distributor"],
        "brand": row["brand"],
    }
    for role in roles:
        linked = history.match(keys[role], before)
        if len(linked) >= minimum:
            counts = Counter(c for i in linked for c in history.labels[i])
            called = sorted(c for c, n in counts.items() if n / len(linked) >= share)
            if called:
                return called
    return []


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n")


def load(root):
    rows = [features(r) for r in json.loads((root / "recall-inputs.json").read_text())]
    raw = json.loads((root / "recall-labels.json").read_text())
    return rows, {r["id"]: r["reported"] for r in raw}


def canonical(reported, rows, before):
    """Parse labels dated before the cutoff. Later notices never enter the returned mapping."""
    return {r["id"]: label_countries(reported[r["id"]])[0] for r in rows if r["date"] < before}


def fetch(root):
    root.mkdir(parents=True, exist_ok=True)
    target = root / RAW
    if target.exists():
        raise SystemExit(f"Refusing to overwrite {target}")
    with urllib.request.urlopen(URL, timeout=300) as response:
        target.write_bytes(response.read())
    write_metadata(root)


def write_metadata(root):
    raw = root / RAW
    stamp = root / "recall-retrieved.txt"
    when = stamp.read_text().strip() if stamp.exists() else datetime.now(UTC).isoformat()
    dump(
        root / "recall-metadata.json",
        {"url": URL, "retrieved": when, "bytes": raw.stat().st_size, "sha256": sha(raw)},
    )


def split(root):
    raw = json.loads((root / RAW).read_text())
    raw.sort(key=lambda r: (r["RecallDate"], r["RecallID"]))
    pairs = [split_record(r) for r in raw]
    dump(root / "recall-inputs.json", [p[0] for p in pairs])
    dump(root / "recall-labels.json", [p[1] for p in pairs])
    write_metadata(root)


def log_loss(pairs):
    return -sum(math.log(p if y else 1 - p) for p, y in pairs) / len(pairs)


def tune(root):
    rows, reported = load(root)
    rows = [r for r in rows if r["date"] < TEST]
    labels = canonical(reported, rows, TEST)
    held = [r for r in rows if r["date"] >= VALIDATION and labels[r["id"]]]
    grid, rules = [], []
    for start in ("1973", "2003", "2012"):
        train = [r for r in rows if start <= r["date"] < VALIDATION]
        history = History(train, labels)
        focal = [c for c, n in Counter(c for r in train for c in labels[r["id"]]).items() if n > 99]
        for temperature in (0, 0.05, 0.1, 0.15, 0.25, 0.4, 0.6, 1.0):
            models = [Model(train, labels, c, temperature) for c in sorted(focal)]
            for strength in (0.5, 1, 2, 3, 4, 6):
                pairs = [
                    (
                        m.predict(r, VARIANTS["full"], history, VALIDATION, strength),
                        m.country in labels[r["id"]],
                    )
                    for m in models
                    for r in held
                ]
                focus = [
                    x
                    for m, i in zip(models, range(0, len(pairs), len(held)), strict=True)
                    if m.country == FOCUS
                    for x in pairs[i : i + len(held)]
                ]
                grid.append(
                    {
                        "start": start,
                        "temperature": temperature,
                        "strength": strength,
                        "loss": round(log_loss(pairs) * len(models), 5),
                        "focus_loss": round(log_loss(focus), 5),
                        "countries": len(models),
                    }
                )
        for minimum in (1, 2, 3):
            for share in (0.5, 0.67, 0.8):
                calls = [
                    (link_rule(r, history, VALIDATION, minimum, share), labels[r["id"]])
                    for r in held
                ]
                net = sum(
                    2 * len(set(a) & set(b)) / len(set(a) | set(b)) - 1 for a, b in calls if a
                )
                rules.append(
                    {"start": start, "minimum": minimum, "share": share, "net": round(net, 2)}
                )
    grid.sort(key=lambda g: (g["loss"], g["start"], g["temperature"], g["strength"]))
    rules.sort(key=lambda g: (-g["net"], g["start"], g["minimum"], g["share"]))
    dump(root / "recall-tuning.json", {"grid": grid, "rules": rules, "held": len(held)})
    print(json.dumps({"held": len(held), "model": grid[:4], "rule": rules[:4]}, indent=1))


def predictions(rows, reported, params):
    """Frozen calls see labels before 2024. Rolling calls see labels from strictly earlier dates."""
    cutoff = params["test_start"]
    train = [r for r in rows if params["start"] <= r["date"] < cutoff]
    labels = canonical(reported, train, cutoff)
    frozen = History(train, labels)
    linked = [r for r in rows if params["rule_start"] <= r["date"] < cutoff]
    rule_frozen = History(linked, canonical(reported, linked, cutoff))
    rule_rolling = History(
        linked + [r for r in rows if r["date"] >= cutoff], canonical(reported, rows, "9999")
    )
    test = [r for r in rows if r["date"] >= cutoff]
    rolling_rows = train + test
    rolling = History(rolling_rows, canonical(reported, rolling_rows, "9999"))
    counts = Counter(c for r in train for c in labels[r["id"]])
    focal = sorted(c for c, n in counts.items() if n >= params["minimum_positives"])
    models = {c: Model(train, labels, c, params["temperature"]) for c in focal}
    trained = [(all_keys(r), set(r["words"])) for r in train]
    known = {k for keys, _ in trained for k in keys}
    by_key = defaultdict(list)
    for keys, tokens in trained:
        for key in keys:
            by_key[key].append(tokens)
    result = []
    rule = (params["rule_minimum"], params["rule_share"])
    for row in test:
        keys, tokens = all_keys(row), set(row["words"])
        repeat = any(
            tokens and len(tokens & old) / len(tokens | old) >= 0.5
            for key in keys
            for old in by_key.get(key, ())
        )
        probability = {
            name: {
                c: round(m.predict(row, channels, frozen, cutoff, params["strength"]), 6)
                for c, m in models.items()
                if c == FOCUS or name in ("prior", "no manufacturer evidence", "full")
            }
            for name, channels in VARIANTS.items()
        }
        probability["full, rolling links"] = {
            FOCUS: round(
                models[FOCUS].predict(
                    row, VARIANTS["full"], rolling, row["date"], params["strength"]
                ),
                6,
            )
        }
        maker = {p for p in row["places"]["manufacturer"] if p and p != "United States"}
        result.append(
            {
                "id": row["id"],
                "date": row["date"],
                "cluster": min(keys) if keys else f"id:{row['id']}",
                "known": bool(keys & known),
                "repeat": repeat,
                "maker_named": bool(row["keys"]["manufacturer"]),
                "maker_foreign": bool(maker),
                "family": family(row["words"]),
                "calls": {
                    "always China": [FOCUS],
                    "address": address_rule(row),
                    "maker address": sorted(maker),
                    "links": link_rule(row, rule_frozen, cutoff, *rule),
                    "manufacturer links": link_rule(
                        row, rule_frozen, cutoff, *rule, roles=("manufacturer",)
                    ),
                    "importer/distributor links": link_rule(
                        row, rule_frozen, cutoff, *rule, roles=("trade",)
                    ),
                    "brand links": link_rule(row, rule_frozen, cutoff, *rule, roles=("brand",)),
                    "links, rolling": link_rule(row, rule_rolling, row["date"], *rule),
                },
                "probability": probability,
            }
        )
    return result


def family(tokens):
    text = " ".join(tokens)
    for name in ("children and toys", "vehicles and sport", "electrical and appliances"):
        if re.search(rf"\b(?:{FAMILIES[name]})", text):
            return name
    name = "furniture and home"
    return name if re.search(rf"\b(?:{FAMILIES[name]})", text) else "other"


def predict(root, params):
    rows, reported = load(root)
    out = predictions(rows, reported, params)
    candidate = root / "recall-candidate.json"
    dump(root / "recall-predictions.json", out)
    dump(
        candidate,
        {
            "parameters": params,
            "rows": len(out),
            "raw_sha256": sha(root / RAW),
            "inputs_sha256": sha(root / "recall-inputs.json"),
            "predictions_sha256": sha(root / "recall-predictions.json"),
            "code_sha256": sha(__file__),
        },
    )
    return candidate


def ratio(a, b):
    return round(a / b, 4) if b else None


def tally(row, name, country, floor=0.5):
    """Return true, called. A called value of None means unknown."""
    truth = country in row["truth"]
    if name in row["calls"]:
        call = row["calls"][name]
        return truth, (country in call if call else None)
    p = row["probability"][name][country]
    return truth, (True if p >= floor else False if p <= 1 - floor else None)


def rates(c):
    pos, neg = c["tp"] + c["fn"] + c["up"], c["tn"] + c["fp"] + c["un"]
    n = pos + neg
    out = {
        "tp": c["tp"],
        "fp": c["fp"],
        "tn": c["tn"],
        "fn": c["fn"],
        "unknown_positive": c["up"],
        "unknown_negative": c["un"],
        "coverage": ratio(n - c["up"] - c["un"], n),
        "correct_of_all": ratio(c["tp"] + c["tn"], n),
        "precision": ratio(c["tp"], c["tp"] + c["fp"]),
        "recall": ratio(c["tp"], pos),
        "false_positive_rate": ratio(c["fp"], neg),
        "specificity": ratio(c["tn"], neg),
    }
    out["balanced_accuracy"] = (
        round((c["tp"] / pos + c["tn"] / neg) / 2, 4) if pos and neg else None
    )
    return out


def outcome(truth, called):
    if called is None:
        return "up" if truth else "un"
    return ("tp" if truth else "fp") if called else ("fn" if truth else "tn")


def confusion(rows, name, country, floor=0.5):
    return rates(Counter(outcome(*tally(r, name, country, floor)) for r in rows))


def auc(pairs):
    pairs = sorted(pairs)
    pos = sum(y for _, y in pairs)
    rank, total, i = 0, 0.0, 0
    while i < len(pairs):
        j = i
        while j < len(pairs) and pairs[j][0] == pairs[i][0]:
            j += 1
        total += sum(y for _, y in pairs[i:j]) * (rank + (j - i + 1) / 2)
        rank, i = rank + j - i, j
    neg = len(pairs) - pos
    return (total - pos * (pos + 1) / 2) / (pos * neg) if pos and neg else None


def proper(rows, name, country):
    pairs = [(r["probability"][name][country], country in r["truth"]) for r in rows]
    area = auc(pairs)
    return {
        "brier": round(sum((p - y) ** 2 for p, y in pairs) / len(pairs), 4),
        "log_loss": round(log_loss(pairs), 4),
        "auc": round(area, 4) if area is not None else None,
    }


def interval(rows, first, second, metric, country=FOCUS, draws=2000):
    """Bootstrap normalized firm clusters for a paired difference, second minus first.

    Each cluster packs its counts into one integer with 16 bits per cell, so a draw is one sum.
    """
    cells = ["tp", "fp", "tn", "fn", "up", "un"]
    counts, losses, sizes = Counter(), Counter(), Counter()
    for r in rows:
        key = r["cluster"]
        sizes[key] += 1
        for i, name in enumerate((first, second)):
            if metric == "brier":
                error = r["probability"][name][country] - (country in r["truth"])
                losses[key, i] += error**2
            else:
                counts[key] += 1 << 16 * (6 * i + cells.index(outcome(*tally(r, name, country))))
    keys = list(sizes)
    size = [sizes[k] for k in keys]
    packed = [counts[k] for k in keys]
    change = [losses[k, 1] - losses[k, 0] for k in keys]

    def difference(sample):
        if metric == "brier":
            return sum(map(change.__getitem__, sample)) / sum(map(size.__getitem__, sample))
        total = sum(map(packed.__getitem__, sample))
        values = [
            rates({c: total >> 16 * (6 * i + j) & 0xFFFF for j, c in enumerate(cells)})[metric]
            for i in (0, 1)
        ]
        return None if None in values else values[1] - values[0]

    rng, index = random.Random(20261225), range(len(keys))
    estimate = difference(index)
    values = [difference(rng.choices(index, k=len(keys))) for _ in range(draws)]
    values = sorted(v for v in values if v is not None)
    return {
        "difference": round(estimate, 4),
        "low": round(values[int(0.025 * len(values))], 4),
        "high": round(values[int(0.975 * len(values)) - 1], 4),
        "clusters": len(keys),
    }


def evaluate(out, reported):
    """Join labels after the digest check and return aggregates only."""
    unparsed = Counter()
    for r in out:
        r["truth"], bad, r["component"] = label_countries(reported[r["id"]])
        r["status"] = "labelled" if r["truth"] else "unparsed" if reported[r["id"]] else "missing"
        unparsed["partly unparsed"] += bool(bad and r["truth"])
    rows = [r for r in out if r["truth"]]
    names = [*rows[0]["calls"], *rows[0]["probability"]]
    probabilistic = list(rows[0]["probability"])
    strata = {
        "known firm or brand": [r for r in rows if r["known"]],
        "novel firm and brand": [r for r in rows if not r["known"]],
        "excluding similar repeat products": [r for r in rows if not r["repeat"]],
        "manufacturer named": [r for r in rows if r["maker_named"]],
        "no foreign manufacturer address": [r for r in rows if not r["maker_foreign"]],
        "single reported country": [r for r in rows if len(r["truth"]) == 1],
        "no component annotation": [r for r in rows if not r["component"]],
        **{y: [r for r in rows if r["date"][:4] == y] for y in ("2024", "2025", "2026")},
        **{f: [r for r in rows if r["family"] == f] for f in sorted({r["family"] for r in rows})},
    }
    compact = ["address", "links", "no manufacturer evidence", "+manufacturer history", "full"]
    bins = []
    for i in range(10):
        part = [r for r in rows if min(int(r["probability"]["full"][FOCUS] * 10), 9) == i]
        if part:
            bins.append(
                {
                    "from": i / 10,
                    "n": len(part),
                    "mean_predicted": round(
                        sum(r["probability"]["full"][FOCUS] for r in part) / len(part), 3
                    ),
                    "observed": ratio(sum(FOCUS in r["truth"] for r in part), len(part)),
                }
            )
    support = Counter(c for r in rows for c in r["truth"])
    countries = {
        c: {
            "positives": support[c],
            **{n: confusion(rows, n, c) for n in ("address", "links", "full")},
            "no manufacturer evidence": confusion(rows, "no manufacturer evidence", c),
            "brier full": proper(rows, "full", c)["brier"],
            "brier prior": proper(rows, "prior", c)["brier"],
        }
        for c in sorted(rows[0]["probability"]["full"], key=lambda c: (-support[c], c))
        if support[c] >= 10
    }
    balanced = "balanced_accuracy"
    contrasts = {
        "full minus no manufacturer evidence": ("no manufacturer evidence", "full"),
        "manufacturer history alone": ("no manufacturer evidence", "+manufacturer history"),
        "manufacturer place alone": ("no manufacturer evidence", "+manufacturer place"),
        "all links": ("full minus all links", "full"),
        "importer place": ("full minus importer place", "full"),
        "product words": ("full minus text", "full"),
    }
    hidden = strata["no foreign manufacturer address"]
    return {
        "test_notices": len(out),
        "label_status": dict(Counter(r["status"] for r in out)),
        "partly_unparsed_labels": unparsed["partly unparsed"],
        "reported_country_counts": dict(sorted(support.items(), key=lambda kv: (-kv[1], kv[0]))),
        "label_sets": dict(
            Counter(
                "China only"
                if r["truth"] == [FOCUS]
                else "China and others"
                if FOCUS in r["truth"]
                else "one other"
                if len(r["truth"]) == 1
                else "several others"
                for r in rows
            )
        ),
        "component_annotated": sum(r["component"] for r in rows),
        "focus": FOCUS,
        "methods": {
            n: confusion(rows, n, FOCUS) | (proper(rows, n, FOCUS) if n in probabilistic else {})
            for n in names
        },
        "selective_80": {
            n: confusion(rows, n, FOCUS, 0.8)
            for n in ("no manufacturer evidence", "+manufacturer history", "full")
        },
        "calibration_full": bins,
        "primary": {
            "manufacturer evidence, balanced accuracy": interval(
                rows, "no manufacturer evidence", "full", balanced
            ),
            "links minus address, correct of all": interval(
                rows, "address", "links", "correct_of_all"
            ),
        },
        "links_minus_address_recall": interval(rows, "address", "links", "recall"),
        "links_minus_address_false_positive_rate": interval(
            rows, "address", "links", "false_positive_rate"
        ),
        "ablations": {
            name: {m: interval(rows, *pair, m) for m in (balanced, "brier")}
            for name, pair in contrasts.items()
        },
        "manufacturer_history_without_foreign_address": interval(
            hidden, "no manufacturer evidence", "+manufacturer history", balanced
        ),
        "strata": {
            s: {
                "n": len(part),
                "china": sum(FOCUS in r["truth"] for r in part),
                **{n: confusion(part, n, FOCUS) for n in compact},
            }
            for s, part in strata.items()
        },
        "countries": countries,
    }


def called_error(cell):
    """Error among negatives that received a call. The main rate divides by all negatives."""
    return ratio(cell["fp"], cell["fp"] + cell["tn"])


def explore(rows):
    """Comparisons added after the locked predictions were scored."""
    for r in rows:
        address, links = r["calls"]["address"], r["calls"]["links"]
        abroad = [c for c in address if c != "United States"]
        r["calls"]["foreign address, then links"] = abroad or links
        r["calls"]["foreign address, then links, then address"] = abroad or links or address
    linked = [r for r in rows if r["calls"]["links"]]
    names = ("address", "links", "no manufacturer evidence", "full")
    combined = ("foreign address, then links", "foreign address, then links, then address")
    mistakes = [r for r in linked if FOCUS in r["calls"]["links"] and FOCUS not in r["truth"]]
    return {
        "note": "Added after scoring. Descriptive only.",
        "linked": {
            "n": len(linked),
            "china": sum(FOCUS in r["truth"] for r in linked),
            **{n: confusion(linked, n, FOCUS) for n in names},
            "links minus address, correct of all": interval(
                linked, "address", "links", "correct_of_all"
            ),
        },
        "combined_rules": {n: confusion(rows, n, FOCUS) for n in combined},
        "combined_minus_address_correct_of_all": interval(
            rows, "address", combined[1], "correct_of_all"
        ),
        "called_false_positive_rate": {
            n: called_error(confusion(rows, n, FOCUS))
            for n in ("address", "maker address", "links", "manufacturer links", *combined)
        },
        "reported_country_when_links_wrongly_call_china": dict(
            Counter("; ".join(r["truth"]) for r in mistakes).most_common()
        ),
        "manufacturer_field": {
            y: {
                "n": len(part),
                "named": sum(r["maker_named"] for r in part),
                "foreign address": sum(r["maker_foreign"] for r in part),
            }
            for y in ("2024", "2025", "2026")
            for part in [[r for r in rows if r["date"][:4] == y]]
        },
    }


def score(root, reference=None):
    reference = reference or LOCK
    lock = json.loads(reference.read_text())
    paths = {
        "raw_sha256": root / RAW,
        "inputs_sha256": root / "recall-inputs.json",
        "predictions_sha256": root / "recall-predictions.json",
    }
    for field, path in paths.items():
        if sha(path) != lock[field]:
            raise SystemExit(f"{path.name} differs from {reference.name}")
    out = json.loads(paths["predictions_sha256"].read_text())
    reported = load(root)[1]
    result = {"lock": lock, "source": URL} | evaluate(out, reported)
    result["exploratory"] = explore([r for r in out if r["truth"]])
    return result


def replay(root):
    """Rebuild from the raw file. No writes to the input archive or published locks."""
    parameters = json.loads((HERE / "recall_parameters.json").read_bytes())
    if parameters != json.loads(LOCK.read_bytes())["parameters"]:
        raise ValueError("Parameters differ from locked values")
    with TemporaryDirectory() as directory:
        tmp = Path(directory)
        copyfile(root / RAW, tmp / RAW)
        split(tmp)
        predict(tmp, parameters)
        actual = score(tmp)
        # Remove all test-period labels and regenerate. Rolling models, which are
        # allowed to see strictly earlier reports, are excluded from this check.
        rows, reported = load(tmp)
        masked = {r["id"]: reported[r["id"]] if r["date"] < TEST else [] for r in rows}
        blind = predictions(rows, masked, parameters)
        frozen = json.loads((tmp / "recall-predictions.json").read_bytes())
        if not frozen:
            raise ValueError("No examples")
        for a, b in zip(frozen, blind, strict=True):
            for rec in (a, b):
                del rec["calls"]["links, rolling"]
                del rec["probability"]["full, rolling links"]
            if a != b:
                raise ValueError("Frozen estimate depends on a test-period country")
        if actual != json.loads(RESULT.read_bytes()):
            raise ValueError("Recall score changed")
        return actual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["replay", "fetch", "split", "tune", "predict", "score"])
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    if args.command == "predict":
        print(predict(args.root, json.loads((HERE / "recall_parameters.json").read_text())))
    elif args.command in ("replay", "score"):
        result = (replay if args.command == "replay" else score)(args.root)
        print(json.dumps({k: result[k] for k in ("label_status", "primary")}, indent=1))
    else:
        {"fetch": fetch, "split": split, "tune": tune}[args.command](args.root)


if __name__ == "__main__":
    main()
