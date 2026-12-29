"""Deadline, origin, coating, unit and baseline checks for one closure scenario."""

import json
from collections import Counter
from fractions import Fraction
from itertools import product

import pytest
import steel_balance_mill as mill
from steel_balance import PUBLIC

R = json.loads(PUBLIC.read_bytes())["weirton_stress_short_tons_except_where_marked"]


def test_no_loss_of_timing_by_annualization():
    early = [(2, 0)] * 6 + [(0, 0)] * 6
    late = list(reversed(early))
    a, b = mill.bridge(early, 1), mill.bridge(late, 1)
    assert a["gross_gain"] == b["gross_gain"] == 12
    assert a["ending_margin"] == b["ending_margin"] == 0
    assert a["short_if_no_carry"] == b["short_if_no_carry"] == 6
    assert a["opening_pooled"] == 0 and b["opening_pooled"] == 6
    assert b["opening_if_loss_only_at_each_year_end"] == 0
    assert b["first_trough_month_number"] == 6
    assert b["last_negative_month_number"] == 11
    with pytest.raises(ValueError, match="full year"):
        mill.bridge(late[:11], 1)


def test_excluding_future_china_preserves_past_need_and_reference_season():
    panel = {i: Counter({(mill.PLATE, 0): i, (mill.FREE, 1): i + 1}) for i in range(100, 125)}
    changes = {k: mill.deltas(panel, 112, 100, 13, k) for k in ("world", "other", "no_china")}
    kg = mill.KG_PER_ST
    assert changes["world"][0] == (12 / kg, 12 / kg)
    assert changes["other"][0] == (0, 12 / kg)
    assert changes["no_china"][0] == (-100 / kg, 12 / kg)
    assert changes["no_china"][12] == (-100 / kg, 24 / kg)
    for ref in [99, 101, 112]:
        with pytest.raises(ValueError, match="aligned"):
            mill.deltas(panel, 112, ref, 12, "world")
    with pytest.raises(ValueError, match="Missing month"):
        mill.deltas(panel, 112, 100, 14, "world")


def test_coating_extrema_against_an_independent_inventory_simulation():
    # Every crossing for three integer steps at unit loss has denominator
    # 1, 2, or 3. Check all grid points that could attain either extreme.
    def simulate(rows, ticks):
        carry = [0, 0]
        added = 0
        for row in rows:
            for j, need in enumerate((6 - ticks, ticks)):
                carry[j] += 6 * row[j] - need
                if carry[j] < 0:
                    added -= carry[j]
                    carry[j] = 0
        return Fraction(added, 6)

    for cells in product((-1, 0, 2), repeat=6):
        rows = list(zip(cells[::2], cells[1::2], strict=True))
        values = [simulate(rows, s) for s in range(7)]
        assert mill.mix_bounds(rows, 1) == (min(values), max(values))


def test_only_world_kg_cell_is_valid():
    header = "HS Nomenclature used HS 1988/92 (H0) HS Code 721050: Exports is gross exports"
    cells = [
        "United States",
        "Export",
        "721050",
        "description",
        "2024",
        "World",
        "value",
        "1,742,980",
        "Kg",
    ]
    row = "<tr>" + "".join(f"<td>{v}</td>" for v in cells) + "</tr>"
    assert mill.world_exports(header + row, 2024, "721050") == 1742980
    for wrong in [
        row + row,
        row.replace("World", "Canada"),
        row.replace("Kg", "Kg equivalent"),
        row.replace("2024", "2023"),
    ]:
        with pytest.raises(ValueError):
            mill.world_exports(header + wrong, 2024, "721050")


def test_year_one_recovery_does_not_establish_same_coating_or_later_recovery():
    c = R["may_2023_reference"]
    assert c["world"]["months_12"]["gross_gain"] == 575958
    assert c["other"]["months_12"]["gross_gain"] == 434217
    drop = c["no_china"]
    assert drop["months_12"]["gross_gain"] == 414266
    assert drop["months_12"]["opening_pooled"] == 43104
    assert drop["months_12"]["opening_separate_extremes"] == [57363, 300336]
    assert drop["year_one_chromium_pct_ending_nonnegative"] == [0.0, 1.1134]
    assert (
        drop["year_one_export_overlap_stress"][0]
        < 300000
        < c["world"]["year_one_export_overlap_stress"][0]
    )
    assert drop["months_30"]["ending_margin"] == -12581
    for mode, annual in R["all_five_references"].items():
        assert annual["12"]["any_initial_need"] == 5
        assert annual["12"]["end_covered"] == (2 if mode == "no_china" else 3)
    assert R["all_five_references"]["no_china"]["30"]["end_covered"] == 0
