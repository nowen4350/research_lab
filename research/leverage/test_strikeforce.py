import pytest

from research.leverage.strikeforce import HERE, read, report, verify


@pytest.fixture
def inputs():
    return read(HERE / "strikeforce.json"), read(HERE / "strikeforce-files.json")


def test_crossovers(inputs):
    result = report(*inputs)
    assert result["cases"] == 3
    assert result["company_financed_public_officers"] == ["pullman-marshals"]
    assert result["post_rider_private_guards"] == ["republic-guards"]
    assert result["commission_total"] == 14186


@pytest.mark.parametrize(
    "key, field, wrong, reason",
    [
        ("homestead-pinkertons", "authority", "county", "authority"),
        ("pullman-marshals", "railroad_paid", 5000, "chicago.pdf"),
        ("pullman-army", "state_requested", True, "Presidential"),
        ("pullman-army", "date", "1895-05-27", "Presidential"),
        ("republic-guards", "armed_guards_range", [0, 0], "steel.pdf"),
        ("republic-police", "authority", "private", "authority"),
    ],
)
def test_confounded_forces(inputs, key, field, wrong, reason):
    data, ledger = inputs
    data["forces"][key][field] = wrong
    with pytest.raises(ValueError, match=reason):
        report(data, ledger)


def test_private_employment_is_outside_rider(inputs):
    data, ledger = inputs
    data["rules"]["pinkerton"]["covered_hirers"].append("private employers")
    with pytest.raises(ValueError, match="Federal employment"):
        report(data, ledger)


def test_changed_document(inputs, tmp_path):
    _, ledger = inputs
    directory = tmp_path / ledger["directory"]
    directory.mkdir(parents=True)
    (directory / "homestead.html").write_text("We will want 300 guards")
    with pytest.raises(ValueError, match="Changed input"):
        verify(tmp_path, ledger)
