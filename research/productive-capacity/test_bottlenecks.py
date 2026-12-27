import gzip
import hashlib

import pytest
from bottleneck_data import HERE, verify
from bottlenecks import comparison, needed
from mobility import sector_pairs

from data.evidence import read


def test_rosters():
    case = read(HERE / "labor180.json")["scenarios"]["limited_input"]
    out = comparison(case)
    assert out["schedule"] == {
        "peak": 5040,
        "all": 55440,
        "half": 110880,
        "hours": 111840,
        "post_days": 11238.4,
    }
    assert out["rush"] == {
        "peak": 18480,
        "all": 203280,
        "half": 406560,
        "hours": 286080,
        "post_days": 11238.4,
    }


def test_threshold():
    for absent in (0, 1, 5, 5040, 18480):
        for improvement in (1, 3, 10, 47, 100, 105):
            for share in (1, 25, 50, 99, 100):
                base = needed(absent, improvement, share)
                free = improvement * share
                loss = absent * (100 + improvement) * 100
                assert (base - 1) * free < loss <= base * free
    assert needed(65, 0, 20) is None
    assert needed(65, 10, 0) is None
    with pytest.raises(ValueError):
        needed(1, 10, 101)


def test_missing_joint_table(tmp_path):
    path = tmp_path / "j2j.gz"
    header = "ind_level,geo_level,geography,geo_level_orig,geography_orig,ind_level_orig\n"
    sample = "A,N,00,N,00,S\nS,N,00,N,00,A\nA,N,00,N,00,A\n"
    path.write_bytes(gzip.compress((header + sample).encode()))
    assert sector_pairs(path) == {"S-A": 1, "A-S": 1, "A-A": 1}
    for rows in ("", sample + "S,N,00,N,00,S\n", sample.replace("N,00", "S,02")):
        path.write_bytes(gzip.compress((header + rows).encode()))
        with pytest.raises(ValueError):
            sector_pairs(path)


def test_changed_inputs(tmp_path):
    path = tmp_path / "note.html"
    path.write_bytes(b"<p>Seen</p>")
    record = {
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "format": "html",
        "checks": [{"text": "seen"}],
        "bytes": path.stat().st_size,
    }
    assert verify(tmp_path, {path.name: record}) == 1
    path.write_bytes(b"<p>Gone</p>")
    with pytest.raises(ValueError, match="Changed input"):
        verify(tmp_path, {path.name: record})
