"""Historical and synthetic controls for missing records, linkage and clocks."""

from dataclasses import replace
from itertools import product
from zipfile import ZipFile

import decision_records as dr
import pytest


def rows():
    return [dr.Message(**m) for m in dr.read(dr.OUT)["messages"]]


def test_clock():
    assert dr.time("accepted at 12:03 a.m.", "accepted") == 3
    assert dr.time("accepted at 12 p. m.", "accepted") == 720
    assert dr.time("accepted at 5:59 p.m.", "accepted") == 1079
    assert dr.time("received at 8 a.m.", "sent") is None
    for text in ("x at 13 a.m.", "x at 6:69 p.m.", "x at 9 a.m. x at 10 a.m."):
        with pytest.raises(ValueError):
            dr.time(text, "x")


def test_alt_filing_and_false_match():
    header = "213. Message From President Johnson to Premier Kosygin June 8, 1967 "
    archive = "Source: Johnson Library, NSC Histories. "
    source = "approved by the President at 11:35 a.m.; transmitted by U.S. Molink at 12:01 p.m."
    m = dr.parse_message(213, header + archive + source)
    assert (m.approved, m.sent, m.arrived) == (695, 721, None)
    assert dr.parse_message(213, header + "Molink." + archive) is None


def test_counterexample_allowed():
    raw = rows()
    # An earlier official translation must change the result, not fail the parser.
    raw[0] = replace(raw[0], final=raw[0].sight)
    out = dr.evaluate(raw)
    assert out["received_early"] == 5 and out["dispatched_early"] == 1
    for change in [dict(arrived=1400), dict(sent=None), dict(final=1)]:
        with pytest.raises(ValueError):
            replace(raw[0], **change).check()


def test_reject_unpaired_or_repeated():
    data = rows()
    for changed in [data[:-1], data + [data[-1]], data[:2] + [replace(data[2], day=10)] + data[3:]]:
        with pytest.raises(ValueError):
            dr.evaluate(changed)


def test_clock_rows():
    # FRUS volume XIX, notes to the nine incoming messages.
    assert [
        (m.doc, m.day, m.sent, m.arrived, m.sight, m.president, m.final)
        for m in rows()
        if m.sender == "USSR"
    ] == [
        (156, 5, 467, 479, 485, 495, 608),
        (173, 6, 334, 343, 350, 350, 383),
        (182, 6, 1087, 1090, 1092, 1095, 1118),
        (188, 7, 498, 503, 509, 514, 560),
        (209, 8, 588, 615, 628, 631, 755),
        (216, 8, 740, 743, 745, 750, 795),
        (243, 10, 528, 532, 540, 545, None),
        (247, 10, 584, 592, 600, 605, None),
        (254, 10, 691, 694, 700, 703, None),
    ]


def test_nested_conversations():
    out = dr.evaluate(list(reversed(rows())))
    assert [
        (p["incoming"], p["next_outgoing"], p["reply"], p["naive_gap"])
        for p in out["pairs"]
        if p["naive_gap"]
    ] == [(156, 157, 159, 42), (209, 212, 213, 44)]
    assert [r["total"] for r in out["pairs"]] == [70, 287, 136, 180, 133, 218, 51, 74, 27]
    for r in out["pairs"]:
        assert r["total"] == sum(
            r[k] for k in ("transit", "sight", "handoff", "to_approval", "to_dispatch")
        )
    assert out["next_message_total"] == 1090
    assert out["total_minutes"] == 1176
    assert out["translation_ceiling"] == 58 and out["parallel_example"] == 19
    assert (out["with_final"], out["received_early"], out["dispatched_early"]) == (6, 6, 2)


def test_ready_shift():
    for r, s in product(range(32), repeat=2):
        for cut in range(r + 1):
            assert dr.ready_shift(r, s, cut) == max(r, s) - max(r - cut, s)
    with pytest.raises(ValueError):
        dr.ready_shift(5, 0, 6)


def test_epub_body_selection(tmp_path):
    path = tmp_path / "local.epub"
    with ZipFile(path, "w") as z:
        z.writestr(
            "OEBPS/d17.html",
            '<html><head>title</head><body><div class="document">'
            "One &amp; two<script>ignored</script></div></body></html>",
        )
        z.writestr("OEBPS/index.html", "do not count")
        z.writestr("OEBPS/d18a.html", "separate numbering")
    assert list(dr.records(path)) == [(17, "One & two")]
