"""Reverse the screen. Select third markets by import reporting, before taking changes."""

import json
from collections import Counter, defaultdict
from decimal import Decimal
from math import ceil

from soy_annual import dimensions, reconcile, trade
from soy_customs import by_country, harmonize, national
from soy_inputs import manifest, verify
from soy_routes import BR, CN, US, delta, require, tonnes
from soy_shipping import bounds, brazil, dates

YEARS = (2024, 2025)
WORLD = 0
ORIGINS = (US, BR)


def survey(folder):
    data, estimated, count, gaps = {}, set(), 0, 0
    for y in YEARS:
        china = trade(folder, CN, y)[0]
        for i in (WORLD, *ORIGINS):
            obj = json.loads((folder / f"world-{i}-{y}.json").read_bytes(), parse_float=Decimal)
            rows = obj["data"]
            require(not obj["error"] and 0 < len(rows) == obj["count"] < 500, "Truncation")
            seen = set()
            for r in rows:
                j = r["reporterCode"]
                require(
                    j > 0
                    and j not in seen
                    and r["partnerCode"] == i
                    and r["typeCode"] == "C"
                    and r["freqCode"] == "A"
                    and int(r["period"]) == y
                    and r["cmdCode"] == "120190"
                    and r["aggrLevel"] == 6
                    and r["flowCode"] == "M"
                    and r["isOriginalClassification"]
                    and r["classificationCode"] in {"H4", "H5", "H6"}
                    and r["primaryValue"] > 0
                    and r["customsCode"] == "C00"
                    and r["partner2Code"] == r["motCode"] == 0,
                    "Import screen",
                )
                seen.add(j)
                count += 1
                kg = r["netWgt"]
                if not kg:
                    gaps += 1
                    continue
                require(kg > 0, "Negative import")
                if j == CN:
                    require(kg == (china[i] if i else sum(china.values())), "China mirror")
                if j in {CN, 97, 490}:
                    continue
                data[j, i, y] = kg
                if r["isNetWgtEstimated"]:
                    estimated.add((j, i, y))
            require(CN in seen, "China missing")
    return data, estimated, count, gaps


def common(data, blocked, sources):
    """Positive, present on each requested leg, both years. No imputed zeros."""
    return {
        j
        for j, _, _ in data
        if all((j, i, y) in data and (j, i, y) not in blocked for i in sources for y in YEARS)
    }


def exporters(folder):
    mdic = by_country(
        folder,
        [r for r in brazil(folder) if 202310 <= r.first.year * 100 + r.first.month <= 202512],
    )
    us = {
        p: national(folder, p)[0]
        for p in [202310, 202311, 202312] + [100 * y + m for y in YEARS for m in range(1, 13)]
    }

    def window(y, months):
        return dates(y - 1, 13 - months, 12 - months) if months else dates(y)

    out = {}
    for months in range(4):
        shifted = {}
        for y in YEARS:
            start, end = window(y, months)
            totals = Counter()
            for p, row in us.items():
                if start.year * 100 + start.month <= p <= end.year * 100 + end.month:
                    totals.update(row)
            shifted[US, y] = harmonize(totals)
            shifted[BR, y] = harmonize(bounds(mdic, (start, end))[0])
        out[months] = shifted
    return out


def match(received, sent, focus):
    """Maximum common-buyer overlap. Missing origin comparisons stay open."""
    a, b = focus
    possible = 0
    for j in sent[a].keys() | sent[b].keys():
        if j == CN:
            continue
        x, y = sent[a].get(j, 0), -sent[b].get(j, 0)
        possible += max(0, min(x, y, received[a].get(j, x), -received[b].get(j, -y)))
    return possible


def displacement(a, b, w, u, v, z):
    """US gains replacing Brazilian losses at one importer.

    Pad the smaller demand pool to max(w,z) with entries or exits only.
    Pigeonhole lower bound even if all other origins can change. Upper
    bound keeps US and Brazilian common volumes. Units within this buyer.
    """
    require(min(a, b, u, v) >= 0 and w >= a + b and z >= u + v, "Buyer pool")
    return max(0, b + u - max(w, z)), max(0, min(u - a, b - v))


def retained(changes, gaining, declining):
    """Force common quantities to stay. Match all gains to falls plus net entries."""
    up = sum(max(x, 0) for x in changes.values())
    down = sum(max(-x, 0) for x in changes.values())
    x, y = max(0, changes[gaining]), max(0, -changes[declining])
    return max(0, x + y - max(up, down)), min(x, y)


def incompatible(minima, caps):
    missed = [max(low - high, 0) for low, high in zip(minima, caps, strict=True)]
    return [sum(x > 0 for x in missed), tonnes(sum(missed))]


def origins(folder, data):
    """Reconcile all origins for the sign-independent common panel."""
    panel = common(data, set(), [WORLD, *ORIGINS])
    groups = defaultdict(list)
    rows = 0
    for name in manifest("receivers"):
        if not name.startswith("buyer-panel-"):
            continue
        obj = json.loads((folder / name).read_bytes(), parse_float=Decimal)
        require(not obj["error"] and 0 < len(obj["data"]) == obj["count"] < 500, "Buyer truncation")
        for r in obj["data"]:
            groups[r["reporterCode"], int(r["period"])].append(r)
            rows += 1
    require(set(groups) == {(j, y) for j in panel for y in YEARS}, "Receiver selection")
    values = {}
    flagged = set()
    for (j, y), series in groups.items():
        v, _, s = reconcile(dimensions(series, j, y), y, "M")
        if s["estimated"]:
            flagged.add(j)
        require(
            all(v[i] == data[j, i, y] for i in ORIGINS)
            and abs(sum(v.values()) - data[j, WORLD, y]) <= Decimal("0.01"),
            "Alternate query",
        )
        values[j, y] = v
    return {j: delta(*(values[j, y] for y in YEARS)) for j in panel}, flagged, rows


def compute(folder):
    for group in ("receivers", "shipping", "customs", "annual"):
        verify(folder, manifest(group))
    data, estimated, count, gaps = survey(folder)
    detailed, flagged, rows = origins(folder, data)
    series = exporters(folder)
    exports = series[0]
    shifts = [{i: delta(*(x[i, y] for y in YEARS)) for i in ORIGINS} for x in series.values()]
    sent = shifts[0]
    un = {i: delta(*(trade(folder, i, y)[0] for y in YEARS)) for i in ORIGINS}
    china = delta(*(trade(folder, CN, y)[0] for y in YEARS))
    cap = min(-china[US], china[BR], -sent[US][CN], sent[BR][CN])
    require(cap > 0, "China direction")

    def diff(i, markets):
        return {j: data[j, i, 2025] - data[j, i, 2024] for j in markets}

    def share(i, markets):
        def ppm(row):
            return round(10**6 * sum(row[j] for j in markets) / (sum(row.values()) - row[CN]))

        return [ppm(exports[i, y]) for y in YEARS]

    def broad(excluded):
        received = {}
        output = {}
        for i, name in zip(ORIGINS, ("US", "Brazil"), strict=True):
            group = common(data, excluded, [i])
            d = diff(i, group)
            received[i] = d
            output[name] = [
                len(group),
                *share(i, group),
                tonnes(sum(d.values())),
                tonnes(sum(sent[i].get(j, 0) for j in group)),
            ]
        output["overlap_open"] = tonnes(min(cap, match(received, sent, ORIGINS)))
        return output

    def report(excluded):
        group = sorted(common(data, excluded, [WORLD, *ORIGINS]))
        require(
            group
            and all(
                data[j, US, y] + data[j, BR, y] <= data[j, WORLD, y] for j in group for y in YEARS
            ),
            "Incomplete markets",
        )
        values = {i: diff(i, group) for i in (WORLD, *ORIGINS)}
        emitted = {i: {j: sent[i].get(j, 0) for j in group} for i in ORIGINS}

        cuts = [
            displacement(*(data[j, i, y] for y in YEARS for i in (US, BR, WORLD))) for j in group
        ]
        fixed = [retained(detailed[j], US, BR) for j in group]
        high = sum(x for _, x in cuts)
        require(high == sum(x for _, x in fixed), "Same maximum")
        require(high == match(values, values, ORIGINS), "Exchange bounds")

        def verified(x):
            return [
                max(0, min(values[US][j], -values[BR][j], x[US].get(j, 0), -x[BR].get(j, 0)))
                for j in group
            ]

        mutual = verified(emitted)
        floors = [x for x, _ in fixed]
        require(sum(mutual) == match(values, emitted, ORIGINS), "Both ledgers")

        def pair(focus):
            return [tonnes(match(x, x, focus)) for x in (values, emitted)] + [
                tonnes(match(values, emitted, focus))
            ]

        return {
            "markets": len(group),
            "US_coverage_ppm": share(US, group),
            "Brazil_coverage_ppm": share(BR, group),
            "import_change_US_BR_world": [tonnes(sum(values[i].values())) for i in (US, BR, WORLD)],
            "export_change_US_BR": [tonnes(sum(emitted[i].values())) for i in ORIGINS],
            "US_up_BR_down": pair(ORIGINS),
            "receiver_floor_one_net_exit_or_entry": tonnes(sum(x for x, _ in cuts)),
            "fix_common_floor": tonnes(sum(x for x, _ in fixed)),
            "complete_without_estimates": len(set(group) - flagged),
            "unmatched_shift_0_to_3": [incompatible(floors, verified(s)) for s in shifts],
            "using_UN_exporters": incompatible(floors, verified(un)),
            "allow_other_turnover": incompatible([x for x, _ in cuts], mutual),
            "positive_joint_markets": sum(x > 0 for x in mutual),
            "joint_without_largest": tonnes(sum(mutual) - max(mutual)),
            "BR_up_US_down": pair((BR, US)),
        }

    def china_limits(y):
        left, right = (trade(folder, CN, p)[0] for p in (y - 1, y))
        loose = displacement(
            left[BR], left[US], sum(left.values()), right[BR], right[US], sum(right.values())
        )
        kept = retained(delta(left, right), BR, US)
        require(0 <= loose[0] <= kept[0] <= kept[1] == loose[1], "US to Brazil")
        common_other = sum(
            min(left[k], right[k]) for k in (left.keys() & right.keys()) - set(ORIGINS)
        )
        require(max(0, kept[0] - common_other) == loose[0], "Other origins")
        return {
            "floor_fixedfloor_cap": [tonnes(q) for q in (loose[0], *kept)],
            "common_other": tonnes(common_other),
            "zero_at_ppm": ceil(kept[0] * 10**6 / common_other)
            if not loose[0] and common_other
            else None,
        }

    return {
        "unit": "tonnes, 2025 less 2024. Positive imports in both years outside China.",
        "rows": count,
        "additional_origin_rows": rows,
        "China_US_to_Brazil": {str(y): china_limits(y) for y in (2018, 2025)},
        "missing_kg": gaps,
        "single_columns": [
            "markets",
            "2024 non-China export ppm",
            "2025 ppm",
            "import change",
            "export change",
        ],
        "overlap_open": "US up, Brazil down. Both China margins. Untested legs unrestricted.",
        "before_import_checks": tonnes(min(cap, match({i: {} for i in ORIGINS}, sent, ORIGINS))),
        "single": broad(set()),
        "single_measured": broad(estimated),
        "unmatched": (
            "Markets and tonnes with receiver minimum above joint cap. "
            "Shift both export series earlier."
        ),
        "pair_columns": ["importers", "exporters", "both (before China cap)"],
        "both": report(set()),
        "measured_routes": report({key for key in estimated if key[1]}),
        "measured_all": report(estimated),
    }
