"""Small checks with the repository's ordinary dependencies."""

import math
import subprocess
from pathlib import Path

import pytest
from tariff_game_inputs import Flows, annual, measures
from tariff_game_lock import HERE, digest, private


def test_private_paths_and_canonical_hash(tmp_path):
    path = private(HERE.parents[1] / ".local/fixture")
    assert path.name == "predictions.json.gz"
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_bytes((HERE.parents[1] / ".gitignore").read_bytes())
    subprocess.run(
        ["git", "check-ignore", "--quiet", path.relative_to(HERE.parents[1])],
        cwd=tmp_path,
        check=True,
    )
    with pytest.raises(ValueError):
        private(tmp_path)
    with pytest.raises(ValueError):
        private(Path(__file__).parent)
    assert digest({"b": 0, "a": [1, 2]}) == digest({"a": [1, 2], "b": 0})
    with pytest.raises(ValueError):
        digest([math.nan])


def test_flow_direction_units_and_missing_weights():
    a = Flows()
    a.update(b"842", b"156", 80, b"40")
    a.update(b"842", b"392", 20, b"50")
    a.update(b"392", b"156", 20, b"10")
    a.update(b"156", b"842", 15, b"1")
    a.update(b"392", b"842", 5, b"NA")
    b = Flows()
    b.update(b"392", b"156", 100, b"NA")
    x = [math.log1p(80), math.log(2), 1, 0.8, 0.8, 0, 0.8, 0.5]
    stats = measures(x, a, b)
    assert stats["reverse"] == [0.75, None]
    assert stats["change"][-3:] == [0, 1, 1]
    assert stats["p"] == pytest.approx(0.1 + 0.7 * (0.8 + 10 / 11 + 0.5) / 3)
    assert stats["v"] == pytest.approx((math.sqrt(0.65) + math.log(81) / math.log(100001)) / 2)
    b.missing = False
    b.tonnes = 32
    complete = measures(x, a, b)
    assert complete["change"][-3] == pytest.approx(math.log(3))
    assert complete["p"] == pytest.approx(0.1 + 0.7 * (0.8 + 10 / 11 + 0.25) / 3)
    with pytest.raises(ValueError, match="No later trade"):
        annual(None, 2019)


def test_zero_outside_suppliers_are_distinct_from_missing():
    a = Flows(bilateral=100000, exports=100000)
    x = [math.log1p(100000), 0, 1, 1, 1, 0, 1, 1]
    m = measures(x, a, Flows())
    assert m["v"] == pytest.approx(1)
    assert m["change"][-3:] == [0, 0, 1]
    assert 0.1 <= m["p"] <= 0.8
    x[1] = 100
    with pytest.raises(ValueError, match="original"):
        measures(x, a, Flows())
