"""Recover dated public forecast summaries. Prices stay separate from forecasts."""

import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

POST = 11480
CUT = datetime(2026, 12, 24, 23, 15, tzinfo=UTC)
QUESTIONS = {"2028": 34363, "2030": 10880, "2035": 10923}
CONTRACTS = {"poly": ("1633611", "invade"), "block": ("7351773", "blockade")}
DATES = ["2026-01-01", "2026-07-01", "2026-12-01"]


def bp(x):
    ticks = Decimal(str(x)) * 10_000
    if not (0 <= ticks <= 10_000 and ticks == int(ticks)):
        raise ValueError("Expected a fraction on the basis point grid")
    return int(ticks)


def row(r):
    return {
        "utc": datetime.fromtimestamp(r["start_time"], tz=UTC).isoformat(),
        "center_bp": bp(r["centers"][0]),
        "participants": r["forecaster_count"],
    }


def extract(html, ref, label):
    """Decode the specific object in the site's server-rendered embed, by question ID."""
    key = '{"id":' + str(QUESTIONS[label]) + ","
    if html.count(key) != 1:
        raise ValueError("Ambiguous question")
    question = json.JSONDecoder().raw_decode(html, html.index(key))[0]
    common = {
        "id": QUESTIONS[label],
        "label": label,
        "status": "open",
        "post_id": POST,
        "type": "binary",
        "default_aggregation_method": "recency_weighted",
        "scheduled_close_time": label + "-01-01T05:00:00Z",
    }
    for data in (question, ref):
        if any(data[k] != v for k, v in common.items()):
            raise ValueError("Question changed")
    a = question["aggregations"]["recency_weighted"]
    last = a["latest"]
    history = a["history"]
    if (
        row(history[-1]) != row(last)
        or datetime.fromtimestamp(last["start_time"], tz=UTC) > CUT
        or last["forecaster_count"] <= 0
    ):
        raise ValueError("Ambiguous forecast date")
    previous = {}
    for stamp in DATES:
        t = datetime.fromisoformat(stamp).replace(tzinfo=UTC).timestamp()
        r = max((v for v in history if v["start_time"] <= t), key=lambda v: v["start_time"])
        previous[stamp] = row(r)
    return {"id": question["id"], "latest": row(last), "last_seen_by_utc": previous}


def contract(raw, key):
    wanted, verb = CONTRACTS[key]
    (m,) = [m for m in raw["markets"] if m["id"] == wanted]
    slug = f"will-china-{verb}-taiwan-by-december-31-2027"
    if (
        m["slug"] != slug
        or m["endDate"] != "2028-01-01T04:59:00Z"
        or not m["active"]
        or m["closed"]
        or datetime.fromisoformat(m["updatedAt"]) > CUT
        or json.loads(m["outcomes"]) != ["Yes", "No"]
    ):
        raise ValueError("Unexpected contract")
    bid = bp(m["bestBid"])
    ask = bp(m["bestAsk"])
    yes, no = map(bp, json.loads(m["outcomePrices"]))
    if yes + no != 10000 or bid > ask or 2 * yes != bid + ask:
        raise ValueError("Quotes disagree")
    return {"id": wanted, "updated": m["updatedAt"], "bid_bp": bid, "ask_bp": ask, "mid_bp": yes}


def overlap(a, b):
    if not 0 <= min(a, b) <= max(a, b) <= 10000:
        raise ValueError("Bad margins")
    both = [max(0, a + b - 10000), min(a, b)]
    return {"both_bp": both, "either_bp": [a + b - both[1], a + b - both[0]]}


def interpolate(earlier, later):
    if not 0 <= earlier <= later <= 10000:
        raise ValueError("Cumulative endpoints out of order")
    # Monotonicity plus two deliberately different timing scenarios. No fitted hazard.
    linear = earlier + (later - earlier) / 5
    survival = (1 - earlier / 10000) ** 0.8 * (1 - later / 10000) ** 0.2
    return {
        "envelope_bp": [earlier, later],
        "equal_mass_bp": round(linear, 2),
        "constant_conditional_hazard_bp": round(10000 * (1 - survival), 2),
    }


def collect(src: Path):
    meta = json.loads((src / "metag.json").read_bytes())
    if meta["id"] != POST:
        raise ValueError("Wrong group")
    refs = {q["label"]: q for q in meta["group_of_questions"]["questions"]}
    html = (src / "metae.html").read_text().replace('\\"', '"')
    forecasts = {label: extract(html, refs[label], label) for label in QUESTIONS}
    prices = {
        key: contract(json.loads((src / (key + ".json")).read_bytes()), key) for key in CONTRACTS
    }
    first, middle, last = [q["latest"]["center_bp"] for q in forecasts.values()]
    if first > middle:
        raise ValueError("Incoherent endpoints")
    return {
        "before_january": forecasts,
        "separate_markets": prices,
        "end_2030_scenarios": interpolate(middle, last),
        "if_market_mids_were_jointly_valid_marginals": overlap(
            prices["poly"]["mid_bp"], prices["block"]["mid_bp"]
        ),
    }
