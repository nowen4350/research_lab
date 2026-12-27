"""Checks on fixed comparisons, cell rounding and asset coverage."""

import pytest
from fixed_accounts import ranked
from repricing import DEST, HISTORY, LOCK, YEARS, frozen, residual, validate

from data.evidence import read


def test_annual_totals():
    data = read(DEST)
    hist = read(HISTORY)
    validate(data, hist)
    assert read(LOCK)["industryInputs"] == 222
    assert data["calls"] == [True, True, False, True, False]
    assert data["overlap"] == 7 and data["year"] == 2025
    assert len(YEARS) == 46
    assert data["cells"] == 285936
    assert ranked({"1000": 2, "0999": 2, "2000": 3}) == ["2000", "0999", "1000"]


def test_subsets():
    data = read(DEST)
    assert data["crossCuts"]["finance"][0] == 8
    assert data["crossCuts"]["manufacturing"][0] == 21
    assert data["leader"] == "5140"
    assert frozen(data["alternative"]["withoutLeader"])[2:4] == [True, False]
    assert data["singleOmissionPasses"] == [74, 74, 8, 66, 0]
    for name, rows in data["alternative"].items():
        removed = data["crossCuts"]["special" if name == "withoutSpecial" else "largest"][1:]
        for key, x in zip(("stock", "software", "computer", "own"), removed, strict=True):
            assert rows[key]["total"] + x == data["test"][key]["total"]
    for calls, history in data["budgets"].values():
        assert len(calls) == 5 and history[0] == 36
        assert all(0 <= n <= 36 for n in history[1:])


def test_residual_paths():
    hist = read(HISTORY)
    a = hist["series"]["software"]
    for offset, expect in [(0, -32647), (3, -2)]:
        gap = residual(a, offset)
        assert len(gap) == 45 and gap[-1] == expect
        assert (
            sum(gap) + sum(t[offset + 1] - t[offset + 2] for t in a[1:])
            == a[-1][offset] - a[0][offset]
        )
        for i in range(45):
            assert gap[i] == sum(
                residual(hist["series"][key], offset)[i] for key in ("ENS1", "ENS2", "ENS3")
            )
    assert len([x for x in residual(a, 0) if x < 0]) == 36


def test_changed_component_rejected():
    hist = read(HISTORY)
    hist["series"]["ENS1"][0][0] += 1
    with pytest.raises(ValueError, match="components"):
        validate(read(DEST), hist)
