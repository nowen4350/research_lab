"""Fixed-width reader, physical attribution and frozen decisions on synthetic inputs."""

import io
import shutil
import subprocess
from fractions import Fraction as F
from itertools import product
from random import Random
from zipfile import ZipFile

import adjustment_panel as adj
import audit_imports
import offset_lock
import origin_history as hist
import pytest
import replay_offsets as replay
from offset_rules import (
    Base,
    Reading,
    comparison,
    decisions,
    pair,
    panel,
    report,
    score,
)
from trade_tape import CHINA, ZERO, Tape, combined, difference, layout, reader

A = b"1101101000"
B = b"1101102000"
C = b"1101103000"
X = b"2010"
Y = b"1220"


def test_private_files_remain_local(tmp_path):
    subprocess.run(["git", "init", "--quiet", str(tmp_path)], check=True)
    site = tmp_path / "research" / "reallocation"
    site.mkdir(parents=True)
    shutil.copy(offset_lock.HERE.parents[1] / ".gitignore", tmp_path)
    shutil.copy(offset_lock.HERE / ".gitignore", site)
    names = set(replay.saved("files")["documents"]) | {
        "offset-rows.json",
        "offset-private-score.json",
        "offset-temp-year/202501.json",
        "by_origin.parquet",
        "origins.psv",
        "products.psv",
        "IMP_COMM.TXT",
        "IMP_DETL.TXT",
    }
    private = sorted(
        ["research/reallocation/" + x for x in names] + [".local/reallocation/v1/raw.json"]
    )
    public = [
        "research/reallocation/" + x
        for x in ("forecasts.json", "results.json", "historical.json", "files.json")
    ]
    match = subprocess.run(
        ["git", "-c", "core.excludesFile=/dev/null", "check-ignore", "--no-index", "--stdin"],
        input="\n".join(private + public) + "\n",
        text=True,
        cwd=tmp_path,
        check=True,
        capture_output=True,
    )
    assert match.stdout.splitlines() == private


def test_archived_receipt_rejects_changes(monkeypatch):
    f = offset_lock.locked()
    assert f["predictions"]["general"]["lines"] == 10388
    assert f["predictions"]["consumption"]["lines"] == 10392
    monkeypatch.setattr(offset_lock, "routines", lambda: {})
    with pytest.raises(ValueError, match="Frozen"):
        offset_lock.locked()


def fixture(*, bad=False):
    """Exercise the coverage guard using 10,000 wholly artificial fixed-width rows."""

    def header(fields):
        return "".join(f"{k:<10}C {w}  0N\r\n" for k, w in fields).encode()

    sums, details = io.BytesIO(), io.BytesIO()
    keys = [
        (k, 4)
        for k in (
            "GEN_QY1_YR",
            "CON_QY1_YR",
            "GEN_VAL_YR",
            "CON_VAL_YR",
            "GEN_QY1_MO",
            "CON_QY1_MO",
            "GEN_VAL_MO",
            "CON_VAL_MO",
        )
    ]
    date = [("YEAR", 4), ("MONTH", 2)]
    x = [("COMMODITY", 10)]
    totals = x + date + [("COMM_DESC", 5), ("UNIT_QY1", 2)] + keys
    detail = x + [("CTY_CODE", 4), ("SUBCODES", 8)] + date + keys
    values = b"00100008003800200004000300200016"
    for j in range(10000):
        k = str(1200000000 + j).encode()
        sums.write(k + b"202504TILESNO" + values + b"\r\n")
        numbers = b"0009" + values[4:] if bad and not j else values
        details.write(k + CHINA + b"00000000202504" + numbers + b"\r\n")
    payload = io.BytesIO()
    with ZipFile(payload, "w") as f:
        f.writestr("country.txt", b"5700CHINA  CHINA\r\n5830TAIWAN TAIWAN\r\n")
        f.writestr("ref/imp_comm.str", header(totals))
        f.writestr("ref/imp_detl.str", header(detail))
        f.writestr("imp_comm.txt", sums.getvalue())
        f.writestr("imp_detl.txt", details.getvalue())
    return payload


def test_quantity_is_not_value_and_cumulative_is_not_monthly():
    with ZipFile(fixture()) as z:
        ytd = reader(z, "202504")
        mo = reader(z, "202504", monthly=True)
        assert ytd.checks["reconciled_cells"] == 40000
        assert ytd.origin[b"1200000000"][CHINA] == (10, 8, 38, 20)
        assert mo.origin[b"1200000000"][CHINA] == (4, 3, 20, 16)
        with pytest.raises(ValueError, match="month"):
            reader(z, "202503")


def test_commodity_totals_block_a_single_bad_cell():
    with ZipFile(fixture(bad=True)) as z, pytest.raises(ValueError, match="Reconcile totals"):
        reader(z, "202504")


def test_layout_must_have_unique_names_and_positive_widths():
    for record in (b"YEAR      C 4\nYEAR      C 4", b"YEAR      C 0", b"YEAR      B 4"):
        with pytest.raises(ValueError):
            layout(record)


def tape(date, volumes, unit=b"NO"):
    return Tape(
        date,
        {k: (b"PRODUCT", unit) for k in volumes},
        {k: {j: (q, q, q * 3, q * 3) for j, q in v.items()} for k, v in volumes.items()},
        {},
    )


def test_no_history_is_not_zero_and_no_target_threshold():
    first = tape("202307", {A: {CHINA: 200, X: 800}, B: {X: 1000}, C: {Y: 1500}})
    second = tape("202407", {A: {CHINA: 250, X: 750}, B: {X: 1000}, C: {Y: 1500}})
    target = tape("202507", {B: {X: 0}, A: {X: 900}})
    fixed, _ = panel(first, second)
    out, missing = score(fixed, target, second, target)
    assert missing == {"NO_low": 1}
    assert out[0].line.group == "high" and out[0].loss == 250
    assert out[1].total == 0 and not out[1].shock
    assert offset_lock.digest(fixed) == offset_lock.digest(dict(reversed(list(fixed.items()))))
    assert offset_lock.digest(fixed) != offset_lock.digest({A: fixed[A]})


def test_revision_and_label_change():
    early = tape("202304", {A: {X: 1}, B: {X: 2}, C: {Y: 3}})
    final = tape("202307", {A: {Y: 2_000}, B: {X: 1_000}, C: {Y: 1_003}})
    final.legend[B] = (b"changed", b"NO")
    w = difference(final, early)
    assert B not in w.legend and w.origin[A][X][0] == -1
    frame, issues = panel(w, w)
    assert issues["correction"] == 1 and list(frame) == [C]
    with pytest.raises(ValueError):
        difference(early, final)
    with pytest.raises(ValueError):
        combined([final, final])
    assert combined([early, final]).origin[A][X][0] == 1


def test_original_exposure_remains_fixed_when_a_definition_switches():
    old = tape("202307", {A: {CHINA: 300, X: 700}})
    base = tape("202407", {A: {CHINA: 300, X: 700}})
    base.origin[A][CHINA] = (300, 5, 20, 1)
    f, _ = panel(old, base)
    held, missing = adj.keep_general(f, old, base)
    assert not missing and held[A].group == "high"
    assert held[A].total == 705 and held[A].china == 5
    assert not panel(old, base, 1)[0]


def sample(q, x, y, final=None, code=A):
    line = Base(code, b"PRODUCT", b"NO", 1000, 1000, q, 1000 - q, 1000 - q, 3000, 1)
    return Reading(line, x + y, x, 3000, final)


def test_strict_offset_and_annual_boundary():
    exact = sample(400, 280, 660)
    miss = sample(400, 280, 658, 31)
    assert exact.shock and not exact.short and miss.short
    assert report([exact, miss])["persists"] == pair(1, 1)
    assert not sample(400, 281, 600).shock
    assert sample(400, 0, 900).decline
    assert comparison([exact, sample(0, 0, 1005)]) == [F(-6, 100)]
    assert comparison([sample(400, 500, 900), sample(0, 0, 1200)]) == [0]


def test_five_decisions_require_both_units_and_honor_thresholds():
    def one(n):
        return {
            "high": 30,
            "below_half": pair(n, 30),
            "persists": pair(16, 30),
            "lower_headings": pair(11, 20),
            "higher_value": pair(3, 30),
            "mae_points": {"individual": 5.0, "pooled": 6.0, "unchanged": 6.0},
        }

    groups = {"NO": one(16), "KG": one(16)}
    assert set(decisions(groups).values()) == {"pass"}
    groups["NO"] = one(15)
    groups["KG"]["persists"] = pair(29, 29)
    groups["NO"]["mae_points"]["pooled"] = 5.999999
    d = decisions(groups)
    assert d["below_half"] == "fail" and d["persists"] == "open" and d["peaks"] == "fail"
    with pytest.raises(ValueError):
        decisions({"KG": one(29)})


def test_accounting_and_tolerance_generated():
    rng = Random(331)
    for _ in range(4000):
        c = rng.randint(250, 1000)
        d, z = rng.randrange(1200), rng.randrange(1700)
        r = sample(c, d, z)
        assert r.other_gain == z - (1000 - c)
        assert hist.screen(c, 1000, d, d + z) == r.short
        if not r.shock:
            continue
        for k, result in adj.growth([r]).items():
            boundary = F(2 * z + d, 2000 - c)
            assert result["n"] == 1
            assert result["hits"] == int(boundary < F(int(k), 100))
        if not z:
            continue
        tolerance = F(2 * r.other_gain - r.loss, 2 * z)
        for p in [F(1, 10), F(1, 4)]:
            assert (p <= tolerance) == ((1 - p) * z - (1000 - c) >= F(c - d, 2))


def test_peak_excess_on_all_two_supplier_pairs():
    for x, y, j, k in product(range(5), repeat=4):
        old = tape("202307", {A: {CHINA: 1000, X: x, Y: y}})
        base = tape("202407", {A: {CHINA: 1000, X: j, Y: k}})
        f, _ = panel(old, base)
        peak = f[A].outside_peak
        up = max(0, j - x) + max(0, k - y)
        down = max(0, x - j) + max(0, y - k)
        assert peak - max(x + y, j + k) == min(up, down)
        assert f[A].forecasts()["individual"] >= f[A].forecasts()["pooled"]


def test_sufficient_peaks_can_be_in_the_wrong_place():
    old = tape("202307", {A: {CHINA: 400, X: 200, Y: 400}})
    base = tape("202407", {A: {CHINA: 400, X: 500, Y: 100}})
    now = tape("202507", {A: {CHINA: 200, X: 700}})
    r = score(panel(old, base)[0], now, base, now)[0]
    o = adj.by_origin(r, old, base, now)
    assert o["enough_at_separate_peaks"] == 1
    c = o["counts"]
    assert c["above_sum_required"] == 0 and c["observed_above_peak_required"] == 1
    assert c["largest_increase_required"] == 1 and c["still_half_if_quarter_interrupted"] == 0
    assert c["new_to_both_required"] == 0 and c["fully_replaced"] == 0


def test_observed_replacement_is_distinct_from_losing_remaining_china():
    old = tape("202307", {A: {CHINA: 400, X: 600}})
    base = tape("202407", {A: {CHINA: 400, X: 600}})
    now = tape("202507", {A: {CHINA: 200, X: 600, Y: 200}})
    rows = score(panel(old, base)[0], now, base, now)[0]
    c = adj.by_origin(rows, old, base, now)["counts"]
    assert c["fully_replaced"] == 1 and c["outside_alone_covers_order"] == 0
    assert c["above_sum_required"] == 1 and c["new_to_both_required"] == 1
    stress = adj.stress(rows)
    assert stress["later"]["mean_pct"] == 80 and stress["later_quarter_loss"]["mean_pct"] == 60
    assert stress["later_double"]["mean_pct"] == 40


def test_early_gain_can_mask_timing():
    prior = tape("202404", {A: {X: 100}})
    now = tape("202504", {A: {X: 400}})
    out = adj.clock([sample(500, 200, 500, 0)], prior, now)
    assert out["would_miss_without_pre_gain"] == out["pre_gain_covers"] == 1
    assert out["late_gain"] == 0


def test_two_accounting_stories_for_higher_value():
    a = {X: (90, 0, 90, 0), Y: (10, 0, 30, 0)}
    b = {X: ZERO, Y: (80, 0, 240, 0)}
    assert adj.valuation(a, b) == (240, 0, 0)
    assert adj.capped_value(a, b, 2) == 60
    assert adj.capped_value(a, b, 8) == 240
    base = {X: (100, 0, 120, 0)}
    now = {X: (80, 0, 240, 0)}
    assert adj.valuation(base, now) == (96, 0, 144)
    assert adj.valuation(a, {X: (0, 0, 3, 0)}) is None
    assert adj.valuation(base, {Y: (80, 0, 240, 0)}) == (0, 240, 0)


def test_capped_value_and_switch_generated():
    rng = Random(710)
    switched = 0
    for _ in range(500):
        q = [rng.randint(1, 60) for _ in range(3)]
        new = [rng.randint(0, 60) for _ in q]
        p = [rng.randint(1, 12) for _ in q]
        old = {i: (k, 0, k * p[i], 0) for i, k in enumerate(q)}
        now = {i: (k, 0, k * p[i], 0) for i, k in enumerate(new)}
        original = sum(r[2] for r in old.values())
        fixed, entry, residual = adj.valuation(old, now)
        assert entry == residual == 0
        assert adj.capped_value(old, now, 1) <= original
        assert adj.capped_value(old, now, 2) <= adj.capped_value(old, now, 4) <= fixed
        if sum(new) <= sum(q) and fixed > original:
            switched += 1
            assert max(p[i] for i in old if new[i] > q[i]) > min(p[i] for i in old if new[i] < q[i])
    assert switched > 0


def test_prevalence_can_rise_while_conditional_failure_falls():
    a = {"high": 100, "shock": 10, "joint": 9}
    b = {"high": 100, "shock": 60, "joint": 30}
    change = hist.contributions(a, b)
    assert change == {"change": 21.0, "incidence": 35.0, "conditional": -14.0}
    assert hist.contributions(b, a) == {k: -v for k, v in change.items()}


def test_focal_control_weighting_and_tie_break():
    # A and B have baseline 50% shares, C is a low-China candidate.
    base = tape("202407", {A: {CHINA: 500, X: 500}, B: {CHINA: 500, X: 500}, C: {X: 500, Y: 500}})
    now = tape("202507", {A: {CHINA: 0, X: 500}, B: {CHINA: 500, X: 500}, C: {X: 500, Y: 0}})
    fixed, _ = panel(base, base)
    rows, _ = score(fixed, now, base, now)
    match = hist.controls(rows, base, now)
    assert Y < X and match["controls"] == 1 and match["high"] == 2
    assert match["high_pct"] == 50 and match["weighted_control_pct"] == 100
    assert match["difference_points"] == -50


def test_fail_closed_on_edited_results():
    panel = replay.saved("results")
    replay.check_panel(panel)
    panel["by_unit"]["NO"]["origin"]["counts"]["above_sum_required"] = 100000
    with pytest.raises(ValueError):
        replay.check_panel(panel)
    parts = replay.saved("results")["primary"]
    parts["decisions"]["peaks"] = "pass"
    with pytest.raises(ValueError):
        replay.check_decisions(parts)


def test_origin_concentration_does_not_identify_independent_firms():
    assert hist.alternative_group([]) == "none"
    assert hist.alternative_group([5, 5]) == "concentrated"
    assert hist.alternative_group([5, 3, 2]) == "spread"
    for quantities in product(range(7), repeat=4):
        s = sum(quantities)
        if not s:
            continue
        group = hist.alternative_group(quantities)
        assert (group == "concentrated") == (sum(F(x, s) ** 2 for x in quantities) >= F(1, 2))
        if group == "concentrated":
            assert 2 * max(quantities) >= s
            a, b, c, d = quantities
            assert hist.alternative_group([a + b, c, d]) == "concentrated"


def test_stratified_rates_weight_the_smaller_group():
    counts = {
        ("a", 0): [[0, 1], [0, 0, 1]],
        ("a", 1): [[0], [0]],
        ("b", 1): [[0, 0, 1], [1]],
        ("b", 2): [[1], []],
    }
    v = hist.balance(counts)
    assert v["cells"] == 3 and v["weight"] == 4
    assert F(*v["difference_exact"]) == F(-1, 12)
    assert v["leave_heading_out"] == [-66.666667, 11.111111]
    assert hist.balance({("a", 1): [[], [1]]}) == {"cells": 0, "weight": 0}


def test_comparing_different_volumes_can_change_the_sample():
    earlier = tape(
        "202407",
        {
            A: {CHINA: 500, X: 500},
            B: {CHINA: 500, X: 200, Y: 150, b"4000": 150},
            C: {CHINA: 5000, Y: 5000},
        },
    )
    later = tape("202507", {A: {X: 500}, B: {CHINA: 500, X: 500}, C: {Y: 5000}})
    rows, _ = score(panel(earlier, earlier)[0], later, earlier, later)
    a = hist.alternatives(rows, earlier)
    assert a["matched"]["concentrated"] == 2
    assert a["including_size"]["concentrated"] == 1
    assert a["including_size"]["difference_points"] == 100
    assert a["same_lines_without_size"]["concentrated"] == 1
    assert a["by_count"]["one"]["joint"] == 2


def test_missing_votes_can_erase_a_nominal_record():
    past = {"high": 100, "missing": 10, "shock": 40, "joint": 20}
    now = {"high": 100, "missing": 1, "shock": 60, "joint": 25}
    times = {str(y): {"units": {"NO": past}} for y in range(2015, 2025)}
    times["2025"] = {"units": {"NO": now}}
    out = hist.describe(times, "NO")
    assert out["joint"]["below_2025"] == 10
    assert out["robust_joint"]["below_2025"] == 0
    assert out["conditional"]["below_2025"] == 0


def test_year_reader_uses_each_named_column_once(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    calls = []

    def stub(_, period, *, monthly=False):
        calls.append((period, monthly))
        return tape(period, {A: {CHINA: 1}})

    monkeypatch.setattr(replay, "verified_month", stub)
    with ThreadPoolExecutor(max_workers=1) as pool:
        read = replay.year_reader(pool)
        assert read(None, "201304").period == "201304"
        assert read(None, "201307").period == "201307"
        with pytest.raises(ValueError, match="Repeated"):
            read(None, "201307")
        for p in ("202405", "202406", "202407"):
            read(None, p, monthly=True)
    assert calls == [
        ("201304", False),
        ("201307", False),
        ("202405", True),
        ("202406", True),
        ("202407", True),
    ]


def test_country_votes_reject_swapped_origins_with_valid_world_total():
    payload = io.BytesIO()
    spec = b"CTY_CODE  C 4\r\nYEAR      C 4\r\nMONTH     C 2\r\nGEN_VAL_YRN 4\r\nCON_VAL_YRN 4\r\n"
    with ZipFile(payload, "w") as z:
        z.writestr("REF/IMP_CTY.STR", spec)
        z.writestr("IMP_CTY.TXT", b"570020250400060006\r\n201020250400030003\r\n")
    with ZipFile(payload) as z:
        assert replay.country_counts(z, tape("202504", {A: {CHINA: 2, X: 1}}), False) == 4
        with pytest.raises(ValueError, match="Country value mismatch"):
            replay.country_counts(z, tape("202504", {A: {CHINA: 1, X: 2}}), False)


def test_common_products_require_same_label_unit_and_exposure():
    old = hist.flags(
        [sample(400, 0, 600), sample(400, 0, 600, code=B), sample(400, 400, 600, code=C)]
    )
    labels = hist.flags(
        [sample(400, 400, 600), sample(0, 0, 1000, code=B), sample(400, 0, 600, code=C)]
    )
    assert len(old) == 3 and len(labels) == 2
    shared = hist.paired(old, labels)
    assert shared["n"] == 2
    assert shared["joint"]["difference_points"] == 0
    assert shared["joint"]["earlier_only"] == shared["joint"]["later_only"] == 1
    with pytest.raises(ValueError, match="No shared"):
        hist.paired(
            old, {(A, b"changed", b"NO"): (True, True), (C, b"PRODUCT", b"KG"): (True, False)}
        )


def test_disjoint_and_overlapping_counts_are_reconciled():
    data = replay.saved("historical")
    replay.check_history(data, replay.saved("results")["primary"])
    data["paired"]["KG"]["2023"]["joint"]["neither"] += 1
    with pytest.raises(ValueError, match="Inconsistent pairing"):
        replay.check_pairs(data)


def test_independent_sql_uses_physical_denominators_and_strict_half_boundary():
    import duckdb

    with duckdb.connect(config={"threads": 1}) as db:
        db.execute("""
        CREATE TABLE products(dt INTEGER,hts VARCHAR,descr VARCHAR,unit VARCHAR,
                             volume BIGINT,dollars BIGINT);
        CREATE TABLE origins(dt INTEGER,hts VARCHAR,cty VARCHAR,volume BIGINT,dollars BIGINT)
        """)
        # One high and one low line in each of two artificial headings.
        for heading, unit in [("1101", "NO"), ("1102", "KG")]:
            for tail, high in [("100000", True), ("200000", False)]:
                hts = heading + tail
                for date in audit_imports.MONTHS:
                    dt = int(date)
                    china = 400 if high else 0
                    other = 1000 - china
                    value = 1100 if (dt == 2507 and high) else 1000
                    if high and dt == 2507:
                        china, other = 200, 690
                    if dt % 100 == 4:
                        other = china = value = 0
                    quantity = china + other
                    if dt % 100 == 12:
                        quantity = 11945 if high and dt == 2512 else 12000
                    else:
                        db.execute(
                            "INSERT INTO origins VALUES (?,?,'5700',?,0),(?,?,'2010',?,?)",
                            [dt, hts, china, dt, hts, other, value],
                        )
                    db.execute(
                        "INSERT INTO products VALUES (?,?,'ITEM',?,?,?)",
                        [dt, hts, unit, quantity, value],
                    )
        rows = audit_imports.calculate(db)
    fields = {
        "high": 1,
        "shock": 1,
        "heading_ties": 0,
        "below_half": pair(1, 1),
        "persists": pair(1, 1),
        "lower_headings": pair(1, 1),
        "higher_value": pair(1, 1),
        "mae_points": {"unchanged": 11, "flat": 9, "quarter": 6, "pooled": 9, "individual": 9},
    }
    expected = {"reports": {"NO": fields, "KG": fields}, "scored": 4}
    audit_imports.compare(rows, expected)
    fields["below_half"] = pair(0, 1)
    with pytest.raises(ValueError, match="below_half"):
        audit_imports.compare(rows, expected)
