"""Counterexamples for office identity, historical lags and the response comparison."""

import hashlib
from itertools import product

import pytest
import succession


@pytest.fixture
def ledger():
    return succession.read(succession.HERE / "succession.json")


def test_actual_ledger(ledger):
    succession.check(ledger)
    paper = (succession.HERE / "succession.md").read_text()
    for row in ledger["documents"].values():
        assert row["url"] in paper
    assert len(paper.split("## Replay")) == 2


def test_empty_ledger(ledger):
    ledger["documents"].clear()
    with pytest.raises(ValueError, match="coverage"):
        succession.check(ledger)


def test_cutoff_is_chicago(ledger):
    doc = ledger["documents"]["first"]
    doc["retrieved"] = "2026-12-27T05:59:59+00:00"
    succession.check(ledger)
    doc["retrieved"] = "2026-12-27T06:00:00+00:00"
    with pytest.raises(ValueError, match="first"):
        succession.check(ledger)


def test_person_is_not_office(ledger):
    docs = ledger["documents"]
    remaining, committee = succession.roster(docs)
    assert remaining - committee == {"张升民"}
    assert "韩正" not in committee | remaining
    # Appointing one Zhang did not remove that same person.
    docs["remove"]["checks"][0]["text"] = "免去张升民的中华人民共和国中央军事委员会副主席职务"
    with pytest.raises(ValueError, match="Unmatched"):
        succession.roster(docs)


def test_require_both_initial_lists(ledger):
    docs = ledger["documents"]
    docs["army"]["checks"][0]["text"] = "根据中华人民共和国中央军事委员会主席李强的提名"
    with pytest.raises(ValueError, match="cohorts differ"):
        succession.roster(docs)


def test_do_not_collapse_commissions(ledger):
    docs = ledger["documents"]
    docs["hup"]["checks"][0]["text"] = "2005年3月13日"
    with pytest.raises(ValueError, match="transition dates"):
        succession.compare(docs)


def test_relative_denominator(ledger):
    assert succession.duration(ledger["documents"]) == (12, 33.8, 25.3)


def test_majority_of_those_present_is_insufficient(ledger):
    docs = ledger["documents"]
    # A unanimous ballot among three of five cannot fix a quorum failure.
    for due, present, yes in [(6, 4, 3), (5, 3, 3)]:
        docs["ballot"]["checks"] = [
            {"text": f"应出席代表{due}人，出席{present}人"},
            {"text": f"均获得全部{yes}张赞成票"},
        ]
        with pytest.raises(ValueError, match="attendance or votes"):
            succession.ballot(docs)


def test_text_and_digest_are_separate(tmp_path):
    path = tmp_path / "example"
    raw = "<script>invisible</script><p>第二<span>十</span>三条</p>".encode()
    path.write_bytes(raw)
    row = {
        "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes": len(raw),
        "format": "html",
        "checks": [{"text": "第二十三条"}],
    }
    succession.verify_source(path, row)
    row["checks"][0]["text"] = "invisible"
    with pytest.raises(ValueError, match="Missing passage"):
        succession.verify_source(path, row)
    path.write_bytes(raw.upper())
    with pytest.raises(ValueError, match="Changed input"):
        succession.verify_source(path, row)


def test_compare_with_explicit_payoffs():
    # Compare to enumerating both actors' payoff pairs, status quo first on ties.
    for m, b, f, r, h, c in product(range(-2, 3), *[range(3)] * 5):
        response = max([(0, 0), (h - c, r)], key=lambda pair: pair[0])
        payoffs = [0, m + b - f - response[1]]
        assert succession.chooses(m, b, f, r, h, c) == (payoffs.index(max(payoffs)) == 1)
