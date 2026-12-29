"""Compose only aggregates after validating the four sealed designs."""

from retaliation_audit import diagnostics
from retaliation_availability import available
from retaliation_blocks import report as simulations
from retaliation_canada import followup, timing
from retaliation_contest import contest
from retaliation_exact import separate
from retaliation_flows import report
from retaliation_observations import read_flows
from retaliation_sensitivity import assess
from retaliation_valuation import line_values


def adverse(records, maps):
    return {
        "blocks": simulations(records, maps),
        "exact": separate(records, maps),
        "contest": contest(records, maps),
    }


def customs(root, records, maps, rates, pairs, requests):
    requests, calendar = available(root, pairs, requests)
    data, coverage = read_flows(root, requests)
    measured = report(data, records, maps, pairs)
    if calendar["156-M"]["unavailable"] and any(
        row["complete"] for obj in measured["monthly"].values() for row in obj.values()
    ):
        raise ValueError("Unpublished Chinese window counted")
    # Keep the failed timing check visible and avoid publishing zeros as outcomes.
    measured["monthly"] = {"status": "No 2025 Chinese months", "paired_windows": 0}
    line = line_values(root, records, maps, rates, data)
    impact = assess(root, records, maps, rates, data, pairs, line)
    guard, codes = followup(data, root, records, maps, pairs)
    result = {
        "calendar": calendar,
        "inputs": coverage,
        "observed": measured,
        "national": line,
        "sensitivity": impact,
        "subsequent_orders": guard,
        "timing": timing(data, pairs, maps, codes),
        "audit": diagnostics(root, records, maps, rates, data, pairs, measured),
    }
    return result, data
