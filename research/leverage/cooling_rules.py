"""Registered screen for air conditioner descriptions. Keep award details private."""

import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
OTHER = HERE.parent / "production-graph"
PREDICTION = (
    "Across the two windows together, at least one other brand adds a lead, "
    "and no eligible award has a qualifying listed model."
)
LOCKED = [
    HERE / "cooling-protocol.md",
    HERE / "cooling_rules.py",
    HERE / "models.json",
    OTHER / "vintages.py",
    OTHER / "treasury_inputs.py",
    OTHER / "brand-fields.sql",
]
PSC = "4120"
MONTHS = (10, 4)  # start inclusive in the prior year, end exclusive in the fiscal year
EXCLUDE = re.compile(
    r"\b(?:ACCESSOR\w*|PARTS?|REPAIRS?|RENTALS?|LEAS\w*|SERVICE\w*|MAINT\w*|"
    r"COMPATIB\w*|SUPPORT|FILTERS?|WARRANT\w*|TRAIN\w*|EQUIVAL\w*|EQUAL|NOT|NO|"
    r"REMOV\w*|CANCEL\w*|DISPOS\w*|OPTION\w*|REPLAC\w*)\b"
)
EQUIPMENT = re.compile(r"\b(?:AIR CONDITION\w*|WINDOW AC|WINDOW A C|BTU\w*|MINI SPLIT\w*)\b")
PLACEBOS = ("FAKESPLITVX", "UNREALCHILLX")
CONTROLS = ("LG", "DAIKIN", "TRANE", "FRIEDRICH")


def normal(s):
    return re.sub("[^A-Z0-9]+", " ", (s or "").upper()).strip()


def has(s, token):
    return f" {normal(token)} " in f" {normal(s)} "


def model_pattern(token):
    # Allow punctuation and spacing inside a full model but no extra alphanumerics.
    return r"(?<![A-Z0-9])" + r"[^A-Z0-9]*".join(normal(token).replace(" ", "")) + r"(?![A-Z0-9])"


def screen(rows, models):
    """Rows of (award, labels, description), already restricted to eligible awards."""
    brands = (*models, *CONTROLS, *PLACEBOS)
    compiled = {
        brand: re.compile("|".join(model_pattern(m) for m in keys))
        for brand, keys in models.items()
    }
    name, desc, hit = ({b: set() for b in brands} for _ in range(3))
    raw, qualified = set(), set()
    for key, labels, detail in rows:
        plain = normal(detail)
        excluded = EXCLUDE.search(plain)
        for b in brands:
            if has(labels, b):
                name[b].add(key)
            if has(plain, b):
                desc[b].add(key)
                if EQUIPMENT.search(plain) and not excluded:
                    hit[b].add(key)
        # Do not require a brand, or redundant words about the machine, for a model.
        if any(rx.search((detail or "").upper()) for rx in compiled.values()):
            raw.add(key)
            if not excluded:
                qualified.add(key)
    extra = {b: hit[b] - name[b] for b in brands}
    lead = set().union(*(extra[b] for b in models if b != "Midea")) - name["Midea"]
    return {
        "by_brand": {b: [len(d[b]) for d in (name, desc, hit, extra)] for b in brands},
        "other_brand_awards": len(lead),
        "model_any": len(raw),
        "model_qualifies": len(qualified),
    }


def decision(periods):
    if set(periods) != {"2025", "2026"}:
        raise ValueError("Missing period")
    if any(not v["eligible"] for v in periods.values()):
        raise ValueError("Empty population")
    if any(v["by_brand"][b][2] for v in periods.values() for b in PLACEBOS):
        raise ValueError("Placebo triggered")
    adds = any(v["other_brand_awards"] for v in periods.values())
    no_model = not any(v["model_qualifies"] for v in periods.values())
    return {"adds": adds, "no_model": no_model, "passes": adds and no_model}


def lock():
    return {
        "prediction": PREDICTION,
        "prediction_sha256": hashlib.sha256(PREDICTION.encode()).hexdigest(),
        "sha256": {
            f"{f.parent.name}/{f.name}": hashlib.sha256(f.read_bytes()).hexdigest() for f in LOCKED
        },
    }


if __name__ == "__main__":
    print(json.dumps(lock(), indent=2))
