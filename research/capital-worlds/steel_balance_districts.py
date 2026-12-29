"""Refine the same 87 group losses without switching the denominator or selected months."""

import json
from collections import Counter, defaultdict
from fractions import Fraction

import duckdb
from steel_balance_census import CN, CONS, ORIGINS, WORLD, read_report
from steel_balance_trade import MONTHS, TIN, changes, is_offset
from trade_forecast_data import check, tag


def load(folder, reports, series, totals):
    districts = dict(json.loads((folder / "dist_i.json").read_bytes())["data"])
    check(len(districts) == len(set(districts.values())) == 44, "District coverage")
    rows = {}
    sums = Counter()

    def cells(name):
        q = dict(reports["utosteel_" + name + ".json"], district=list(districts))
        data = read_report(folder, "uto_geo_" + name + ".json", q, ORIGINS, districts=districts)
        ref = totals if name == "annual" else series
        same = Counter()
        out = {}
        for (t, h, c, f, k), v in data.items():
            check(f == CONS and c in (WORLD, CN), "Quantity for consumption")
            same[t, h, c, f] += v
            out[t, h, k, c] = v
        times = {int(t) for t in q["time"]}
        check(dict(same) == {k: v for k, v in ref.items() if k[0] in times}, "National control")
        check(
            all(v <= out.get((t, h, k, WORLD), 0) for (t, h, k, c), v in out.items() if c == CN),
            "China exceeds total",
        )
        return out

    for year in range(2019, 2027):
        block = cells(str(year))
        check(rows.keys().isdisjoint(block), "Overlapping districts")
        rows.update(block)
        for (t, h, k, c), v in block.items():
            sums[t // 100, h, k, c] += v
    annual = cells("annual")
    check(dict(sums) == annual, "District annual control")
    return rows, dict(
        monthly_fields=len(rows),
        annual_fields=len(sums),
        monthly_controls=len(series),
        annual_controls=len(totals),
        districts=len(districts),
    )


def finer(rows, cross):
    by = defaultdict(Counter)
    for (t, h, d, c), v in rows.items():
        by[t][cross[h], h, d, 0 if c == CN else 1] += v
    for t in MONTHS[12:]:
        y = int("20" + tag(t))
        diff = by[y].copy()
        diff.subtract(by[y - 100])
        delta = defaultdict(dict)
        for gr, h, d, z in diff:
            if z:
                cn = diff[gr, h, d, 0]
                delta[gr][h, d] = (-cn, diff[gr, h, d, 1] - cn)
        yield y, delta


def lower(pairs, loss, gain):
    """Smallest co-located overlap after all possible within-group netting.

    Given x and y surviving each fine cell's netting, sum min(x,y) is
    the minimum over subsets S of x on S plus y outside S. Interchange
    the two minima. Hold the subset fixed and first cancel x on S, y
    outside S. Keep only nondominated pairs of sums as S is built.
    """
    cancel_l = sum(a for a, _ in pairs) - loss
    cancel_g = sum(b for _, b in pairs) - gain
    check(min(loss, gain, cancel_l, cancel_g) >= 0, "Net quantities exceed gross amounts")
    common = sorted(((a, b) for a, b in pairs if a and b), reverse=True)
    if not common:
        return 0

    def remaining(a, b):
        return max(0, a - cancel_l) + max(0, b - cancel_g)

    left, right = map(sum, zip(*common, strict=True))
    best = min(remaining(left, 0), remaining(0, right))
    frontier = {(0, 0)}
    for a, b in common:
        if best == 0:
            return 0
        left -= a
        right -= b
        # All completions pay at least the partial cost. Assigning the
        # entire suffix to either side gives two feasible upper limits.
        options = {(x + a, y) for x, y in frontier} | {(x, y + b) for x, y in frontier}
        frontier = set()
        least = None
        for x, y in sorted(options):
            if (least is None or y < least) and remaining(x, y) < best:
                least = y
                frontier.add((x, y))
                best = min(best, remaining(x + left, y), remaining(x, y + right))
    return best


def flexible(pairs):
    """Maximum conserving code OR district, checked against a cut in the same graph."""
    source, sink = "source", "sink"
    arcs = {}
    cap = sum(a for a, _ in pairs.values()) + 1
    for (h, d), (a, b) in pairs.items():
        start, finish = ("left", h, d), ("right", h, d)
        if a:
            arcs[source, start] = a
            arcs[start, ("code", h)] = arcs[start, ("district", d)] = cap
        if b:
            arcs[finish, sink] = b
            arcs[("code", h), finish] = arcs[("district", d), finish] = cap
    # Use residual paths. A greedy local pair can block two other pairs.
    edges = defaultdict(dict)
    for (u, v), weight in arcs.items():
        edges[u][v] = weight
        edges[v][u] = 0
    value = 0
    while True:
        prev = {source: None}
        queue = [source]
        for u in queue:
            for v, w in edges[u].items():
                if w and v not in prev:
                    prev[v] = u
                    queue.append(v)
            if sink in prev:
                break
        if sink not in prev:
            break
        v = sink
        path = []
        while v != source:
            path.append((prev[v], v))
            v = prev[v]
        step = min(edges[u][v] for u, v in path)
        for u, v in path:
            edges[u][v] -= step
            edges[v][u] += step
        value += step
    net = Counter()
    cut = 0
    for (u, v), w in arcs.items():
        flow = edges[v][u]
        check(0 <= flow <= w and w == flow + edges[u][v], "Arc capacity")
        net[u] += flow
        net[v] -= flow
        if u in prev and v not in prev:
            cut += w
    check(value == cut and net == Counter({source: value, sink: -value}), "Flow or cut certificate")
    return value


def match(pairs, label, *, net_first=False):
    groups = defaultdict(lambda: [0, 0])
    for (h, d), (a, b) in pairs.items():
        key = {"code": h, "district": d, "hs6": h[:6], "hs6_district": (h[:6], d)}[label]
        groups[key][0] += a if net_first else max(0, a)
        groups[key][1] += b if net_first else max(0, b)
    return sum(max(0, min(a, b)) for a, b in groups.values())


def refine(src, loss, gain):
    """L and G are net over the parent. D and B are gross at code × district."""
    pairs = {k: (max(0, a), max(0, b)) for k, (a, b) in src.items() if a > 0 or b > 0}
    check(
        loss > 0
        and gain > 0
        and sum(a for a, _ in src.values()) == loss
        and sum(b for _, b in src.values()) == gain,
        "Parent change",
    )
    m = min(loss, gain)
    same = sum(min(a, b) for a, b in pairs.values())
    result = dict(parent=m, lower=lower(pairs.values(), loss, gain), same=min(m, same))
    for k in ("district", "code", "hs6", "hs6_district"):
        result[k] = min(m, match(src, k))
        result["net_" + k] = min(m, match(src, k, net_first=True))
    result["either"] = min(m, flexible(pairs))
    check(
        0
        <= result["lower"]
        <= result["same"]
        <= min(result["district"], result["code"], result["hs6_district"])
        and max(result["district"], result["code"]) <= result["either"] <= m
        and max(result["code"], result["hs6_district"]) <= result["hs6"]
        and result["hs6_district"] <= result["district"],
        "Nesting",
    )
    result.update(zero=int(same == 0), full=int(same >= m), parents=1)
    return result


def aggregate(rows, cross, national):
    totals = defaultdict(Counter)
    monthly = []
    chosen = 0
    for (t, parts), group in zip(finer(rows, cross), national, strict=True):
        keep = is_offset(group)
        chosen += keep
        month = Counter()
        check(parts.keys() <= group.keys(), "Unknown parent type")
        for k, (cn, gain) in group.items():
            src = parts[k]
            check(
                (sum(a for a, _ in src.values()), sum(b for _, b in src.values())) == (-cn, gain),
                "District changes",
            )
            contribution = dict(
                loss=max(0, -cn),
                gross_fine_loss=sum(max(0, a) for a, _ in src.values()),
                gross_fine_matched=sum(max(0, min(a, b)) for a, b in src.values()),
            )
            if cn < 0 < gain:
                contribution.update(refine(src, -cn, gain))
            scope = "selected" if keep else "other"
            totals[scope].update(contribution)
            if keep:
                month.update(contribution)
                if k in TIN:
                    totals["coatings"].update(contribution)
                    totals["tinplate" if k == "C29" else "chromium"].update(contribution)
                else:
                    totals["other_products"].update(contribution)
                if not 202107 <= t <= 202206:
                    totals["outside_chromium_transition"].update(contribution)
        if keep:
            monthly.append(month)
    z = totals["selected"]
    check(chosen == 11 and len(national) == 82 and z["parent"] > 0, "Same events")
    check(totals["coatings"] + totals["other_products"] == +z, "Two sectors must exhaust total")
    leave_one = [Fraction(z["same"] - v["same"], z["loss"] - v["loss"]) for v in monthly]
    return dict(
        selected=chosen,
        other=len(national) - chosen,
        same_drop_one_pct=[float(round(100 * p, 4)) for p in (min(leave_one), max(leave_one))],
        by_scope={k: dict(v) for k, v in totals.items()},
    )


def recount(folder, cross, summary):
    """Independent aggregate check from the raw JSON, reusing only the HTS map.

    Shift dates forward instead of a lag over sparse reports. Use named
    locked documents only and disable extension discovery and spill.
    """
    known = [str(folder / f"uto_geo_{year}.json") for year in range(2019, 2027)]
    cfg = {
        "threads": 1,
        "memory_limit": "500MB",
        "max_temp_directory_size": "0B",
        "autoinstall_known_extensions": False,
        "autoload_known_extensions": False,
    }
    with duckdb.connect(":memory:", config=cfg) as db:
        db.execute("CREATE TABLE groupset(h VARCHAR PRIMARY KEY, g VARCHAR)")
        db.executemany("INSERT INTO groupset VALUES (?, ?)", list(cross.items()))
        db.execute(
            """CREATE TEMP TABLE fact AS
    SELECT strptime(x.time_id,'%B %Y') AS m,left(x.commodities_label,10) AS h,
           x.district_label AS d,
    x.countries_label='China' AS cn,try_cast(x."Quantity 1 (Cons)" AS BIGINT) AS qty
    FROM (SELECT unnest(data) x FROM read_json_auto(?,maximum_object_size=67108864))""",
            [known],
        )
        fields = db.execute("SELECT count(*), sum(qty is null) FROM fact").fetchone()
        check(fields == (summary["checks"]["monthly_fields"], 0), "SQL field count")
        observed = db.execute("""
WITH changes AS (
    SELECT *,qty AS amount FROM fact
    UNION ALL
    SELECT m+interval '1 year',h,d,cn,qty,-qty FROM fact
), fine AS (
    SELECT m,g,h,d, sum(if(cn, -amount,0)) AS loss,sum(if(cn,-amount,amount)) AS gain
    FROM changes JOIN groupset USING(h)
    WHERE m BETWEEN '2020-01-01' AND '2026-10-01' GROUP BY ALL
), broad AS (
    SELECT m,g,sum(loss) AS L,sum(gain) AS GAIN_OTHER, sum(greatest(0,least(loss,gain))) AS both_max
    FROM fine GROUP BY ALL
), chosen AS (
    SELECT m FROM broad GROUP BY m HAVING sum(L)>0 AND sum(GAIN_OTHER)>=sum(L)
)
SELECT count(distinct m), sum(greatest(0,L)), sum(greatest(0,least(L,GAIN_OTHER))),
       sum(greatest(0,least(L,GAIN_OTHER,both_max))),
       sum(greatest(0,least(L,GAIN_OTHER,both_max))) FILTER(g='C29' OR g='C29A')
FROM broad JOIN chosen USING(m)
""").fetchone()
    groups = summary["by_scope"]
    sel = groups["selected"]
    check(
        observed
        == (
            summary["selected"],
            sel["loss"],
            sel["parent"],
            sel["same"],
            groups["coatings"]["same"],
        ),
        "Independent SQL recount",
    )


def study(folder, reports, series, totals, cross, current, screen):
    rows, checks = load(folder, reports, series, totals)
    result = aggregate(rows, cross, changes(current))
    for key, part in (("selected", "selected_all_steel"), ("coatings", "selected_two_coatings")):
        comp = result["by_scope"][key]
        check(
            comp["loss"] == screen[part]["loss_kg"]
            and comp["parent"] == screen[part]["matched_kg_by_max_prior_months"]["0"],
            "Original net denominator",
        )
    summary = {"checks": checks, **result}
    recount(folder, cross, summary)
    return summary
