import json

import commitment
import pytest
from materials import INPUTS
from score import labels


def judgments(tmp_path):
    for year in (2014, 2015):
        path = tmp_path / f"qrels-treceval-{year}.txt"
        path.write_text("".join(f"{i} 0 {i + 100} {i % 3}\n" for i in range(1, 31)))
    return tmp_path / "qrels-treceval-2015.txt"


def test_read_judgments(tmp_path):
    path = judgments(tmp_path)
    with path.open("a") as f:
        f.write("\n5 0 333 -1\n")
    cases = labels(tmp_path)
    assert len(cases) == 60
    assert cases[2015, 5] == {105: 2, 333: -1}
    assert cases[2014, 5] == {105: 2}


@pytest.mark.parametrize(
    ("line", "error"),
    [
        ("1 0 101 2", "Duplicate"),
        ("30 0 204 3", "Unexpected"),
        ("1 1 999 2", "Unexpected"),
        ("31 0 111 0", "Unexpected"),
        ("2 0 0 1", "Unexpected"),
        ("", "lacks judgments"),
    ],
)
def test_reject_bad_judgments(tmp_path, line, error):
    path = judgments(tmp_path)
    if line:
        with path.open("a") as f:
            f.write(line + "\n")
    else:
        path.write_text("1 0 101 -1\n")
    with pytest.raises(ValueError, match=error):
        labels(tmp_path)


def test_verify_even_a_valid_reranking_must_match_commitment(tmp_path, monkeypatch):
    monkeypatch.setattr(commitment, "HERE", tmp_path)
    ids = list(map(str, range(1, 7)))
    monkeypatch.setattr(
        commitment, "load", lambda _, **kw: (ids, {(2014, 1): ("test", "orbit", "")})
    )
    coverage = dict(
        eligible=6,
        indexed=6,
        title_only=0,
        abstract_only=0,
        ambiguous=0,
        flagged=0,
        blank=0,
        unmatched=0,
    )
    orders = {k: [1, 2, 3, 4, 5] for k in commitment.POLICIES}
    row = dict(year=2014, topic=1, kind="test", orders=orders)
    data = dict(
        inputs=INPUTS,
        results=[row],
        unavailable=[],
        coverage=coverage,
        snapshot="test",
        sqlite="1",
        duckdb="1",
    )
    path = tmp_path / "predictions.json"
    path.write_text(json.dumps(data))
    _, receipt, _ = commitment.inspect(tmp_path, path)
    (tmp_path / "commitment.json").write_text(json.dumps(receipt))
    assert commitment.frozen(tmp_path, path) == ([row], set(range(1, 7)))
    orders["question"].reverse()
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="committed run"):
        commitment.frozen(tmp_path, path)
