"""A later copy of a historical publication must be supported by the earlier records."""

import pytest
from retaliation_history import check_history, extract


def test_later_publication_must_match_the_effective_list():
    steel, other, removed = {"a"}, {"b", "c"}, {"b"}
    assert len(check_history(steel, other, removed, {"a", "c"})) == 64
    for bad in ({"a", "b", "c"}, {"a", "b"}, {"a", "c", "d"}):
        with pytest.raises(ValueError, match="differs"):
            check_history(steel, other, removed, bad)
    with pytest.raises(ValueError, match="Misassigned"):
        check_history(steel, other, {"a"}, {"c"})


def test_wrong_date_and_unexpected_change_rejected():
    text = (
        'name="dcterms.issued" content="2019-05-15" SOR/2019-111 '
        "is amended by deleting tariff item Nos. 9999.99.00"
    )

    def read(s):
        return extract(s, "2019-111", "2019-05-15")

    assert read(text) == {"99999900"}
    for wrong in (
        text.replace("05-15", "05-14"),
        text.replace("deleting", "adding"),
        text + " 9999.99.00",
    ):
        with pytest.raises(ValueError):
            read(wrong)
