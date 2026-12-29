"""Filing linkage, capability versus volume, dates and a small network certificate."""

import json
from dataclasses import replace
from datetime import date
from decimal import Decimal
from io import BytesIO
from itertools import product
from zipfile import ZipFile

import pytest
import steel_balance_specs as specs
from steel_balance import PUBLIC


def member(name, body):
    f = BytesIO()
    with ZipFile(f, "w") as z:
        z.writestr(name + ".txt", body.encode("utf-16"))
    return ZipFile(f)


def test_unrelated_broken_quote_cannot_swallow_buyer_and_multiline_text():
    name = "ExclusionRequests"
    s = (
        '"ERId","Company","Product","Text"\r\n'
        '"1","Other","Steel","unclosed\r\n'
        f'"2","{specs.BUYER}","Steel","two\r\nlines"\r\n'
        f'"3","{specs.BUYER} LLC","Steel","near name"\r\n'
    )
    with member(name, s) as z:
        assert list(specs.rows(z, name, ("ERId", "Text"))) == [
            {"ERId": "2", "Text": "two\r\nlines"}
        ]
        with pytest.raises(ValueError, match="column"):
            list(specs.rows(z, name, ("ID",)))
    with (
        member(name, s.replace('"two\r\nlines"', '"two","lines"')) as z,
        pytest.raises(ValueError, match="Bad filing"),
    ):
        list(specs.rows(z, name, ("ERId", "Text")))


def test_keep_exact_objection_link_and_reject_missing_or_duplicated():
    text = (
        '"OFId","Company","Product","ERID"\r\n'
        '"2","Mill","Steel","81"\r\n'
        '"3","Mill, ""A""","Steel","8"\r\n'
    )
    with member("ob", text) as z:
        assert list(specs.rows(z, "ob", ("OFId",), ids={"8"}, positions=3)) == [{"OFId": "3"}]
    with member("ob", text.replace('"\r\n', '","extra"\r\n')) as z:
        records = list(specs.rows(z, "ob", ("OFId", "ERID"), ids={"8"}, positions=3))
        assert records == [{"OFId": "3", "ERID": "8"}]
        for bad in ([], 2 * records):
            with pytest.raises(ValueError):
                specs.by_id(bad, "ERID", {"8"})


def test_missing_ambiguous_or_nonpositive_dimensions():
    def row(k, v):
        return dict(ERID="3", _key=k, _value_min=v, _value_max="2")

    w, t = row("Width", "1"), row("Thickness", "1.11")
    assert specs.sizes([w, t], {"3"})["3"]["Thickness"] == (Decimal("1.11"), Decimal("2"))
    for bad in ([t], [t, t, w], [t, row("Width", "0")], [t, row("Width", "3")]):
        with pytest.raises(ValueError):
            specs.sizes(bad, {"3"})


def buyer(origin, kg=1):
    return specs.Request(origin, kg, specs.FREE, False, (3, 6), (17, 21), date(2022, 1, 1), "400")


def test_no_reverse_slitting_later_receipts_or_laminate_equivalence():
    a = buyer("China", 4)
    b = buyer("Japan", 3)
    c = replace(b, kg=1, filed=date(2022, 1, 2))
    assert specs.match([a, b, c], "equal") == 4
    assert specs.match([a, b, c], "equal", as_filed=True) == 3
    assert specs.match([a, replace(b, width=(7, 11))], "slit") == 3
    assert specs.match([a, replace(b, width=(7, 11))], "overlap") == 0
    assert specs.match([a, replace(b, width=(1, 2))], "slit") == 0
    assert specs.match([a, replace(b, width=(3, 4), laminate=True)], "overlap") == 3
    assert specs.match([a, replace(b, laminate=True)], "finish") == 0
    assert specs.match([a, replace(b, thickness=(22, 23))], "slit") == 0
    assert specs.match([a, replace(b, tensile="390")], "finish") == 3
    assert specs.match([a, replace(b, tensile="390")], "equal") == 0
    with pytest.raises(ValueError, match="rule"):
        specs.match([a, b], "unknown")


def test_enumerate_both_sides_of_small_matching_problem(monkeypatch):
    # Exhaust all bipartite two-by-two graphs and capacities in {1,2}.
    # The production algorithm minimizes a cut. Enumerate feasible flows instead.
    edges = list(product(range(2), repeat=2))
    for flags in product((0, 1), repeat=4):
        linked = {e for e, k in zip(edges, flags, strict=True) if k}
        monkeypatch.setattr(
            specs, "eligible", lambda x, y, r, allowed=linked: (x.tensile, y.tensile) in allowed
        )
        for cap in product((1, 2), repeat=4):
            records = [
                replace(buyer("China" if i < 2 else "Turkey", c), tensile=i % 2)
                for i, c in enumerate(cap)
            ]
            best = max(
                a + b + c + d
                for a, b, c, d in product(*(range(3) if k else (0,) for k in flags))
                if a + b <= cap[0] and c + d <= cap[1] and a + c <= cap[2] and b + d <= cap[3]
            )
            assert specs.match(records, "any") == best


def test_sensitivity_due_to_date_and_buyer_universe():
    r = json.loads(PUBLIC.read_bytes())["seneca_filings"]
    assert r["court_count"] == r["disputes_time_and_quantity_without_quality_challenge"] == 8
    assert r["court_kg"] == sum(r["court_kg_by_origin"].values()) == 57266796
    assert r["responses"]["zero_filled_time_cells"] == 24
    assert r["mill_claims"]["capacity_and_utilization_both_blank"] == 16
    timing = r["tinplate_kg_windows_vs_december_2022"]
    assert timing["delivery_only"]["after"] == 0
    assert timing["delivery_plus_shipping"]["after"] == 38324820
    assert {sum(t.values()) for t in timing.values()} == {r["double_reduced_58"]["kg"]}
    fixed = r["court_pairing"]
    broad = r["all_buyer_pairing"]
    assert fixed["all_kg_by_rule"]["overlap"] == 22575000
    assert fixed["filed_by_chinese_request_kg_by_rule"]["overlap"] == 10500000
    assert broad["all_kg_by_rule"]["overlap"] == r["court_kg_by_origin"]["China"]
    assert broad["filed_by_chinese_request_kg_by_rule"]["finish"] == 16037000
    assert r["of_which_laminated"] == 6
