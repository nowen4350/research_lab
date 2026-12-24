import hashlib
import json
from datetime import date
from itertools import product

import policy_records as registry
import pytest
import translate
from policy_records import latest, read_records, select, verify, visible
from translation_check import MARKERS, excerpt, pinned, review, validate


def test_edition_counts_and_original_languages():
    rows = read_records()
    assert len(rows) == 51
    assert sum(len(row["versions"]) for row in rows.values()) == 58
    scans = [
        (k, lang) for k, r in rows.items() for lang, v in r["versions"].items() if "page_image" in v
    ]
    assert scans == [("cabinets", "zh-annex")]
    bilingual = {
        key for key, row in rows.items() if len({k.split("-")[0] for k in row["versions"]}) > 1
    }
    assert bilingual == {"party-plan", "state-council", "apec", "nuclear"}
    assert all("zh" in r["versions"] for _, r in select(rows, "CN"))
    assert all("fr" in r["versions"] for _, r in select(rows, "FR"))
    assert len(dict(visible(rows))) == 50
    assert len(dict(visible(rows, history=True))) == 51


def test_release_dates_keep_reprints_and_translations_together():
    records = read_records()
    assert "cities" not in dict(select(records, "CN", date(2025, 7, 16)))
    assert "cities" in dict(select(records, "CN", date(2025, 7, 17)))
    assert "seminar" not in dict(select(records, "CN", date(2026, 1, 27)))
    earlier = dict(select(records, "CN", date(2026, 12, 14)))
    later = dict(select(records, "CN", date(2026, 12, 15)))
    assert list(earlier["seminar"]["versions"]) == ["zh-jan"]
    assert set(later["seminar"]["versions"]) == {"zh-jan", "zh"}
    assert earlier.keys() == later.keys()
    assert "g20" not in later
    assert "g20" in dict(select(records, "CN", date(2026, 12, 16)))


def test_partial_dates_and_undated_editions():
    rows = read_records()
    assert latest("2024-02") == date(2024, 2, 29)
    assert latest("2025") == date(2025, 12, 31)
    assert latest(None) is None
    with pytest.raises(ValueError):
        latest("2026-02-29")
    for record in ("ohio", "greens"):
        assert record in dict(select(rows))
        assert record not in dict(select(rows, through=date.max))
    assert "grid" not in dict(select(rows, "FR", date(2026, 12, 23)))
    assert "grid" in dict(select(rows, "FR", date(2026, 12, 31)))
    assert not dict(select(rows, "XX"))


def test_draft_announcement_and_withdrawal_are_separate():
    records = read_records()

    def view(month, day, history=False):
        subset = dict(select(records, "ZA", date(2026, month, day)))
        return dict(visible(subset, history=history))

    assert view(4, 10)["draft"]["kind"] == "draft"
    assert view(4, 26)["draft"]["kind"] == "draft with announced withdrawal"
    assert view(6, 11)["draft"]["kind"] == "draft with announced withdrawal"
    assert "draft" not in view(6, 12)
    assert view(6, 12, True)["draft"]["kind"] == "withdrawn draft"
    assert view(6, 12)["notice"]["withdraws"] == "draft"
    assert records["draft"]["kind"] == "draft"


def test_refuse_duplicate_keys_and_incorrect_status_links(tmp_path, monkeypatch):
    rows = read_records()
    monkeypatch.setattr(registry, "HERE", tmp_path)
    path = tmp_path / "records.json"
    path.write_text('{"a":1, "a":2}')
    with pytest.raises(ValueError, match="Duplicate"):
        read_records()
    path.write_text("{}")
    with pytest.raises(ValueError, match="Empty"):
        read_records()
    rows["notice"]["withdraws"] = "budget"
    path.write_text(json.dumps(rows))
    with pytest.raises(ValueError, match="withdraws"):
        read_records()
    rows["notice"]["withdraws"] = "draft"
    rows["cabinets"]["versions"]["zh-annex"]["checks"] = ["fiction"]
    path.write_text(json.dumps(rows))
    with pytest.raises(ValueError, match="scan metadata"):
        read_records()


def test_check_digest_normalized_passages_and_empty_run(tmp_path):
    data = "<p>上架率低于６０％</p>\n<p>Test&nbsp;case</p><script>fake</script>".encode()
    path = tmp_path / "rule.zh.html"
    path.write_bytes(data)
    src = {
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "format": "html",
        "quote": "上架率低于60%",
        "checks": ["Test case"],
    }
    rows = {"rule": {"versions": {"zh": src}}}
    assert verify(tmp_path, rows) == 1
    src["checks"] = ["fake"]
    with pytest.raises(ValueError, match="Missing check"):
        verify(tmp_path, rows)
    src["quote"] = "上架率高于60%"
    with pytest.raises(ValueError, match="Missing passage"):
        verify(tmp_path, rows)
    path.write_bytes(data.replace(b"Test", b"Rest"))
    with pytest.raises(ValueError, match="Changed archive"):
        verify(tmp_path, rows)
    with pytest.raises(ValueError, match="No archives"):
        verify(tmp_path, {})


def test_complete_strategy_deviations():
    """Check both players by replacing their entire strategy in the weighted payoff."""
    strategies = tuple(product((False, True), repeat=2))
    literal = (False, True)
    endorse = (True, True)
    checked = 0
    for benefit, cost, low, high in product(range(1, 5), range(6), range(1, 4), range(1, 4)):
        scores = {}
        for send, act in product(strategies, repeat=2):
            approve_low = act[send[0]]
            approve_high = act[send[1]]
            sender = low * approve_low * (benefit - cost) + high * approve_high * benefit
            receiver = low * (not approve_low) + high * approve_high
            scores[send, act] = sender, receiver
        equilibria = set()
        for (send, act), (sender, receiver) in scores.items():
            checked += 1
            if sender < max(scores[alternative, act][0] for alternative in strategies):
                continue
            if receiver < max(scores[send, alternative][1] for alternative in strategies):
                continue
            equilibria.add((send, act))
            if cost < benefit:
                assert act[send[0]] == act[send[1]]
        assert ((literal, literal) in equilibria) == (benefit <= cost)
        for msg, action in product((False, True), repeat=2):
            if (low, high)[action] == max(low, high):
                assert ((msg, msg), (action, action)) in equilibria
        if cost > benefit and high >= low:
            assert {(literal, literal), (endorse, endorse)} <= equilibria
    assert checked == 3456


def test_term_matches_and_source_deduplication():
    data = json.loads((registry.HERE / "translation-inputs.json").read_bytes())
    terms = pinned(registry.HERE / "terms.json", data["terms"])
    assert len(data["passages"]) == 12
    assert all(k in read_records() for k in data["passages"])
    assert "at least one year" in translate.prompt("zh", "已投用1年以上", terms)
    for text in ("已投用超过11年", "已投用2.1年", "没有数字"):
        assert translate.prompt("zh", text, terms) == translate.prompt("zh", text)
    for value in ("11", "2.1", "1,011", "100"):
        msg = translate.prompt("zh", f"已投用{value}年以上", terms)
        assert f"at least {value} years" in msg
        assert "at least one year" not in msg
    assert translate.year_bounds("1年以上和11年以上。重复1年以上") == ["1", "11"]
    assert "secured a grid connection" in translate.prompt(
        "fr", "ont sécurisé un raccordement", terms
    )
    with pytest.raises(ValueError):
        translate.prompt("en", "hello", terms)
    assert excerpt("A123B A123B", "A", "B") == "A123B"
    for sample in ("A123B A134B", "unrelated"):
        with pytest.raises(ValueError, match="single passage"):
            excerpt(sample, "A", "B")


def test_translate_preserves_keys_and_requires_bound_outputs(monkeypatch):
    batch = {"rule": {"lang": "zh", "text": "案例"}}
    monkeypatch.setattr(translate, "gpu", lambda *_: "case")
    out = translate.translate(batch, "test.sock", None, {})
    assert out["rule"]["english"] == "case"
    validate(batch, out)
    with pytest.raises(ValueError, match="unexpected passages"):
        validate(batch, {})
    with pytest.raises(ValueError, match="Empty batch"):
        translate.translate({}, "test.sock", None, {})
    out["rule"]["input"] = "0" * 64
    with pytest.raises(ValueError, match="mismatched input"):
        validate(batch, out)
    monkeypatch.setattr(translate, "gpu", lambda *_: "")
    with pytest.raises(ValueError, match="No translation"):
        translate.translate(batch, "test.sock", None, {})


def test_inclusive_threshold_warning_keeps_the_draft(monkeypatch, capsys):
    batch = {"rule": {"lang": "zh", "text": "已投用11年以上"}}
    monkeypatch.setattr(translate, "gpu", lambda *_: "Over 11 years.")
    assert translate.translate(batch, "test.sock", None, {})["rule"]["english"] == "Over 11 years."
    assert "inclusive 11-year boundary" in capsys.readouterr().err
    monkeypatch.setattr(translate, "gpu", lambda *_: "At least 11 years.")
    translate.translate(batch, "test.sock", None, {})
    assert capsys.readouterr().err == ""


def test_changed_threshold_and_connection_stage_need_review():
    result = {k: {"english": ""} for k in MARKERS}
    result["fujian"]["english"] = "In principle, more than one year, rack occupancy below 60%."
    result["grid"]["english"] = "640 MW of connected power, over 9 GW already connected"
    assert review(result)["fujian"] == ["inclusive age"]
    assert review(result)["grid"] == ["secured"]
    result["fujian"]["english"] = "As a general rule, at least one year, rack occupancy below 60%."
    result["grid"]["english"] = "640 MW of connected power, over 9 GW have secured a connection"
    assert review(result).keys().isdisjoint({"grid", "fujian"})
    result["fujian"]["english"] = result["fujian"]["english"].replace("below", "up to")
    assert review(result)["fujian"] == ["strict cutoff"]


def test_aggregate_rack_count_against_all_integer_splits():
    examined = ambiguous = 0
    for n in range(1, 11):
        for city in range(1, 100 * n + 1):
            below = {
                5 * used < 3 * city
                for used in range(city + 1)
                if 0 <= 62 * n - used <= 100 * n - city
            }
            assert False in below
            assert (len(below) == 2) == (city < 95 * n)
            examined += 1
            ambiguous += len(below) == 2
    assert (examined, ambiguous) == (5500, 5215)


def test_binary_instructions_and_a_richer_message():
    bits = (False, True)
    inputs = tuple(product(bits, repeat=2))
    maps = [dict(zip(inputs, table, strict=True)) for table in product(bits, repeat=4)]
    correct = observers = 0
    for send, act in product(maps, product(bits, repeat=2)):
        if any(act[msg] != order for (order, _), msg in send.items()):
            continue
        correct += 1
        for order, infer in product(bits, maps):
            assert send[order, False] == send[order, True]
            outcomes = {infer[msg, act[msg]] for msg in (send[order, f] for f in bits)}
            assert len(outcomes) == 1
            observers += 1
    assert (correct, observers) == (2, 64)

    # Four messages can tell the agency the order and an outsider the feasibility.
    for order, feasible in inputs:
        msg = 2 * order + feasible
        assert (msg // 2, msg % 2) == (order, feasible)
