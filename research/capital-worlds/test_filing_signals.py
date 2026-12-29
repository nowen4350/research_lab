"""Input, timing and blindness tests for the ordinary locked environment."""

import json
import os
import subprocess
import sys
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

import pytest
from filing_inputs import HERE, Market, checked, contraction, hhi, inventory, market
from filing_lock import digest, document_lock, dump, require
from filing_posts import (
    DATES,
    EARLY,
    Post,
    calendar,
    decode,
    earlier,
    histories,
    organization,
    training_counts,
)

from research.reallocation.trade_tape import CHINA

C = "1234567890"
D = "1234567891"
DAY = date(2018, 7, 11)
MENU = [Market(code, 70, 30, 20, 3, 0.5, 2, 0.5, 2, 0.5, False, False) for code in (C, D)]


def test_inventory_and_existing_ignores(tmp_path):
    pins = inventory()
    assert len(pins) == 33
    assert sum(k.startswith("reallocation/") for k in pins) == 3
    assert (
        pins["filing-signals/v1/inputs/requests1.xlsx"]
        != pins["filing-signals/v1/inputs/requests2.xlsx"]
    )
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_bytes((HERE.parents[1] / ".gitignore").read_bytes())
    for name in (
        "inputs/requests2.xlsx",
        "pin-files.json",
        "RUN.md",
        "probe/rows.json",
        "inputs/forms1.tar.xz",
        "inputs/replica2.tar.xz",
        "inputs/extra1/receipt.json",
    ):
        subprocess.run(
            ["git", "check-ignore", "--quiet", ".local/filing-signals/v1/" + name],
            check=True,
            cwd=tmp_path,
        )
    bad = tmp_path / "filing-signals/v1/inputs/requests1.xlsx"
    bad.parent.mkdir(parents=True)
    bad.write_bytes(b"not a workbook")
    with pytest.raises(ValueError, match="Input changed"):
        checked(tmp_path, bad.name)


def test_canonical_lock_and_failed_check(tmp_path):
    assert digest({"a": 0.2, "b": 1}) == digest({"b": 1, "a": 0.2})
    assert digest([1, 2]) != digest([2, 1])
    with pytest.raises(ValueError):
        digest(float("nan"))
    path = tmp_path / "lock.json"
    expected = {"s": "sealed"}
    path.write_text(dump(expected) + "\n")
    require(path, expected)
    with pytest.raises(ValueError, match="mismatch"):
        require(path, {"s": "altered"})


def test_eligibility_series_and_concentration():
    old = {b"1000": (0, 6, 0, 10)}
    new = {CHINA: (0, 18, 0, 80), b"3000": (0, 2, 0, 15), b"4000": (0, 0, 0, 5)}
    schedule = {v: {C: ("same", "kg")} for v in ("1612", "1712", "1804")}
    ports = {b"01": 40, b"02": 40}
    row = market(C, 2, old, new, schedule, 60, ports)
    assert (row.share, row.contraction, row.origins) == (0.8, 0.7, 2)
    assert row.origin_hhi == 0.625 and row.port_hhi == 0.5
    assert row.prior == pytest.approx(0.1 + 0.7 * (0.8 + 10 / 12 + 0.7) / 3)
    assert row.no_quantity is False
    schedule["1612"][C] = ("same", "no")
    changed = market(C, 2, old, new, schedule, 60, ports)
    assert changed.no_quantity and changed.contraction == 0.5
    with pytest.raises(ValueError):
        market(C, 2, old, new, schedule, 60, {b"01": 70})
    assert hhi([]) == 0 and contraction(0, 0, True) == (0.5, True)
    assert replace(row, china=0, outside=0).share == 0.5


def test_fields_and_blindness():
    raw = ["REQUEST", "USTR-2018-0025-0123", "  Ａ   Company ", "1234.56.7890", DAY]
    post = decode(raw, 1)
    assert post == Post(123, "a company", C, DAY)
    assert organization("A Company, Inc.") != organization("A Company Inc")
    with pytest.raises(ValueError):
        decode(raw, 2)
    with pytest.raises(KeyError):
        _ = post.label
    sealed = document_lock({}, [post], [], {"p": [0.5]})
    assert sealed["request_fields"] == digest([post])
    with pytest.raises(ValueError, match="Disposition"):
        document_lock({}, [replace(post, status="Denied")], [], {})


def test_simultaneous_postings_and_no_future_dependence():
    rows = [
        Post(1, "a", C, DAY, "Denied"),
        Post(3, "a", D, DAY, "Granted"),
        Post(7, "b", C, DAY, "Denied"),
        Post(5, "a", C, DAY, "Granted"),
        Post(8, "c", C, DAY + timedelta(days=1), "Granted"),
        Post(9, "a", C, DAY + timedelta(days=1), "Denied"),
        Post(10, "a", "9999999999", DAY, "Granted"),
    ]
    a = histories(rows[::-1], MENU, 1)
    assert [r.post.doc for r in a] == [1, 3, 5, 7, 8, 9]
    assert all((r.rivals, r.own_other, r.repeats) == (0, 0, 0) for r in a[:4])
    assert a[2].first == 1 and not a[2].initial
    assert (a[4].rivals, a[5].rivals, a[5].own_other, a[5].repeats) == (2, 1, 1, 2)
    assert histories(rows[:4], MENU, 1) == a[:4]
    assert training_counts(MENU, a) == ([3, 1], [1, 1])
    assert earlier(calendar(a), a[4].lag) == 3 / 4


def test_opening_cutoff_never_reads_marks():
    assert DAY + timedelta(days=EARLY) == DATES[2][0] and EARLY == 69
    rows = [
        Post(1, "a", C, DAY + timedelta(days=EARLY - 1)),
        Post(2, "b", D, DAY + timedelta(days=EARLY)),
    ]
    a = histories(rows, MENU, 1)
    assert training_counts(MENU, a, early=True) == ([1, 0], [0, 0])
    with pytest.raises(KeyError):
        training_counts(MENU, a)


def test_ordinary_import_does_not_load_scipy():
    code = (
        "import filing_lock, filing_study, sys, json\n"
        "print(json.dumps([k for k in ('scipy', 'numpy') if k in sys.modules]))"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=Path.cwd(),
        check=True,
        text=True,
        capture_output=True,
        env={**os.environ, "PYTHONPATH": str(HERE) + ":" + str(HERE.parents[1])},
    )
    assert json.loads(result.stdout) == []


def test_aggregate_checks_and_corruption():
    from filing_study import check, validate

    core = check()
    core["forecast"]["comparisons"]["file"]["primary"]["gain"] *= -1
    with pytest.raises(ValueError, match="inconsistent"):
        validate(core)


def test_release_chain_and_repetition():
    from filing_study import check, pins, validate

    release = pins()
    assert len(release) == 44
    assert sum(k.startswith("reallocation/") for k in release) == 5
    assert sum(k.endswith(".tar.xz") for k in release) == 5
    core = check()
    score = core["repetition"]["1"]["codes"]["score"]
    score["passes"] = not score["passes"]
    with pytest.raises(ValueError, match="Repetition score"):
        validate(core)
    score["passes"] = not score["passes"]
    core["repetition"]["pooled"]["grant_only"] += 1
    with pytest.raises(ValueError, match="Paired counts"):
        validate(core)


def test_approval_and_reporting_accounting():
    from filing_study import check, validate

    core = check()
    pool = core["pooling"]
    graph = pool["reporting"]["conditional"]["combined"]
    graph["mutable"] += 1
    with pytest.raises(ValueError, match="network accounting"):
        validate(core)
    graph["mutable"] -= 1
    joint = pool["fresh"]["original"]["joint"]
    joint["passes"] = not joint["passes"]
    with pytest.raises(ValueError, match="Pooling criterion"):
        validate(core)


def test_rendered_duplicates_do_not_change_denominators():
    from filing_study import check, validate

    core = check()
    verified = core["pooling"]["integrity"]["2"]
    verified["xml"] -= 1
    with pytest.raises(ValueError, match="Direct XML count"):
        validate(core)
    verified["xml"] += 1
    verified["first"]["conflicts"] = 1
    with pytest.raises(ValueError, match="appearance evidence"):
        validate(core)


def test_later_menus_and_spring_activity():
    from types import SimpleNamespace

    from filing_vintages import activity, match

    extra = "0000000000"
    rows = [Post(i + 1, "a", c, DAY, "Granted") for i, c in enumerate((C, D, C[:-1] + "9", extra))]
    assert match(MENU, rows, {C, D, extra}) == {
        "eligible": 2,
        "outside": 2,
        "valid_elsewhere": 1,
        "valid_elsewhere_granted": 1,
        "invalid_suffix_same_line": 1,
    }
    for schedule in ({C, extra}, {C, D, C[:-1] + "8", extra}):
        with pytest.raises(ValueError, match="suffixes"):
            match(MENU, rows, schedule)
    c = C.encode()
    origins = {c: {CHINA: (0, 0, 0, 44), b"1030": (12, 17, 21, 2)}}
    tape = SimpleNamespace(origin=origins)
    cards = {c: 6}
    ports = {c: {b"01": 22, b"02": 22, b"03": 0}}
    expected = replace(MENU[0], china=44, outside=2, cards=6, ports=2, port_hhi=0.5)
    assert activity(MENU[0], tape, cards, ports) == expected.activity()
    ports[c][b"03"] = 1
    with pytest.raises(ValueError, match="district totals"):
        activity(MENU[0], tape, cards, ports)


def test_late_challenge_keeps_locked_sample():
    from filing_study import check, validate

    result = check()
    vintages = result["challenges"]["vintages"]
    vintages["schedules"]["1812"]["2"]["outside"] += 1
    with pytest.raises(ValueError, match="vintage reconciliation"):
        validate(result)
    vintages["schedules"]["1812"]["2"]["outside"] -= 1
    vintages["updated"]["grant"]["score"]["values"]["activity"][0] += 0.01
    with pytest.raises(ValueError, match="refreshed controls"):
        validate(result)


def test_grant_support_and_missing_switches():
    from filing_study import check, validate

    result = check()
    data = result["pooling"]["support"]
    data["both"]["pdf"]["mutable"] += 1
    with pytest.raises(ValueError, match="Mutable grant"):
        validate(result)
    data["both"]["pdf"]["mutable"] -= 1
    data["1"]["switch"]["high"]["odds"] = 0.99
    with pytest.raises(ValueError, match="statement switch"):
        validate(result)


def test_rank_exchange_and_fair_folds():
    from filing_study import check, validate

    result = check()
    swap = result["challenges"]["vintages"]["order"]["annual"]["file"]["exchange"]["activity"]
    swap["ordering"] += 0.01
    with pytest.raises(ValueError, match="order contribution"):
        validate(result)
    swap["ordering"] -= 0.01
    fair = result["pooling"]["forward"]["calibration"]
    fair["splits"][0]["products"] -= 1
    with pytest.raises(ValueError, match="cross-fit groups"):
        validate(result)
