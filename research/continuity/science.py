"""Rebuild unit-preserving comparisons from field studies and a serving proposal."""

import re
from fractions import Fraction as F

from pypdf import PdfReader

from data.evidence import html_text, normalized, read


def decimal(p):
    return round(float(p), 8)


def workflow(saved, share, extra, remaining=F(1), other=F(10), audit=F(0), quality=F(1)):
    """saved: automation or other fraction removed, remaining: available budget."""
    if (
        not (0 <= saved <= 1 and 0 <= share <= 1 and 0 <= audit <= 1)
        or min(extra, remaining, quality, other) < 0
    ):
        raise ValueError("Bad fraction or capacity")
    cost = 1 - share * saved * (1 - audit) + extra
    limit = remaining * quality
    bound = min(other, limit / cost) if cost else other
    return {"effort": str(cost), "max_service": str(bound), "ratio": decimal(bound)}


def slot(total, standard, uses, control):
    if min(uses, control, total, standard) <= 0:
        raise ValueError("Check trial counts")
    # Keep the control resource budget and scale the assisted arm's observed intensity.
    max_load = F(control * total, uses)
    exact = F(control * total, uses * standard)
    at_baseline = F(standard * uses, total)
    return {
        "uses": [uses, control],
        "ratio": decimal(exact),
        "exact": str(exact),
        "whole": int(max_load),
        "needed_for_standard": -(-at_baseline.numerator // at_baseline.denominator),
    }


def trial(root):
    doc = PdfReader(root / "masai.pdf")
    front = normalized(doc.pages[0].extract_text())
    table = normalized(doc.pages[4].extract_text())
    if not all(x in front for x in ("53 043", "52 872", "1110 recalls", "1027 recalls")):
        raise ValueError("Check modified analysis sample")
    for text in (
        "number of screen readings 61 248 109 692",
        "number of consensus meetings 2023 1958",
        "number of recalls 1110 1027",
    ):
        if text not in table:
            raise ValueError("Check Table 2 " + text)
    item = read(root / "masai3.json")["resultList"]["result"][0]
    if item["id"] != "41620232" or "non-inferior" not in item["abstractText"]:
        raise ValueError("Check outcome paper")
    n, n0 = 53043, 52872
    stages = {"reads": (61248, 109692), "meetings": (2023, 1958), "recalls": (1110, 1027)}
    limits = {k: slot(n, n0, a, b) for k, (a, b) in stages.items()}
    return {
        "sample": [n, n0],
        "limits": limits,
        "fixed_all": min(v["whole"] for v in limits.values()),
        "follow_up": item["doi"],
    }


def physical(root):
    highlight = normalized(html_text(root / "doebes.html"))
    if "part of the machine tuning process by 65 percent" not in highlight:
        raise ValueError("Check accelerator metric")
    field = normalized(PdfReader(root / "eco.pdf").pages[5].extract_text())
    if not all(x in field for x in ("97.2%", "75%", "44.55%", "99.3%")):
        raise ValueError("Check species and counting coverage")
    results = {}
    for name, p in (("species", F(972, 1000)), ("counting", F(4455, 10000))):
        automatic = F(3, 4) + p / 4
        low = F(1, 4) + 3 * p / 4
        results[name] = {
            "empty_share_by_count": "3/4",
            "nonempty_automatic": str(p),
            "automatic": str(automatic),
            "same_weight": workflow(automatic, F(4, 5), F(1, 100), audit=F(1, 50)),
            "cheap_empty": workflow(low, F(4, 5), F(1, 100), audit=F(1, 50)),
        }
    results["tuning"] = {
        "step_saved": "13/20",
        "uncrowded": workflow(F(13, 20), F(1, 5), F(3, 100)),
        "crowded": workflow(F(13, 20), F(1, 5), F(3, 100), other=F(21, 20)),
    }
    return results


def sessions(price_a, price_b, active_a, active_b):
    """Cost of service A divided by B, for equally responsive sessions."""
    if min(price_a, price_b, active_a, active_b) <= 0:
        raise ValueError("Each system must serve a positive number")
    return F(price_a * active_b, price_b * active_a)


def reuse(n, build, agent, runner):
    if n <= 0 or min(build, agent, runner) < 0 or build + n * runner == 0:
        raise ValueError("Bad run count or bill")
    return F(n * agent, build + n * runner)


def hosting(root):
    text = normalized(html_text(root / "speedup.html"))
    prices = normalized(html_text(root / "s-results.html"))
    # Cents per server-hour, counts of resident sessions. Keep the original
    # FP16 and Q8 comparisons separate even when prices are the same.
    rows = re.findall(r"(?:hbm3|ddr5) \$(\d+[.]\d+) ~([,0-9]+) \$", text)
    amounts = [(int(F(p) * 100), int(n.replace(",", ""))) for p, n in rows]
    if amounts != [(200, 200), (200, 380), (50, 800), (50, 4000)]:
        raise ValueError(f"Recheck residency assumptions {amounts}")
    if (
        "80× inference × 9.2× grokking × 2,273× compile-once" not in text
        or "1,000 times $0.044 $100 2,273×" not in prices
    ):
        raise ValueError("Recheck billed units")
    (gpu, a), (_, q), (_, ordinary), (cpu, b) = amounts
    capacity = sessions(gpu, cpu, a, b)
    return {
        "hourly_cents": [gpu, cpu],
        "slots": [a, q, ordinary, b],
        "vs_fp16": decimal(capacity),
        "vs_q8": decimal(sessions(gpu, cpu, q, b)),
        "aggregate_tok_s_at_10": [10 * a, 10 * b],
        "one_server_sensitivity": {
            str(i): decimal(sessions(gpu, cpu, a, i)) for i in (50, 100, 200, b)
        },
        "compound_rounded_inputs": int(capacity * F(92, 10) * 2273),
        "bill_microdollars": [44000, 100000],
        "at_1000": {str(r): decimal(reuse(1000, 44000, 100000, r)) for r in (0, 10, 100, 1000)},
        "cost_limit_microdollars": str(F(100000000, 1670000)),
    }


def build(root):
    return {"trial": trial(root), "physical": physical(root), "hosting": hosting(root)}
