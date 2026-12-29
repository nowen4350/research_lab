"""Link official exposure and outcomes to frozen pairs. Never refit a ranking here."""

from collections import Counter
from decimal import Decimal
from statistics import fmean

from retaliation_data import CA, CN
from retaliation_observations import outcome
from retaliation_score import join, menu, rate
from trade_signal_data import US


def dollars(data, maps, records):
    """Accounting only. A partial HS6 can have anywhere from zero to all US dollars exposed."""
    rows = join(records, maps, "both")
    tags = {r["hs"]: r for r in rows}
    main = {r["hs"] for r in menu(rows, "both")}
    physical = {r["hs"] for r in menu(rows, "both", strict=True)}
    out = {}
    for label in ("feb", "mar", "both"):
        items = maps[label]
        chosen = {k for k, cell in items.items() if cell["listed"]}

        def summary(keys, chosen=chosen, items=items):
            observed = [k for k in sorted(chosen & keys) if (CN, 2024, k, US) in data]
            values = {k: Decimal(data[CN, 2024, k, US]["primaryValue"]) for k in observed}
            return {
                "groups": len(chosen & keys),
                "us_observed": len(observed),
                "no_world": sum((CN, 2024, k, 0) not in data for k in chosen & keys),
                "all_dollars": round(sum(values.values())),
                "full_line_dollars": round(sum(v for k, v in values.items() if items[k]["all"])),
                "largest": round(max(values.values(), default=0)),
            }

        out[label] = {
            "listed": summary(chosen),
            "main": summary(main),
            "physical": summary(physical),
            "outside_mapping": summary(chosen - tags.keys()),
            **{
                kind: summary({k for k, r in tags.items() if r["kind"] == kind})
                for kind in ("made", "farm", "mine", "other")
            },
        }
    return out


def run_pair(data, buyer, pair, interval, mode="main"):
    return tuple(outcome(data, buyer, k, *interval, mode) for k in pair)


def contrast(sample):
    """All pairs in the sample have both outcomes observed in the given interval."""
    n = len(sample)
    labels = ("loss", "rise", "half", "full", "short", "outside_up")
    results = {"complete": n}
    for i, title in enumerate(("target", "control")):
        results[title] = {k: sum(int(values[i][k]) for pair, values in sample) for k in labels}
    for k in ("loss", "full", "short"):
        gains = sum(int(a[k] and not b[k]) for pair, (a, b) in sample)
        losses = sum(int(b[k] and not a[k]) for pair, (a, b) in sample)
        results[k] = {
            "target_only": gains,
            "control_only": losses,
            "difference": rate(gains - losses, n),
        }
    heads = Counter(k[0][:4] for k, _ in sample)
    results.update(headings=len(heads), largest_heading=max(heads.values(), default=0))
    return results


def interval(data, buyer, pairs, dates, mode="main"):
    selected = []
    unavailable = Counter()
    for pair in pairs:
        status = run_pair(data, buyer, pair, dates, mode)
        if any(isinstance(v, str) for v in status):
            reasons = [v for v in status if isinstance(v, str)]
            unavailable[
                next(
                    k
                    for k in (
                        "small",
                        "missing_world",
                        "missing_us",
                        "missing_weight",
                        "inconsistent",
                    )
                    if k in reasons
                )
            ] += 1
        else:
            selected.append((pair, status))
    summary = contrast(selected)
    summary.update(pairs=len(pairs), unavailable=dict(unavailable))
    for k in ("loss", "full"):
        gap = summary["target"][k] - summary["control"][k]
        missed = len(pairs) - len(selected)
        summary[k]["all_pair_extremes"] = [
            rate(gap - missed, len(pairs)),
            rate(gap + missed, len(pairs)),
        ]
    return summary


def annual(data, buyer, pairs, items):
    test = ([2024], [2025])
    earlier = ([2023], [2024])
    first = interval(data, buyer, pairs, test)
    result = {"test": first, "earlier": interval(data, buyer, pairs, earlier)}
    for mode in ("zero", "unestimated", "alt", "any_size"):
        result[mode] = interval(data, buyer, pairs, test, mode)
    result["whole"] = interval(data, buyer, [p for p in pairs if items[p[0]]["all"]], test)
    panel = []
    for pair in pairs:
        a, b = (run_pair(data, buyer, pair, t) for t in (earlier, test))
        if not any(isinstance(r, str) for r in (*a, *b)):
            panel.append((pair, a, b))
    result["balanced"] = {
        "earlier": contrast([(pair, a) for pair, a, b in panel]),
        "test": contrast([(pair, b) for pair, a, b in panel]),
    }
    return result


def resolution(data, buyer, codes):
    """Compare independent granularities only where all twelve reports are present."""
    tab = Counter()
    for year in (2024, 2025):
        for k in sorted(codes):
            for partner in (0, US):
                tab["groups"] += 1
                year_obs = data.get((buyer, year, k, partner))
                if year_obs is None:
                    continue
                tab["annual_rows"] += 1
                monthly = [data.get((buyer, 100 * year + m, k, partner)) for m in range(1, 13)]
                if any(r is None for r in monthly):
                    continue
                tab["all_months"] += 1
                y = Decimal(year_obs["primaryValue"])
                x = sum(Decimal(r["primaryValue"]) for r in monthly)
                tab["value_within_1pct"] += int(abs(x - y) * 100 <= y)
                if not year_obs["netWgt"] or not all(r["netWgt"] for r in monthly):
                    continue
                tab["known_weights"] += 1
                y = Decimal(year_obs["netWgt"])
                x = sum(Decimal(r["netWgt"]) for r in monthly)
                tab["mass_within_1kg"] += int(abs(x - y) <= 1)
                tab["mass_within_1pct"] += int(abs(x - y) * 100 <= y)
    return dict(tab)


def predictive(data, buyer, pairs, records):
    """Preselected, overlapping product sample. Full scores are conditional on observed losses."""
    frozen = records["2023"]
    index = {r["hs"]: r for r in frozen["predictions"][str(buyer)]}
    observations = []
    for pair in pairs:
        after = run_pair(data, buyer, pair, ([2024], [2025]))
        if any(isinstance(v, str) for v in after):
            continue
        for k, state in zip(pair, after, strict=True):
            observations.append((index[k], state))
    c = Counter()
    for y in ("2019", "2020", "2021"):
        for v in frozen["training"][y].values():
            c.update(v)

    def brier(rows, task, keys, ref):
        ys = [r[task] for _, r in rows]

        def error(values):
            if not ys:
                return None
            return round(fmean((v - y) ** 2 for v, y in zip(values, ys, strict=True)), 7)

        return {
            "n": len(ys),
            "positive": sum(ys),
            "pool": error([ref] * len(ys)),
            **{k: error([r[k] for r, _ in rows]) for k in keys},
        }

    return {
        "loss": brier(observations, "loss", ("loss",), c["loss"] / c["known_us"]),
        "full": brier(
            [p for p in observations if p[1]["loss"]],
            "full",
            ("coverage", "band_prior", "local_full"),
            c["full"] / c["weighed_losses"],
        ),
    }


def descriptive(data, records, maps):
    """A separate census of listed products. Never treat it as additional controls."""
    r = join(records, maps, "both")
    results = {}
    for label in ("feb", "mar"):
        for kind in ("made", "mine", "farm"):
            rows = [x for x in r if x["kind"] == kind and maps[label][x["hs"]]["listed"]]
            if not rows:
                continue
            counts = Counter()
            for x in rows:
                event = outcome(data, CN, x["hs"], [2024], [2025])
                if isinstance(event, str):
                    counts[event] += 1
                else:
                    counts["known"] += 1
                    counts.update({k: int(v) for k, v in event.items() if type(v) is bool})
            results[label + "_" + kind] = {"listed": len(rows), **counts}
    return results


def report(data, records, maps, pairs):
    years = {}
    models = {}
    for label, positions in pairs.items():
        buyer = CA if label.startswith("ca") else CN
        items = maps["canada" if buyer == CA else "both"]
        years[label] = annual(data, buyer, positions, items)
        if label.endswith("signals"):
            models[label] = predictive(data, buyer, positions, records)
    months = {}
    for case in ("feb", "mar"):
        part = [p for p in pairs["cn"] if maps[case][p[0]]["listed"]]
        years[case] = annual(data, CN, part, maps[case])
        monthly = {}
        for label, window in [("jan", [1]), ("mar", [3]), ("jun_oct", list(range(6, 11)))]:
            a, b = ([y * 100 + m for m in window] for y in (2024, 2025))
            monthly[label] = interval(data, CN, part, (a, b))
        months[case] = monthly
    return {
        "dollars": dollars(data, maps, records),
        "annual": years,
        "predictive": models,
        "listed_sensitivity": descriptive(data, records, maps),
        "monthly": months,
        "monthly_totals": resolution(data, CN, {k for p in pairs["cn"] for k in p}),
    }
