import json

import pytest
from cooling_rules import HERE, PLACEBOS, decision, lock, screen

MODELS = json.loads((HERE / "models.json").read_text())


def evaluate(rows):
    return {"eligible": len(rows), **screen(rows, MODELS)}


def test_lock():
    assert lock() == json.loads((HERE / "cooling-lock.json").read_text())
    assert (len(MODELS), len(set(sum(MODELS.values(), [])))) == (10, 42)


def test_hidden_brand():
    # A later action exposes the seller on this award, and a similar word is not a brand.
    rows = [
        (1, "", "Danby Window AC"),
        (1, "Midea America", ""),
        (2, "Any", "Danby air conditioner parts"),
        (3, "", "Insignias for air conditioner"),
        (4, "Name", "Mr. COOL 10000 BTU"),
        (5, "Danby", "Danby air conditioner"),
    ]
    result = evaluate(rows)
    assert result["other_brand_awards"] == 1
    assert result["by_brand"]["Danby"] == [1, 3, 2, 1]
    assert result["by_brand"]["Insignia"] == [0, 0, 0, 0]
    assert result["by_brand"]["Mr. Cool"] == [0, 1, 1, 1]


def test_models():
    rows = [
        (1, None, "MWUC-08T115"),
        (2, "", "XMWUC08T115"),
        (3, "", "MWUC08T115A"),
        (4, "", "MWUC08T115 or equal"),
        (5, "", "Repair NS AC8WU3-C"),
        (6, "", "MWUC08T11"),
    ]
    obs = evaluate(rows)
    assert (obs["model_any"], obs["model_qualifies"]) == (3, 1)


def test_decision():
    none = evaluate([(1, "", "other")])
    lead = evaluate([(1, "", "Danby air conditioners")])
    hit = evaluate([(2, "", "MWUC08T115")])
    assert decision({"2025": none, "2026": lead})["passes"]
    assert not decision({"2025": none, "2026": none})["passes"]
    assert not decision({"2025": hit, "2026": lead})["passes"]
    invalid = evaluate([(1, "", PLACEBOS[1] + " air conditioners")])
    for bad in [
        {"2025": lead},
        {"2025": invalid, "2026": lead},
        {"2025": lead, "2026": evaluate([])},
    ]:
        with pytest.raises(ValueError):
            decision(bad)
