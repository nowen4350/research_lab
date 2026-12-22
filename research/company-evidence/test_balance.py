from balance import possible, states


def test_balance():
    for s in states():
        assert s["output"] + s["imports"] == s["exports"] + s["domestic"] + s["stock"]
        assert s["emissions"] == (2 * s["output"] + s["other"]) * s["intensity"]


def test_shared_observation_and_contradiction():
    trade = dict(exports=6, imports=1)
    assert possible(**trade) == list(range(4, 11))
    assert (
        possible(**trade, load=16) == possible(**trade, load=16, emissions=32) == list(range(4, 9))
    )
    assert possible(**trade, load=16, other=4) == [6]
    assert possible(**trade, load=16, emissions=31) == []
