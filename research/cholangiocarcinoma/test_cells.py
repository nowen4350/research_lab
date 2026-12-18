import pytest
from cell_check import check_text, compare, overlap


def test_rounding_ranges_keep_printed_zeros():
    assert overlap(["1.20", "1.2"]) == ["1.195", "1.205"]
    assert overlap(["1", "2"]) == ["1.5", "1.5"]
    assert overlap(["1", "2", "1.7"]) is None
    with pytest.raises(ValueError):
        overlap([])
    with pytest.raises(ValueError):
        overlap(["1/2", "2"])


def test_literal_check_respects_precision():
    for separator in (",", " ", "\u2009", "\u202f", "\u00a0"):
        assert check_text(f"Reported 101{separator}234.5 cases.", "101234.5")
        assert not check_text(f"Reported 101{separator}234.5 cases.", "101234")
    assert check_text("101234.", "101234")
    assert not check_text("1101234.", "101234")
    assert not check_text("0.101234", "101234")
    assert not check_text("101234.50", "101234.5")


def test_repeated_global_counts():
    result = compare()
    assert result["2021"]["abstracts"] == 5
    assert result["2021"]["including_table"] == ["216768.25", "216768.35"]
    assert result["1990"]["abstracts_only"] == ["107797.5", "107797.5"]
    assert result["1990"]["including_table"] is None
    assert result["1990"]["truncated_integer"] == 107797
    assert result["1990"]["nearest_integer"] == 107798
