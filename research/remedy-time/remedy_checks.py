"""Exploratory diagnostics. Preserve the predeclared comparisons and the failed searches."""

import argparse
from datetime import date, timedelta
from fractions import Fraction as F
from itertools import combinations, product
from math import ceil, floor
from pathlib import Path
from statistics import mean

from bounds import THRESHOLD, all_pairs, difference, verdict, window
from frame import HERE, load, read, require
from pypdf import PdfReader
from quarter_tables import anchors, archived
from remedy_score import SCENARIOS, compare, percent, run

ROUTES = {
    "ford-main": "22V825",
    "lock": "22V411",
    "bronco-letter": "22V825",
    "bronco-alert": "22V825",
    "bronco-s2": "22V825",
    "bronco-s4": "22V825",
    "revisit": "23V165",
    "revisit-wait": "23V165",
    "revisit-go": "23V165",
    "revisit-note": "23V165",
    "impact": "22V928",
    "lightbar": "23V418",
    "truck": "23V801",
    "camera": "24V718",
    "wiper-first": "24V456",
    "wiper-later": "24V456",
    "trim-first": "24V457",
    "trim-later": "24V457",
    "ocean": "24V623",
    "ocean-stop": "24V623",
    "ocean-early": "24V865",
    "handles": "24V466",
    "pump": "24V499",
    "r1": "24V827",
    "headlamp": "25V085",
    "headlamp-wait": "25V085",
    "highway": "25V585",
    "signals": "25V387",
    "cluster": "24V757",
    "seat": "24V962",
}
INPUTS = {
    "ford-main": 47046,
    "wiper-first": 11688,
    "wiper-later": 11688,
    "trim-first": 11383,
    "trim-later": 12150,
    "revisit": 1651,
    "camera": 27185,
    "bronco-s2": 44009,
    "bronco-s4": 44234,
    "handles": 8204,
    "pump": 7545,
    "r1": 5128,
    "headlamp": 17260,
    "highway": 24214,
    "signals": 27882,
    "ocean": 7745,
    "ocean-early": 7745,
    "cluster": 14163,
    "seat": 22883,
    "impact": 1226,
    "lightbar": 16375,
    "truck": 5118,
}


def audit_documents(root, codes, frame):
    docs = read(HERE / "routes-files.json")["documents"]
    require(set(docs) == set(ROUTES) and set(ROUTES.values()) == codes, "scope of remedy files")
    for key, n in INPUTS.items():
        if key not in {"bronco-s2", "bronco-s4", "trim-first"}:
            require(n == frame[ROUTES[key]]["population"], "population cross-check")
    for key, d in docs.items():
        require(f"-{ROUTES[key]}-" in d["url"] and d["checks"], "campaign label")
        if root:
            path = archived(root / "routes", key, d)
            anchors(path, d)
            if key in INPUTS:
                text = PdfReader(path).pages[0].extract_text()
                require(f"{INPUTS[key]:,}" in text, "population on first page")
    terms = read(HERE / "search.json")["queries"]
    require(len(terms) == 18 and sum(q["total"] for q in terms) == 9, "paper search")
    print(len(docs), "route records,", sum(len(d["checks"]) for d in docs.values()), "anchors")


def limits(selected, frame, codes, **kwargs):
    out = {}
    for k in codes:
        rows = selected.get(k, [])
        # Check the ordered-window hypothesis required by the attainment theorem.
        for a, b in combinations(rows, 2):
            latest = max(a["end"], a["filed"]) if kwargs.get("timing") == "late" else a["end"]
            require(a["done"] == b["done"] or latest < min(b["end"], b["filed"]), "separated rows")
        bounds, kind = window(frame[k], rows, **kwargs)
        require(kind not in {"invalid", "conflict"}, "reconcile adverse records")
        out[k] = bounds
    return out


def pooled(spans, pairs, frame):
    groups = {}
    by_software = {}
    all_gaps = []
    for a, b in pairs:
        g = difference(spans[a], spans[b])
        groups.setdefault(frame[a]["manufacturer"], []).append(g)
        by_software.setdefault(a, []).append(g[0])
        all_gaps.append(g)
    require(sorted(map(len, groups.values())) == [2, 2, 2], "three groups")
    choices = list(product(*groups.values()))
    require(len(choices) == 8 and len(by_software) == 4, "overlap")
    return dict(
        mean_low=percent(mean(x for x, _ in all_gaps)),
        mean_high=percent(mean(y for _, y in all_gaps)),
        equal_updates_low=percent(mean(mean(t) for t in by_software.values())),
        one_per_maker_low=percent(min(mean(g[0] for g in pick) for pick in choices)),
        without_low={
            key: percent(mean(g[0] for k, cases in groups.items() if k != key for g in cases))
            for key in groups
        },
    )


def need(span_left, span_right, n, m):
    """One exact observation. Preserve the uncertainty on the opposite side."""
    x, y = span_left
    p, q = span_right
    return dict(
        left_highest_fail=floor((p + THRESHOLD) * n),
        left_lowest_clear=floor((q + THRESHOLD) * n) + 1,
        right_highest_clear=ceil((x - THRESHOLD) * m) - 1,
        right_lowest_fail=ceil((y - THRESHOLD) * m),
    )


def incremental(campaign, rows, span):
    """Sharp new share since receipt. The denominator stays fixed."""
    n = campaign["population"]
    require(all(r["population"] == n for r in rows), "stable population")
    require(
        all(min(r["end"], r["filed"]) > campaign["received"] for r in rows),
        "growth needs reports strictly later than receipt",
    )
    smallest = min((r["done"] for r in rows), default=n)
    return max(F(0), span[0] - F(smallest, n)), span[1]


def after_receipt(pairs, frame, selected, spans):
    # The predeclared score is on levels. This additional estimand permits
    # any unobserved initial count consistent with the dated series.
    growth = {k: incremental(frame[k], selected.get(k, []), spans[k]) for p in pairs for k in p}
    reduced = [difference(spans[a], spans[b])[0] for a, b in pairs if a != "24V827"]
    require(len(reduced) == 5, "remove one prefiled remedy")
    return dict(
        growth={a + "/" + b: compare(growth[a], growth[b]) for a, b in pairs},
        means=pooled(growth, pairs, frame),
        exclude_prefiled_low=percent(mean(reduced)),
        exclude_prefiled_clear=sum(lo > THRESHOLD for lo in reduced),
    )


def prior_caps(frame, selected, lock):
    """Upper bounds for new work, even if the comparator did nothing."""
    baseline = limits(selected, frame, {"24V865"}, day=0)["24V865"][0]
    late = limits(selected, frame, {"24V865"}, day=0, timing="late")["24V865"][0]
    n = frame["24V865"]["population"]
    require(n == INPUTS["ocean-early"] and (baseline * n).denominator == 1, "early Ocean")
    checks = {}
    for name, code, prior in [
        ("end", "24V865", int(baseline * n)),
        ("late", "24V865", int(late * n)),
        # Conditional interpretation of the 24V827 Part 573 report, page 1.
        ("r1_account", "24V827", INPUTS["r1"]),
    ]:
        size = frame[code]["population"]
        require(0 <= prior <= size, "prior completions")
        ceiling = F(size - prior, size)
        checks[name] = dict(
            pairs=[p["left"] + "/" + p["right"] for p in lock["pairs"] if p["left"] == code],
            prior=prior,
            remaining=size - prior,
            max_lead_pp=percent(ceiling),
            rules_out_ten=ceiling <= THRESHOLD,
        )
    return checks


def date_at(frame, k):
    return (date.fromisoformat(frame[k]["received"]) + timedelta(days=180)).isoformat()


def rework(n, c, s, f):
    """Unique effective units outside a second-check list, plus successful rechecks."""
    require(0 <= f <= s <= n and 0 <= c <= n, "invalid cohort")
    return [max(0, c - s) + f, min(c, n - s) + f]


def runs(days):
    spans = []
    for d in days:
        if not spans or d > spans[-1][1] + 1:
            spans.append([d, d])
        else:
            spans[-1][1] = d
    return spans


def deadlines(selected, frame, pairs, **params):
    """Explore each integer deadline in the first two years. Changes are
    possible only at dates that can tighten or relax a one-sided bound.
    """
    codes = {k for pair in pairs for k in pair}
    days = {"clears": [], "open": [], "fails": []}
    for day in range(731):
        values = {k: window(frame[k], selected[k], day=day, **params)[0] for k in codes}
        label = all_pairs([verdict(difference(values[a], values[b])) for a, b in pairs])
        days[label].append(day)
    return {label: runs(ds) for label, ds in days.items()}


def baseline_at_year(selected, frame, pairs):
    codes = {k for pair in pairs for k in pair}
    year = limits(selected, frame, codes, day=365)
    return after_receipt(pairs, frame, selected, year)["growth"]


def proof_rows(selected, frame, pairs, spans):
    """Export integer bounds in lock order for the Lean application check."""
    codes = {k for pair in pairs for k in pair}
    start = limits(selected, frame, codes, day=223)
    end = limits(selected, frame, codes, day=476)
    data = []
    for a, b in pairs:
        n, m = frame[a]["population"], frame[b]["population"]
        keyed = [
            spans[a][0] * n,
            spans[a][1] * n,
            spans[b][0] * m,
            spans[b][1] * m,
            start[a][0] * n,
            end[b][1] * m,
        ]
        require(all(k.denominator == 1 for k in keyed), "integer certificate counts")
        data.append(
            dict(
                pair=a + "/" + b,
                n=n,
                m=m,
                receipt=[int(k) for k in keyed[:4]],
                window=[int(k) for k in keyed[4:]],
                decision=verdict(difference(spans[a], spans[b])),
            )
        )
    return data


def reconcile(previous, population, rate, tolerance):
    """Whole units and basis points. These are alternative ways of
    reconciling reports, not simultaneous estimates or error counts.
    """
    require(
        0 < previous <= population and 0 < rate <= rate + tolerance <= 10000, "coverage margins"
    )
    cap = rate + tolerance
    maximum = population * cap // 10000
    return dict(
        earlier=previous,
        population=population,
        rate_bp=rate,
        tolerance_bp=tolerance,
        max_count=maximum,
        min_absent=max(0, previous - maximum),
        min_population=ceil(F(10000 * previous, cap)),
        min_tolerance_bp=max(0, ceil(F(10000 * previous, population)) - rate),
    )


def ocean_records(root, selected):
    docs = read(HERE / "review-files.json")["documents"]
    require(set(docs) == {"owners", "trustee", "service"}, "review file set")
    require(docs["trustee"]["format"] == docs["owners"]["format"] == "excerpt", "text captures")
    require(docs["service"]["format"] == "pdf", "service bulletin")
    if root:
        for k, d in docs.items():
            path = archived(root.parent / "review-v1", k, d)
            anchors(path, d)
    quoted = next(v["text"] for v in docs["trustee"]["checks"] if "%" in v["text"])
    require(quoted == "approximately 86%", "trustee estimate")
    rate = int(quoted.split()[1].removesuffix("%")) * 100
    row = next(r for r in selected["24V623"] if r["end"] == "2025-03-31")
    return reconcile(row["done"], row["population"], rate, 50)


def analyze(root=None):
    sample, lock = load()
    archive = read(HERE / "reports.json")
    official = read(HERE / "agency.json")
    first = run(sample, lock, archive, official)
    archive = archive | official["tables"]
    require(first == read(HERE / "results.json"), "changed primary results")
    selected = {k: archive[v]["rows"] for k, v in first["audit"]["chosen"].items()}
    frame = sample["campaigns"]
    codes = set(first["intervals"])
    audit_documents(root, codes, frame)
    pairs = [(p["left"], p["right"]) for p in lock["pairs"] if p["group"] == "primary"]
    means = {
        case: pooled(limits(selected, frame, codes, **params), pairs, frame)
        for case, params in SCENARIOS.items()
    }
    spans = limits(selected, frame, codes)
    requests = {}
    for a, b in pairs:
        if first["pairs"][a + "/" + b]["receipt"]["decision"] == "open":
            requests[a + "/" + b] = dict(
                left_at=date_at(frame, a),
                right_at=date_at(frame, b),
                **need(spans[a], spans[b], frame[a]["population"], frame[b]["population"]),
            )
    require(len(requests) == 1, "primary unresolved pairs")

    def count(code, side):
        units = spans[code][side] * frame[code]["population"]
        require(units.denominator == 1, "expected whole units")
        return int(units)

    populations = [INPUTS[k] for k in ("ford-main", "bronco-s2", "bronco-s4")]
    ford = {str(n): percent(F(count("22V825", 1), n) - spans["22V411"][0]) for n in populations}
    trim = {
        str(INPUTS[k]): percent(spans["24V718"][0] - F(count("24V457", 1), INPUTS[k]))
        for k in ("trim-first", "trim-later")
    }
    require(INPUTS["trim-later"] - INPUTS["trim-first"] == 767, "amendment")
    waves = {}
    for day in ("2023-12-31", "2024-03-31"):
        c, f = [
            next(v["done"] for v in selected[k] if v["end"] == day) for k in ("22V825", "23V165")
        ]
        waves[day] = dict(
            original=c, second=f, units=rework(INPUTS["ford-main"], c, INPUTS["revisit"], f)
        )
    q_end = {v["end"]: v["done"] for v in selected["22V825"]}
    jump = q_end["2024-06-30"] - q_end["2024-03-31"]
    return dict(
        means=means,
        ocean=ocean_records(root, selected),
        proof_rows=proof_rows(selected, frame, pairs, spans),
        deadlines={
            k: deadlines(selected, frame, pairs, **SCENARIOS[k])
            for k in ["receipt", "notice", "late"]
        },
        one_year_growth=baseline_at_year(selected, frame, pairs),
        requests=requests,
        bronco_upper=ford,
        trim_lower=trim,
        rework=waves,
        bronco_change=jump,
        prior_caps=prior_caps(frame, selected, lock),
        after_receipt=after_receipt(pairs, frame, selected, spans),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    require(analyze(args.check) == read(HERE / "diagnostics.json"), "sensitivity")
    print("Six specifications, one open pair, two recheck margins, three Ocean records")
