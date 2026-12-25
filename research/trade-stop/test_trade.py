"""Artificial examples and independent checks for the trade-stop calculations."""

import shutil
import subprocess
from itertools import product
from math import sqrt
from random import Random

import chains
import cooling
import disruption
import factories
import investment
import molecules
import plant
import predictions
import pytest
import replay_trade
import service_rules
import shipment_matching
import survey
import tariff


def test_private_archive_and_prediction_outputs_ignored(tmp_path):
    # Run against a fresh repository so this also works from a source archive.
    subprocess.run(["git", "init", "--quiet", str(tmp_path)], check=True)
    study = tmp_path / "research" / "trade-stop"
    study.mkdir(parents=True)
    here = replay_trade.HERE
    shutil.copy(here.parents[1] / ".gitignore", tmp_path)
    shutil.copy(here / ".gitignore", study)
    names = set(replay_trade.files()) | {
        "recall-predictions.json",
        "recall-replay/list.json",
        "recall-test.json",
        "pilot-export.json",
    }
    paths = sorted("research/trade-stop/" + x for x in names)
    hits = subprocess.run(
        ["git", "-c", "core.excludesFile=/dev/null", "check-ignore", "--no-index", "--stdin"],
        input="\n".join(paths + ["research/trade-stop/market.json"]) + "\n",
        text=True,
        cwd=tmp_path,
        capture_output=True,
        check=True,
    )
    assert hits.stdout.splitlines() == paths


def test_same_bytes_do_not_erase_different_requests():
    record = {"url": "https://example.test/import", "sha256": "a" * 64}
    before = {"first": record, "second": record | {"post": {"year": 2025}}}
    after = {"copy": record, "other": record | {"url": "https://example.test/other"}}
    repeated, different = replay_trade.shared_inputs(before, after)
    assert repeated == {("copy", "first")}
    assert different == {("copy", "second"), ("other", "first"), ("other", "second")}


def test_changed_protocol_or_scorer(tmp_path):
    for key, (scorer, result) in replay_trade.LOCKS.items():
        for file in (scorer, key + "-protocol.md", key + "-lock.json", result + ".json"):
            shutil.copy(replay_trade.HERE / file, tmp_path)
    replay_trade.locks(tmp_path)
    (tmp_path / "service_rules.py").write_text("# adjusted")
    with pytest.raises(ValueError, match="Changed frozen"):
        replay_trade.locks(tmp_path)


def test_window_boundary_and_missing_inputs():
    initial = predictions.Window(100, 40)
    after = predictions.Window(94, 28)
    ac = predictions.compare(initial, after)
    assert ac["other_change"] == 6
    assert predictions.decide(ac, None, None, None) == {
        "equipment": "fail",
        "transfer": "open",
        "lng": "open",
        "recovery": "open",
    }
    assert predictions.decide(None, None, ac, dict(ac, after=95))["recovery"] == "pass"
    assert predictions.compare(initial, None) is None
    with pytest.raises(ValueError):
        predictions.Window(3, 4)


def test_gas_flags_are_not_zeros():
    assert disruption.tseq(": p") == (None, "p")
    assert disruption.tseq("  0 ") == (0, "")
    assert disruption.tseq("1.003 e") == (1003, "e")
    assert disruption.total({"a": (0, "")}, ["a", "b"]) is None
    with pytest.raises(ValueError):
        disruption.tseq("0.0001")


def test_misses_versus_delays():
    m = cooling.balance([2, 2, 2], [1, 0, 7], 0)
    assert m["monthly_missed"] == [1, 2, 0]
    assert m["required_opening"] == m["missed"] == 3
    assert m["backlog_if_deferred"] == 0 and m["closing"] == 5
    assert cooling.minimum_contract([2, 2, 2], [1, 0, 7], 0, 1) is None
    assert cooling.minimum_contract([2, 2, 2], [1, 0, 7], 1, 1) == 2


def test_earliest_stock_contract_and_pooling():
    rng = Random(587)
    for _ in range(250):
        a, b, c, d = ([rng.randrange(10) for _ in range(5)] for _ in range(4))
        stock, lag = rng.randrange(9), rng.randrange(6)
        f = cooling.balance(a, b, stock)
        assert f["closing"] == stock + sum(b) - sum(a) + f["missed"]
        both = cooling.balance(
            [x + y for x, y in zip(a, c, strict=True)],
            [x + y for x, y in zip(b, d, strict=True)],
            0,
        )
        assert both["required_opening"] <= (
            f["required_opening"] + cooling.balance(c, d, 0)["required_opening"]
        )
        extra = cooling.minimum_contract(a, b, stock, lag)
        candidates = [
            x
            for x in range(10)
            if not cooling.balance(a, [v + (x if j >= lag else 0) for j, v in enumerate(b)], stock)[
                "missed"
            ]
        ]
        assert extra == min(candidates, default=None)


def test_survival_is_tight_for_unobserved_overlap():
    for thai, loss, hit in product(range(6), [0, 20, 60, 100], [0, 50, 100]):
        counts = []
        for mask in product((0, 1), repeat=5):
            if sum(mask) == loss * 5 // 100:
                for trouble in product((0, 1), repeat=thai):
                    if sum(trouble) == hit * thai // 100:
                        counts.append(
                            5
                            - sum(mask)
                            - sum(trouble)
                            + sum(mask[i] * v for i, v in enumerate(trouble))
                        )
        for nested, end in [(False, min(counts)), (True, max(counts))]:
            s = cooling.Shock(loss=loss, thai=hit, nested=nested)
            assert cooling.surviving(7, 2, thai, s) == end


def test_calendar_rejects_unknown_units():
    with pytest.raises(ValueError):
        cooling.Shock(loss=101)
    with pytest.raises(ValueError):
        cooling.Shock(lag=1.5)
    with pytest.raises(ValueError):
        cooling.surviving(8, 4, 5, cooling.Shock())
    with pytest.raises(ValueError):
        cooling.select({"202401": [5, None, 3]}, 2024, 1)
    with pytest.raises(ValueError):
        cooling.balance([0, 1], [2], 0)


def cover_cost(sales, receipts, low, high, bits):
    selected = {i for i, b in zip(sales, bits, strict=True) if b}
    rest = {j for j in receipts if any(low <= j - i <= high for i in sales.keys() - selected)}
    return sum(sales[i] for i in selected) + sum(receipts[j] for j in rest)


def test_maximum_legal_matching_equals_minimum_cover():
    rng = Random(612)
    for _ in range(200):
        sales = {i: rng.randrange(11) for i in range(-1, 3)}
        receipts = {i: rng.randrange(9) for i in range(1, 4)}
        low, high = sorted(rng.choices(range(4), k=2))

        answer = min(
            cover_cost(sales, receipts, low, high, bits) for bits in product([0, 1], repeat=4)
        )
        assert shipment_matching.assign(sales, receipts, low, high)[0] == answer


def test_cover_detects_missing_edge_double_use_and_wrong_month():
    sales, receipts = {1: 2}, {2: 1, 3: 2}
    for flow, offers in [({}, set()), ({(1, 2): 1, (1, 3): 2}, {1}), ({(1, 1): 2}, {1})]:
        with pytest.raises(ValueError):
            shipment_matching.check(sales, receipts, 1, 2, flow, offers, set())
    with pytest.raises(ArithmeticError):
        shipment_matching.check(sales, receipts, 1, 2, {(1, 2): 1}, {1}, set())
    assert (
        shipment_matching.compare({0: 3}, {1: 2}, 1, 1)["minimum_permille_cap_for_this_max"] == 667
    )


def test_tariff_rejects_capped_page_and_different_unit():
    line = dict(
        typeCode="C",
        freqCode="M",
        period=202404,
        refPeriodId=20240401,
        reporterCode=842,
        flowCode="M",
        classificationCode="H6",
        customsCode="-1",
        motCode=-1,
        mosCode="-1",
        partner2Code=-1,
        qtyUnitCode=5,
        cmdCode=tariff.CODES[0],
        partnerCode=764,
        qty=1,
    )

    def page(*records):
        return {"data": records, "count": len(records), "error": ""}

    for records in ([line] * 500, [line | {"qtyUnitCode": 8}], [line | {"qty": None}]):
        with pytest.raises(ValueError):
            tariff.read_lines(page(*records), 202404)
    totals = tariff.read_lines(page(line, line | {"qty": 0}), 202404)
    tariff.reconcile(totals, [1, 0, 1])
    with pytest.raises(ValueError):
        tariff.reconcile(totals, [1, 1, 0])


def test_factory_calendar_duplicates_and_unexplained_flows():
    src = {
        "SeriesName": "การผลิต",
        "SeriesYAixTitle": "เครื่อง",
        "SeriesTitle": factories.LABELS["040"] + " (28191 : 040)",
        "SeriesData": "JAN-68=2",
    }
    key = ("040", "made", 2025, 1)
    assert factories.chart([src], "040")[key] == 2
    assert factories.chart([src, src], "040")[key] is None
    assert factories.chart([dict(src, SeriesYAixTitle="kg")], "040")[key] is None
    data = {
        ("040", k, 2025, 1): v for k, v in dict(made=2, domestic=0, export=4, closing=0).items()
    }
    assert factories.between(data, "040", 2025, 1) is None
    data["040", "closing", 2024, 12] = 3
    r = factories.between(data, "040", 2025, 1)
    assert (r["draw"], r["unassigned"]) == (3, 1)


def test_roles_dated_lookback_and_stopping_rules():
    def edge(a, b, c, day="2026-02-04"):
        return [a, b, c, day, "source", "reported"]

    rows = [
        edge("model", "manufacturer", "factory"),
        edge("factory", "consolidated_by", "parent"),
        edge("parent", "reported_group", "factory"),
        edge("parent", "jurisdiction", "CN", "2026-03-01"),
        edge("factory", "jurisdiction", "TH"),
        edge("model", "shared_counsel", "parent"),
        edge("model", "declared_origin", "TH"),
        edge("factory", "reported_manufacture", "CN"),
    ]
    edges = chains.graph({"sources": {"source": {}}, "edges": rows})
    assert not chains.trace(edges, "model", "CN", "2026-02-28")["target_paths"]
    r = chains.trace(edges, "model", "CN", "2026-03-01")
    assert r["target_channels"] == ["manufacturer_group_link"]
    assert len(r["target_paths"]) == 1 and r["target_paths"][0]["different_report_dates"]
    assert len(r["stop_at"]) == 2 and len(r["other_countries"]) == 2
    assert not chains.trace(edges, "model", "CN", "2026-03-01", age=10)["target_paths"]
    assert chains.trace(edges, "model", "TH")["target_channels"] == [
        "declared_origin",
        "manufacturer_jurisdiction",
    ]


def test_alternative_bill_proves_possibility_only():
    record = {
        "origin": "KR",
        "variants": [
            {"assembly": "KR", "compressor": ["KR", "KR"]},
            {"assembly": "KR", "compressor": ["CN", "KR"]},
        ],
    }
    r = chains.component_summary(record, "CN")
    assert r["named_inputs"] == "some" and r["compressors_per_unit"] == [0, 1]
    del record["variants"][0]["compressor"]
    assert chains.component_summary(record, "CN")["compressors_per_unit"] is None


def test_rejected_molecules_and_missing_mass():
    assert molecules.atoms("Al(OH)3") == {"Al": 1, "O": 3, "H": 3}
    for bad in ("Al(OH3", "H0", "()", "2O", "Al3+", "Xx", "(H()))"):
        with pytest.raises(ValueError):
            molecules.atoms(bad)
    with pytest.raises(ValueError):
        molecules.equation({"Al2O3": 1}, {"Al": 2})
    for invalid in ((1, 50, 0), (-2, 50, 90), (1, 120, 95)):
        with pytest.raises(ValueError):
            molecules.upstream(*invalid)
    assert molecules.upstream(5, 45, 90)["primary_al_t"] == 2.5


def test_integer_mix_against_all_dispatches():
    rng = Random(103)
    for _ in range(250):
        caps = {k: rng.randrange(16) for k in range(3)}
        a, b = ({k: rng.randrange(5) for k in caps} for _ in range(2))
        if min(sum(a.values()), sum(b.values())) == 0:
            with pytest.raises(ValueError, match="finite"):
                molecules.ceiling(caps, a, b)
            continue
        options = []
        for n in range(32):
            legal = [
                x for x in range(n + 1) if all(a[k] * x + b[k] * (n - x) <= caps[k] for k in caps)
            ]
            span = molecules.choices(n, caps, a, b)
            assert legal == ([] if not span else list(range(span[0], span[1] + 1)))
            if legal:
                options.append((n, span))
        assert molecules.ceiling(caps, a, b) == dict(
            zip(("units", "a_interval"), options[-1], strict=True)
        )


def test_household_denominators_and_replicates():
    for year, lower, higher in [(2020, 6, 15), (2024, 4, 13)]:
        assert service_rules.income(lower, year) == "low"
        assert service_rules.income(lower + 1, year) == "middle"
        assert service_rules.income(higher, year) == "high"
    assert service_rules.cell(4, 1500) == (True, True)
    assert service_rules.decisions(3, 1, 2, 1, 0, 0)["duration"] == "open"
    assert survey.jackknife([1] + [2] * 60)["se"] == pytest.approx(sqrt(59))
    assert survey.jackknife([1] * 60 + [None])["se"] is None
    with pytest.raises(ValueError):
        survey.jackknife([1] * 60)


def test_doubling_includes_equality():
    assert plant.summary(500)["nominal_double"]
    assert not plant.summary(501)["nominal_double"]
    assert plant.summary(737)["extra_pct_of_cap_for_double"] == 47.4
    with pytest.raises(ValueError):
        plant.summary(0)


def test_deterred_pressure_loses_its_private_premium():
    base = investment.Pressure().play()
    partial = investment.Pressure(loss=3, benefit=4).play()
    strong = investment.Pressure(loss=1, benefit=2).play()
    assert investment.funding(base, partial, 3, 4, 3, 4)["minimum"] == 0
    tie = investment.funding(base, strong, 3, 4, 3, 5)
    assert not tie["build"] and tie["fee"] == 0
    above = investment.funding(base, strong, 3, 4, 4, 5)
    assert above["build"] and above["minimum"] == 15 and above["net_gain"] == 5
    with pytest.raises(ValueError):
        investment.funding(base, strong, 3, 4, 6, 5)
