"""The public option set must be determined before considering enactments."""

import gzip

import pytest
from retaliation_shortlist_plan import candidates, capture, columns


def test_proposal_columns_are_not_body_references():
    opening = "<tr><th>Tariff Item</th></tr>"
    row = '<tr><th scope="row" class="fnt-nrml">0123.45.67</th><td>4567.89.10</td></tr>'
    assert columns(opening + row) == {"01234567"}
    with pytest.raises(ValueError, match="repeated"):
        columns(opening + row * 2)
    with pytest.raises(ValueError, match="Ambiguous"):
        columns(opening + row.replace("0123.45.67", ""))
    with pytest.raises(ValueError, match="Scope"):
        columns(opening + row.replace('scope="row"', 'scope="col"'))
    with pytest.raises(ValueError, match="header"):
        columns(row)


def test_missing_archived_evidence_fails():
    index = ["id", "20250305001416", "source", "text/html", "200", "incorrect"]
    with pytest.raises(ValueError, match="Archive"):
        capture(gzip.compress(b"changed"), index[1], index, "source")


def test_broad_exclusion_and_partial_offers():
    book = {"01112200", "01112201", "02223300", "02223301", "02224400"}
    proposal = {"01112201", "02223301", "02224400", "11111111"}
    assert candidates(book, {"01112200"}, proposal) == {"022233": False, "022244": True}
    with pytest.raises(ValueError, match="No supported"):
        candidates(book, {"01112200"}, {"01112201"})
