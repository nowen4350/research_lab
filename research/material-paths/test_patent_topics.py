import pytest
from patent_topics import digest, key, rank, score, split


def test_holdout():
    name = next(f"firm {i}" for i in range(30) if int(digest(f"firm {i}"), 16) % 3 == 0)
    rows = [(name.upper(), str(i), str(i), str(i)) for i in range(5)]
    train, visible, hidden = split(rows + [("The Boeing Company", "9", "test", "C123")])
    assert not train and len(visible[name]) == 3 and len(hidden[name]) == 2
    assert set(visible[name]).isdisjoint(hidden[name])
    assert key("Élan, Inc.") == key("E\u0301LAN INC")


def test_volume_or_relevance():
    train = [("", "A111", "welding")] * 50 + [("", "A222", "other")] * 50
    features = {"small": ["A111"] * 2, "large": ["A222"] * 4, "unknown": [None]}
    queues = rank(train, features, budget=1)
    assert queues["welding"] == dict(volume=["large"], one_code=["small"], pooled=["small"])
    totals = score(
        {"small": ["welded", "welding"], "large": ["other"], "unknown": ["other"]}, queues
    )
    assert totals["welding"]["pooled"] == dict(positive=1, mentions=2, filings=2)
    with pytest.raises(ValueError):
        rank(train, features)
