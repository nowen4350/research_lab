"""Trace dated country evidence. Keep component, ownership and trade paths separate."""

import argparse
import json
import re
from dataclasses import dataclass
from datetime import date
from fractions import Fraction
from pathlib import Path

from iran import plain
from pypdf import PdfReader

HERE = Path(__file__).parent
DATE = "2026-12-25"
RELATIONS = {"consolidated_by", "reported_group"}
ROLES = {"manufacturer", "exporter"}
LEADS = {
    "brand",
    "shared_counsel",
    "shared_name",
    "patent",
    "trademark",
    "aggregate_share",
    "agreement_with",
    "minority_investor",
    "capability",
    "candidate",
}
COUNTRIES = {"reported_manufacture", "declared_origin", "jurisdiction"}
# The evidence date marks a dated report, never a promise of continuous ownership.


@dataclass(frozen=True)
class Edge:
    subject: str
    relation: str
    obj: str
    dated: str
    source: str
    scope: str


def load(name):
    return json.loads((HERE / name).read_bytes())


def graph(records):
    known = records["sources"]
    chains = []
    for row in records["edges"]:
        e = Edge(*row)
        if not e.scope or e.source not in known or not e.subject or not e.obj:
            raise ValueError("Incomplete evidence")
        if e.relation not in RELATIONS | ROLES | LEADS | COUNTRIES:
            raise ValueError("Unknown role")
        if e.relation in COUNTRIES and not re.fullmatch("[A-Z]{2}", e.obj):
            raise ValueError("Country field must be a code")
        date.fromisoformat(e.dated)
        chains.append(e)
    return chains


def trace(edges, subject, country, until=DATE, age=None):
    """Walk only grammatical sequences with a common research cutoff.

    A path is a dated research lead. Group links are not vote percentages and
    a path through reports from different dates does not confirm simultaneity.
    """
    if not re.fullmatch("[A-Z]{2}", country) or (age is not None and age < 0):
        raise ValueError("Use a two-letter country and nonnegative lookback")
    now = date.fromisoformat(until)
    active = {}
    for e in edges:
        elapsed = (now - date.fromisoformat(e.dated)).days
        if elapsed >= 0 and (age is None or elapsed <= age):
            active.setdefault(e.subject, []).append(e)
    support = []
    stopped = []
    others = []

    def visit(node, path, seen):
        for edge in active.get(node, []):
            if edge.obj in seen:
                continue
            chain = [*path, edge]
            steps = [x.relation for x in chain]
            item = {
                "via": steps,
                "nodes": [subject] + [x.obj for x in chain],
                "dates": [x.dated for x in chain],
                "sources": [x.source for x in chain],
            }
            if edge.relation == "jurisdiction" or (not path and edge.relation in COUNTRIES):
                if not any(step in RELATIONS for step in steps):
                    item["channel"] = steps[0] if not path else steps[0] + "_jurisdiction"
                else:
                    item["channel"] = (steps[0] + "_" if steps[0] in ROLES else "") + "group_link"
                item["different_report_dates"] = len(set(item["dates"])) > 1
                (support if edge.obj == country else others).append(item)
            elif edge.relation in RELATIONS or (not path and edge.relation in ROLES):
                visit(edge.obj, chain, seen | {edge.obj})
            else:
                stopped.append(item)

    visit(subject, [], {subject})
    return {
        "subject": subject,
        "country": country,
        "cutoff": until,
        "target_channels": sorted({x["channel"] for x in support}),
        "target_paths": support,
        "other_countries": others,
        "stop_at": stopped,
        "unobserved_inputs": "unknown",
    }


def component_summary(record, country):
    """Evaluate every documented alternative. No weighting by actual production."""
    versions = record["variants"]
    if not versions or any("assembly" not in option for option in versions):
        raise ValueError("Missing scenario")
    inputs = [
        sorted(k for k, parts in o.items() if k != "assembly" and country in parts)
        for o in versions
    ]

    def coverage(hits):
        return "all" if all(hits) else "some" if any(hits) else "unreported"

    counts = [o["compressor"].count(country) for o in versions if "compressor" in o]
    return {
        "ruling_origin": record["origin"],
        "assembly": sorted({s["assembly"] for s in versions}),
        "assembly_match": coverage([s["assembly"] == country for s in versions]),
        "named_inputs": coverage(inputs),
        "by_variant": inputs,
        "compressors_per_unit": [min(counts), max(counts)]
        if len(counts) == len(versions)
        else None,
    }


def rulings(data, country, until=DATE):
    cutoff = date.fromisoformat(until)
    return {
        key: component_summary(record, country)
        for key, record in data.items()
        if date.fromisoformat(record["date"]) <= cutoff
    }


def product_tests(models):
    """Check dimensional plausibility of the displayed count and mass independently."""
    lb = Fraction(45359237, 100000000)
    items = {}
    for model in models:
        n = model["pieces"]
        net = lb * model["net_lb10"] / 10
        shipping = lb * model["ship_lb10"] / 10
        charge = lb * model["r32_oz10"] / 160
        if not (0 < charge < net < shipping and n > 0):
            raise ValueError("Unit or SKU error")
        indicated = Fraction(model["kg"], n)
        items[model["id"]] = {
            "kg_per_displayed_count": round(float(indicated), 4),
            "kg_net": round(float(net), 4),
            "kg_shipping": round(float(shipping), 4),
            "vs_net_pct": round(float(100 * (indicated / net - 1)), 4),
            "vs_shipping_pct": round(float(100 * (indicated / shipping - 1)), 4),
            "r32_per_unit_kg": round(float(charge), 6),
            "r32_if_all_complete_kg": round(float(charge * n), 5),
        }
    return items


def verify(root, data, docs):
    """Match anchors to ruling copies. The interpretation still needs human review."""
    for key, x in data.items():
        text = plain(root / f"{key}.html").casefold()
        stamp = date.fromisoformat(x["date"]).strftime("%b %d, %Y").casefold()
        if stamp not in text or not all(y.casefold() in text for y in x["anchors"]):
            raise ValueError(f"Reread {key}")
    spec = PdfReader(root / "durastar.pdf")
    a = spec.pages[0].extract_text()
    b = " ".join(spec.pages[3].extract_text().split())
    for model in docs["models"]:
        if model["id"] not in a:
            raise ValueError("Missing spec")
    for name, values in [
        ("net_lb10", "Net Weight"),
        ("ship_lb10", "Shipping Weight"),
        ("r32_oz10", "Refrigerant Charge"),
    ]:
        pair = " ".join(str(m[name] / 10) for m in docs["models"])
        if pair not in b.split(values, 1)[1][:65]:
            raise ValueError("Check product units")
    issuer = " ".join(PdfReader(root / "guarantees.pdf").pages[4].extract_text().split())
    if "PT Jaya Refrigeration Equipment 100% 印尼" not in issuer:
        raise ValueError("Check issuer")
    cert = plain(root / "jaya-audit.html").lower()
    if "jaya refrigeration" not in cert or "manufacture of household air" not in cert:
        raise ValueError("Check certification")
    notices = json.loads((root / "recall-cpsc-all.json").read_bytes())
    (hit,) = [x for x in notices if str(x["RecallNumber"]).replace("-", "") == "25320"]
    if {c["Country"] for c in hit["ManufacturerCountries"]} != {"China", "Thailand"}:
        raise ValueError("Changed recall disclosure")


def run(root=None):
    data = load("processes.json")
    docs = load("routes.json")
    prior = load("../leverage/relationships.json")
    firms = load("../leverage/companies.json")
    edges = graph(docs)
    for e in edges:
        if e.source == "report":
            a, b = e.subject, e.obj
            k = e.relation
            if k in {"minority_investor", "reported_group"}:
                k = "equity_interest"
            if k == "manufacturer":
                a, b, k = "gd", "recall", "named_manufacturer"
            if k == "agreement_with":
                a, b, k = "fee", "cg", "buyer_group"
            if not any((x["from"], x["relation"], x["to"]) == (a, k, b) for x in prior["edges"]):
                raise ValueError("Upstream link changed")
    if not any(
        q["child"] == "KUKA Robotics Corporation"
        and q["jurisdiction"] == "CN"
        and q["relation"] == "IS_ULTIMATELY_CONSOLIDATED_BY"
        for q in firms["registry"]
    ):
        raise ValueError("Recheck jurisdiction")
    if root:
        verify(root, data, docs)
    cases = rulings(data, "CN")
    foreign = [v for v in cases.values() if v["ruling_origin"] != "CN"]
    subjects = ["km", "cc", "25-320", *[x["id"] for x in docs["models"]]]
    return {
        "rulings": cases,
        "outside_china": {
            "cases": len(foreign),
            "all_variants": sum(v["named_inputs"] == "all" for v in foreign),
            "some_variants": sum(v["named_inputs"] == "some" for v in foreign),
            "compressor_every_variant": sum(
                bool(x and x[0] > 0) for x in [v["compressors_per_unit"] for v in foreign]
            ),
        },
        "selected": {x: trace(edges, x, "CN") for x in subjects},
        "mass_checks": product_tests(docs["models"]),
        "counsel_fanout": {c["seed"]: c["exact"] for c in firms["counsel"]},
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("subject", nargs="?", default="DRPTHP09Y32351A")
    p.add_argument("--country", default="CN", help="two-letter code")
    p.add_argument("--until", default=DATE)
    p.add_argument("--lookback", type=int, help="maximum age of cited reports, in days")
    p.add_argument("--file", type=Path, help="role graph in the format of routes.json")
    a = p.parse_args()
    if a.subject == "rulings":
        if a.lookback is not None or a.file:
            p.error("Use --until for the ruling cases")
        value = rulings(load("processes.json"), a.country, a.until)
    else:
        docs = json.loads(a.file.read_bytes()) if a.file else load("routes.json")
        edges = graph(docs)
        if not any(x.subject == a.subject for x in edges):
            p.error("Use a subject ID from the evidence file")
        value = trace(edges, a.subject, a.country, a.until, a.lookback)
    print(json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
