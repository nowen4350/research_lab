"""Offline descriptive evidence. No fitting, outcomes after 2021, or guessed supplier capacity."""

import json
from collections import Counter
from datetime import date
from pathlib import Path
from typing import NamedTuple

FILE = Path(__file__).with_name("trade_signal_prior.json")
RELEASE = date(2026, 1, 22)
TRAIN = (2019, 2020, 2021)
HISTORY = (2018, *TRAIN)


class Base(NamedTuple):
    year: int
    us_kg: int
    other_kg: int
    us_dollars: int


def band(u, a):
    if u * 20 < u + a:
        return "below_5"
    if u * 5 < u + a:
        return "5_to_below_20"
    return "at_least_20"


def tabulate(data):
    """Construct sufficient counts by END year and pre-loss US weight share only."""
    from trade_signal_events import event, exposed

    counts = {
        str(year): {b: Counter() for b in ("below_5", "5_to_below_20", "at_least_20")}
        for year in HISTORY
    }
    for year in HISTORY:
        for k, m in data[year - 1].items():
            if not exposed(m) or m.gap:
                continue
            group = band(m.us.kg, m.kg)
            c = counts[str(year)][group]
            current = data[year].get(k)
            r = event(m, current)
            c["eligible"] += 1
            c["known_us"] += int(r.loss is not None)
            c["loss"] += int(r.loss is True)
            if not r.loss:
                continue
            if r.change is None:
                # Nonnegative missing mass cannot undo the gain already observed.
                change = current.kg - m.kg
                c["rise_partial"] += int(change > 0)
                c["half_partial"] += int(2 * change >= r.fall)
                c["full_partial"] += int(change >= r.fall)
                continue
            c["weighed_losses"] += 1
            c["rise"] += int(r.change > 0)
            c["half"] += int(2 * r.change >= r.fall)
            c["full"] += int(r.change >= r.fall)
            if year + 1 in TRAIN:
                c = counts[str(year + 1)][group]
                name = "retain" if r.change >= r.fall else "catch_up"
                after = data[year + 1].get(k)
                c[name + "_eligible"] += 1
                if after and not after.gap:
                    c[name + "_observed"] += 1
                    c[name] += int(after.kg - m.kg >= r.fall)
    return counts


def interval(yes, observed, possible):
    """Worst assignments for missing observations. No sampling or identification claim."""
    if not 0 <= yes <= observed <= possible:
        raise ValueError("Invalid nested denominators")
    return {
        "yes": yes,
        "observed": observed,
        "possible": possible,
        "rate": yes / observed if observed else None,
        "bounds": [yes / possible, (yes + possible - observed) / possible] if possible else [0, 1],
    }


def summarize(c):
    n, known, d, measured = (c[k] for k in ("eligible", "known_us", "loss", "weighed_losses"))
    if not n or not 0 <= measured <= d <= known <= n:
        raise ValueError("No eligible observations or invalid counts")
    if not c["full"] <= c["half"] <= c["rise"] <= measured:
        raise ValueError("Non-nested coverage counts")
    # Every unobserved US outcome might itself be a loss. This also enlarges the denominator.
    possible_losses = d + n - known
    result = {
        "loss": interval(d, known, n),
        **{
            k + "_given_loss": interval(c[k], measured, possible_losses)
            for k in ("rise", "half", "full")
        },
        "loss_and_less_than_half": interval(measured - c["half"], known - d + measured, n),
        **{
            k: interval(c[k], c[k + "_observed"], c[k + "_eligible"])
            for k in ("catch_up", "retain")
        },
    }
    for k in ("rise", "half", "full"):
        row = result[k + "_given_loss"]
        partial = c[k + "_partial"]
        if not 0 <= partial <= d - measured:
            raise ValueError("Invalid partial count")
        row["already_met_with_missing_weights"] = partial
        if possible_losses:
            row["bounds"][0] = (c[k] + partial) / possible_losses
    short = result["loss_and_less_than_half"]
    short["bounds"][1] = (possible_losses - c["half"] - c["half_partial"]) / n
    return result


def evidence(as_of: date, base: Base | None = None, *, retrospective=False, include_pilot=False):
    """Pool closed training years. Flag historical reconstruction before release.

    With a base, give only pre-loss, fully weighed flows from a completed year on the
    original China menu. Rate matching uses US weight share in that year. Without
    one, report the unconditional menu prior. No product or supplier rows are required.
    """
    if type(as_of) is not date or any(type(f) is not bool for f in (retrospective, include_pilot)):
        raise ValueError("Use datetime.date and a Boolean reconstruction flag")
    if as_of < RELEASE and not retrospective:
        raise ValueError("BACI V202601 had not been released")
    group = None
    if base is not None:
        if (
            not isinstance(base, Base)
            or any(type(v) is not int for v in base)
            or not 2017 <= base.year < as_of.year
            or base.us_kg < 10_000
            or base.other_kg < 0
            or base.us_dollars < 100_000
        ):
            raise ValueError("Supply an eligible, complete base from a closed year")
        group = band(base.us_kg, base.other_kg)
    data = json.loads(FILE.read_text())
    if set(data) != {str(y) for y in HISTORY}:
        raise ValueError("Unexpected training years")
    window = HISTORY if include_pilot else TRAIN
    years = [y for y in window if y < as_of.year and (base is None or y <= base.year)]
    if not years:
        raise ValueError("No closed training years")
    counts = Counter()
    for y in years:
        cells = data[str(y)]
        for c in [cells[group]] if group else cells.values():
            counts.update(c)
    return {
        "as_of": as_of.isoformat(),
        "release": RELEASE.isoformat(),
        "historical_reconstruction": as_of < RELEASE,
        "training_outcome_years": [y for y in years if y in TRAIN],
        "pilot_2018_included": 2018 in years,
        "pre_loss_us_weight_share_percent": group or "pooled",
        "units": "China HS6-year. Net third-country shipments. Missing-label bounds only.",
        "rates": summarize(counts),
        "qualified_substitute_bounds": [0, 1],
    }
