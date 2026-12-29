"""Rebuild the exploratory, aggregate exhibits after replicating the locks."""

import json
import math
from collections import Counter

import objection_cadence
import objection_cargo
import objection_casters
import objection_csi
import objection_customs
import objection_dependence
import objection_evidence
import objection_exchange
import objection_forms
import objection_geometry
import objection_harbor
import objection_ledger
import objection_overlap
import objection_pairing
import objection_portal
import objection_primal
import objection_quarters
import objection_range
import objection_recover
import objection_reserve
import objection_restart
import objection_sequence
import objection_sources
import objection_supply
import objection_tubes
import objection_witness
from objection_archive import SELLERS
from objection_forms import CSI
from objection_inputs import PREFIX, old_book
from objection_release import artifact, exact

EXHIBITS = (
    "accounting",
    "allocation",
    "geometry",
    "cadence",
    "external",
    "conduct",
    "reserve",
    "cargo",
    "pairing",
    "restart",
    "tails",
)


def canonical(value):
    if isinstance(value, dict):
        return {str(k): canonical(v) for k, v in sorted(value.items(), key=lambda e: str(e[0]))}
    if isinstance(value, (list, tuple)):
        return [canonical(v) for v in value]
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("Nonfinite aggregate")
        return float(value) if value else 0.0
    if isinstance(value, (int, str)) or value is None:
        return value
    return canonical(value.item())


def compact(value, depth=0):
    """Readable nested objects, compact vectors of summary statistics."""
    line = json.dumps(value, allow_nan=False)
    if not isinstance(value, dict) or 2 * depth + len(line) <= 106:
        return line
    pad = "  " * depth
    parts = ",\n".join(
        pad + "  " + json.dumps(k) + ": " + compact(v, depth + 1) for k, v in value.items()
    )
    return "{\n" + parts + "\n" + pad + "}"


def save(work, key, report, compare):
    if key not in EXHIBITS:
        raise ValueError("Unexpected table")
    path = artifact(key)
    (work / path.name).write_text(compact(canonical(report)) + "\n")
    if compare:
        exact(work, path)
    else:
        print("Generated", path.name, flush=True)


def pooled_markets(book, inputs):
    """Reduce the public surface, retaining every scenario's cut and service ratio."""
    raw = objection_supply.markets(book, inputs)
    schedules = raw.pop("schedules")
    names = ["requests", "t", "single_fail", "worst_single_ratio", "common_ratio"]
    raw["columns"] = [*names, "cut_t", "cut_demand_t", "max_full_t", "gap_at_9pct_t"]
    raw["frontiers"] = {
        k: [v[name] for name in names]
        + [
            v["certificate"]["capacity_t"],
            v["certificate"]["demand_t"],
            v["call_1"]["covered_t"],
            v["call_0.09"]["gap_t"],
        ]
        for k, v in schedules.items()
    }
    raw["details"] = {
        k: schedules[k] for k in ("csi", "bulk", "native", "production", "bulk_clarified")
    }
    raw["max_check_error_t"] = max(v["max_check_error_t"] for v in schedules.values())
    return raw


def claims(book, held, first, inputs, table, verified):
    ledger = objection_ledger.ledger(book, table)
    ledger.pop("slab_buyers")
    documents = objection_evidence.survey(book, first, inputs)
    buyers = documents.pop("buyers")
    documents["csi"] = buyers[CSI]
    documents["buyer_history_over_5_3mt"] = sum(x["past_over_5_3mt"] for x in buyers.values())

    _, replies, _ = inputs
    rows = [
        (r, c, replies[c.doc])
        for r, c in book.pairs()
        if c.doc in replies and r.doc in inputs[0] and c.seller == SELLERS[0]
    ]
    documents["nucor_slab"] = {
        "current": dict(Counter(o.current or "blank" for r, c, o in rows)),
        "timing_ship_make_transit": dict(
            Counter(f"{o.ship}/{o.make}/{o.transit}" for r, c, o in rows)
        ),
        "all_four_checks": sum(
            o.ref == r.doc and o.share == 0.6 and o.substitute and o.current != "YES"
            for r, c, o in rows
        ),
    }
    return {
        "anchors": verified,
        "ledger": ledger,
        "sensitivity": objection_overlap.challenge(book, inputs, table),
        "march": objection_overlap.second_vintage(book, held),
        "forms": documents,
        "continuation": objection_evidence.follow_on(book, inputs),
    }


def timing(book, inputs, source):
    sets = {
        k: objection_supply.orders(book, inputs, market)
        for k, market in (
            ("csi", "csi"),
            ("native", "native"),
            ("positive_on_record", "bulk"),
            ("production_denial", "production"),
        )
    }
    targets = objection_quarters.volumes(source)
    csi = objection_quarters.challenge(sets["csi"], source)
    priority = objection_quarters.competitive_markets(book, inputs, source)
    dual = {"csi": csi["quarterly"], **priority}
    return {
        "market": pooled_markets(book, inputs),
        "csi": csi,
        "priority": priority,
        "direct_optimization": objection_primal.independent(sets, targets, dual),
        "hearing": objection_csi.hearing(book, inputs, source),
    }


def layouts(book, inputs, source):
    return {
        "gauges": objection_geometry.evidence(book, inputs),
        "routing": objection_geometry.sensitivity(book, inputs, source),
        "opposed": objection_witness.reversals(book, inputs, source),
        "benchmark": objection_witness.benchmark(book, inputs, source),
        "fixed": objection_witness.fixed_tests(book, inputs, source),
    }


def additional(root, work, book, inputs, trade, compare):
    folder = root / PREFIX
    source = folder / "us-quarters.json"
    save(work, "pairing", objection_pairing.study(folder, book, inputs, trade), compare)
    report, cells = objection_cargo.analyze(root, source)
    report["sequence"] = objection_sequence.investigate(book, inputs, source, cells)
    report["capacity"] = objection_range.investigate(book, inputs, source)
    save(work, "cargo", report, compare)


def rebuild(root, work, compare=True):
    folder = root / PREFIX
    source = folder / "us-quarters.json"
    book = old_book(work)
    anchors, ids = objection_sources.validate(folder, book)
    first = objection_forms.get_forms(book, folder / "forms.tar.xz")
    inputs = objection_recover.recover(book, first, folder / "second.tar.xz")
    held = old_book(work, reveal=True)
    save(
        work,
        "accounting",
        claims(book, held, first, inputs, folder / "table.xlsx", anchors),
        compare,
    )
    save(work, "allocation", timing(book, inputs, source), compare)
    save(work, "geometry", layouts(book, inputs, source), compare)
    save(
        work,
        "cadence",
        {
            "casters": objection_casters.investigation(book, inputs, source),
            "schedules": objection_cadence.study(book, inputs, source),
        },
        compare,
    )
    del first, held
    episodes = objection_portal.episodes(root)
    harbor = objection_harbor.investigation(root, episodes)
    reserve = objection_reserve.investigate(book, inputs, source, episodes, harbor)
    reserve["exchange"] = objection_exchange.investigate(
        book, inputs, source, reserve["production"]
    )
    save(work, "reserve", reserve, compare)
    trade = objection_customs.archives(root)
    additional(root, work, book, inputs, trade, compare)
    del inputs
    save(
        work,
        "external",
        {
            "portal": objection_portal.check(episodes, ids),
            "tubes": objection_tubes.investigate(book, folder, episodes),
            "customs": objection_customs.check(book, episodes, trade),
        },
        compare,
    )
    del book
    joint_report = {}
    save(
        work,
        "conduct",
        {
            "dependence": objection_dependence.run(root, work, episodes, joint_report),
            "discovery": objection_tubes.decision_changes(root, episodes),
        },
        compare,
    )
    save(work, "restart", objection_restart.combined(folder), compare)
    save(work, "tails", joint_report, compare)
