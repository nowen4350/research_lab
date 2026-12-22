import random

import duckdb
import pytest
from atlas_forecast import evaluate, prepare, summarize, weights


def test_no_lookahead_and_pseudocounts():
    with duckdb.connect() as db:
        db.execute("""
        CREATE TABLE panel AS FROM (VALUES
        (1,'30',1999,true,0,1,0,1,true,true),
        (2,'30',1999,true,0,1,0,2,false,false),
        (1,'30',2004,true,0,1,0,1,true,false),
        (2,'30',2004,true,0,1,0,1,true,false),
        (2,'90',2009,false,0,1,0,1,false,false)
        ) t(country,sector,cohort,medical,position_band,size_band,trend,proximity,
            crossed,substantial)
        """)
        assert prepare(db) == (2, 2)
        out = evaluate(db, [1, 1], [1, 1], True)
        assert out["hits/2004"][:4] == [2, 2, 0.25, 0.25]
        assert out["hits/2004"][-1] == pytest.approx((1 - 26 / 51) ** 2)
        assert out["large_hits/2004"][-1] == pytest.approx((26 / 51) ** 2)
        assert out["hits/2009"][3] == pytest.approx(0.75**2)
        assert out["hits/medical"] == out["hits/2004"]
        assert evaluate(db, [2, 0], [1, 1])["hits/all"] == [2, 2, 0, 0, 0, 0]


def test_resampling_and_summary():
    assert weights(3) == [1, 1, 1]
    assert sum(weights(100, random.Random(42))) == 100
    assert summarize([{"a": [0, 1]}, {"a": [1, 0]}])["a"] == [[0.025, 0.5, 0.975]] * 2
    with pytest.raises(ValueError):
        summarize([])


def test_replay_indices_include_the_last_draw():
    from check_forecast import indices

    assert len(indices(5000)) == 12
    assert indices(5000, 1000) == (0, 1000, 2000, 3000, 4000, 4999)
    assert len(indices(5000, 1)) == 5000
    with pytest.raises(ValueError):
        indices(5000, 0)
    with pytest.raises(ValueError):
        indices(0)
