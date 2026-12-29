"""The historical graph, the conditional decision and the boundary of the shortcut."""

from dataclasses import dataclass
from fractions import Fraction as F
from functools import cache
from itertools import product

import pytest
from magnet_case import AWD, RWD, Bridge, compile_case, market, read
from magnet_market import Plant, auction, entry_game
from magnet_sources import CN, CODE, MEASURES, WORLD, compare, parse
from magnets import FEES, dependence, realized, solve
from slot_bound import Row, compile_rows, refine, score


def inputs():
    return read("magnet-graph.json"), read("magnet-files.json")["documents"]


def test_dated_program_and_count_edges():
    graph, docs = inputs()
    r = compile_case(graph, docs)
    assert r.tasks == 1 and compile_case(graph, docs, AWD).tasks == 2
    assert r.documented_increment() == 0
    assert r.gates == {"plant:Independence": "reported_qualification_for"}
    with pytest.raises(ValueError):
        compile_case(graph, docs, "design:SCRXT03.65PH")
    with pytest.raises(ValueError):
        compile_case(graph, docs, "program:LYRIQ")
    with pytest.raises(ValueError):
        compile_case(graph | {"as_of": "2025-09-30"}, docs)
    docs["mpq3.html"]["date"] = "2025-05-01"
    assert compile_case(graph, docs).gates == {"plant:Independence": "bookable_increment_for"}
    graph["edges"].append(["plant:Independence", "bookable_increment_for", RWD, "mpq3.html"])
    with pytest.raises(ValueError, match="Recheck"):
        compile_case(graph, docs)


def test_missing_wrong_and_ambiguous_inputs():
    for change in ("wrong", "late", "empty", "repeat", "zero", "weight", "no_link"):
        graph, docs = inputs()
        if change == "wrong":
            graph["edges"][3][2] = "motor:induction"
        if change == "late":
            docs["epaRWD.pdf"]["date"] = "2025-06-01"
        if change == "empty":
            graph["us_deliveries"]["2025"] = []
        if change == "repeat":
            graph["edges"].append(graph["edges"][3])
        if change == "zero":
            graph["imports"]["kg"][0][1] = 0
        if change == "weight":
            graph["edges"][0].append(10)
        if change == "no_link":
            del docs["spring.html"]
        with pytest.raises(ValueError):
            compile_case(graph, docs)


def test_country_scope_and_reset():
    base = dict(
        countries_label=WORLD,
        commodities_label=CODE + " Sintered Neodymium-iron-boron (no)",
        district_label="All Districts",
        cty_subco_label="All Country Subcodes",
        rate_prov_label="All Rate Provisions",
        time_id="April 2025",
    )
    base.update(dict.fromkeys(MEASURES, "7"))
    rows = [base, base | {"countries_label": CN}]
    raw = dict(
        data=rows, totalPages=1, totalRows=1, totalNodes=2, totalVerticalPages=0, message=None
    )
    query = dict(time=["202504"], commodities=[CODE], countries=["1", "5700"])
    labels = {"1": WORLD, "5700": CN}
    assert len(parse(raw, query, labels)) == 8
    for broken in (base, base | {MEASURES[1]: "-"}, base | {"district_label": "Elsewhere"}):
        with pytest.raises(ValueError):
            parse(raw | {"data": [base, broken]}, query, labels)
    with pytest.raises(ValueError):
        parse(raw | {"totalPages": 2}, query, labels)
    s = {202404: 3, 202405: 4, 202406: 1, 202504: 1, 202505: 4, 202506: 3}
    assert compare(s, 2025, 4, 6) == [8, 8, 2, 4, 0, 5, 6]
    assert compare(s, 2025, 5, 6) == [5, 7, 0, None, -2, None, None]


def test_controls_and_global_shock():
    case = compile_case(*inputs())
    on = market(case)
    flow = on["profile"]["2024/timely"]
    assert flow.options[0].plant.incoming == (1719, 1950, 1506, 2030, 2408, 2408)
    assert flow.rival.plant.incoming == (424, 481, 371, 506, 600, 600)
    assert flow.values() == (0, 378, 1000)
    assert sum(case.pulls["2025"]) == 12326
    exempt = market(case, Bridge(product="hypothetical outside scope"))
    assert exempt["delay"] == exempt["profile"] == on["clear"]
    assert exempt["stop"] == on["stop"] != exempt["clear"]
    for group in on.values():
        bad = group["2025/fail"]
        assert bad.rival.arrival is None and all(x.arrival is None for x in bad.options)
    with pytest.raises(ValueError):
        market(case, Bridge(product="NdFeB"))
    # Front and rear recipes differ. One leftover operation cannot build the next car.
    awd = market(compile_case(*inputs(), AWD), Bridge(tasks=999))
    assert awd["stop"]["2024/timely"].values() == (0, 499, 499)


def test_decision_with_rival_calendars_withheld():
    # No rival Plant, no simulated dispatch. The information provider returns
    # only a lot ceiling, totals and one witnessed prefix sale count.
    calls = []

    @dataclass(frozen=True)
    class Ticket:
        mode: str
        when: str

        def ceiling(self):
            return 0 if self.when == "fail" else 500

        def no_later(self, other):
            return self.mode == other.mode and self.when == "timely" and other.when == "slip"

        def floor(self, prefix):
            calls.append((self.mode, self.when, prefix))
            if (self.mode, self.when) == ("profile", "timely"):
                return 3000 - 2982 + (424 if prefix else 0)
            assert (self.mode, self.when) in (("delay", "timely"), ("stop", "slip"))
            return 500

        def value(self):
            raise AssertionError("Opened a rival calendar")

    book = market(compile_case(*inputs()))
    groups = {
        s: {h: Row(leaf.values(), Ticket(s, h.split("/")[1])) for h, leaf in g.items()}
        for s, g in book.items()
    }
    result = refine(groups, FEES).trace
    assert [r.contenders for r in result] == [(1, 2)] * 4 + [(1,)]
    assert result[-1].lower == (400, 250, 350) and result[-1].upper == (400, 308, 350)
    assert calls == [
        ("delay", "timely", False),
        ("stop", "slip", False),
        ("profile", "timely", False),
        ("profile", "timely", True),
    ]


def test_nontrivial_hidden_law_at_intermediate_resolution():
    groups = compile_rows(market(compile_case(*inputs())), Plant.build)
    limited = refine(groups, FEES, budget=2, ordered=False)
    row = score(groups, FEES, limited.floors)[1]
    assert row.regret == F(1250, 3)
    assert row.weights == {"2024/timely": F(1, 3), "2024/slip": F(2, 3)}
    assert limited.trace[-1].contenders == (1, 2)


def test_each_critical_price_can_flip_the_choice():
    groups = compile_rows(market(compile_case(*inputs())), Plant.build)
    n = 0
    for p, d, s in product([0, 399, 400, 401, 500], repeat=3):
        # Rival demand can differ by signal. A's pull does not affect its bid.
        values = {row.rival: 0 for rows in groups.values() for row in rows.values()}
        for signal, delay, x in (
            ("profile", "timely", p),
            ("delay", "timely", d),
            ("stop", "slip", s),
            ("stop", "timely", 500),
        ):
            values[groups[signal]["2024/" + delay].rival] = x
        r = [w.regret for w in score(groups, FEES, values)]
        m = min(p, d, s)
        assert r[0] >= 400 and r[2] == 350
        assert (r[1] < 350) == (m > 400) and (r[1] == 350) == (m == 400)
        n += 1
    assert n == 125


def test_same_totals_and_different_choice():
    case = compile_case(*inputs())
    base, smooth = market(case), market(case, Bridge(smooth=True))
    left, right = (g["profile"]["2024/timely"] for g in (base, smooth))
    for a, b in zip((*left.options, left.rival), (*right.options, right.rival), strict=True):
        assert a.plant.orders == b.plant.orders
        assert sum(a.plant.incoming) == sum(b.plant.incoming)
    full = solve(base)[0]
    assert full["calendars"] == [32, 12] and full["regret"] == [400, 308, 350]
    assert solve(smooth)[0]["regret"] == [400, 354, 350]
    late = realized(smooth["profile"], {"2024/slip": 1})
    assert late["bids"] == [0, 0, 810, 206]
    assert late["net"] == [0, -100, 254]
    assert solve(market(case, Bridge(b_stock=218)))[0]["choose"] == ["standard", "rush"]


def test_one_signal_one_price_even_with_failed_delivery():
    book = market(compile_case(*inputs()))
    group = book["stop"]
    law = {"2024/timely": 1, "2025/fail": 1}
    bought = auction(group, law, 1, 100)
    assert bought.bids == (500, 250) and bought.sale == ("A", 250)
    assert bought.net == 150 and bought.paths["2025/fail"].net_a == -350
    assert bought.paths["2024/timely"].displaced == 500
    assert realized(group, law)["hindsight"] == 325
    assert realized(book["profile"], {"2024/timely": 1})["outputs"]["2024/timely"] == [
        [12021, 3424, 0, 0, 442],
        [12021, 3424, 0, -100, 64],
        [13021, 2982, 442, 208, 0],
    ]


def test_entry_moves_the_price_and_quantity():
    leaf = market(compile_case(*inputs()))["profile"]["2025/timely"]
    assert leaf.values() == (0, 305, 305) and leaf.rival.value() == 442
    for k in range(887):
        fee = F(k, 2)
        first = entry_game(leaf, FEES, fee, "A")
        second = entry_game(leaf, FEES, fee, "B")
        assert first.action == int(fee >= 137) and second.action == int(fee >= 442)
        assert first.entered == (fee < 137) and second.entered == (fee < 442)
        if 137 <= fee < 442:
            assert first.outcome.a.total - second.outcome.a.total == 305
            assert first.outcome.b.total - second.outcome.b.total == -442


def test_preserving_marginals_can_reverse_purchase():
    group = market(compile_case(*inputs()))["profile"]
    examples = dependence(group)
    for law, net, _ in examples.values():
        assert sum(law.values()) == 16
        assert law["2024/timely"] + law["2024/fail"] == 12
        assert law["2024/timely"] + law["2025/timely"] == 12
        assert net == [0, -100, F(695 * law["2024/timely"] - 137 * 12, 16) - 350]
    assert examples["aligned"][2] == "rush"
    assert examples["product"][2] == examples["opposed"][2] == "skip"


def test_all_protected_supply_levels():
    """Full opposing values for all 2,433 possible uniform monthly caps."""
    case = compile_case(*inputs())
    rival = {leaf.rival: leaf.rival.value() for g in market(case).values() for leaf in g.values()}
    assert max(case.normal) == 2432
    for d in range(max(case.normal) + 1):
        book = market(case, Bridge(protected_a=d))
        assert book["clear"]["2024/timely"].options[1].plant.incoming == case.normal
        assert book["stop"]["2024/timely"].options[1].plant.incoming == tuple(
            min(k, d) for k in case.normal
        )
        groups = compile_rows(book, cache(Plant.build))
        regrets = [w.regret for w in score(groups, FEES, rival)]
        assert (regrets[1] == min(regrets)) == (d <= 2208)
        assert (regrets[0] == min(regrets)) == (d >= 2208)
        assert regrets[2] > min(regrets)
    with pytest.raises(ValueError):
        market(case, Bridge(protected_a=-1))


def test_worst_law_can_be_a_mixture_on_the_real_calendar():
    book = market(compile_case(*inputs()), Bridge(protected_a=2000))
    full = solve(book)[0]
    assert full["regret"] == [400, 158, 350]
    assert full["witnesses"][1] == ["rush", "stop", {"2024/timely": F(1, 2), "2024/slip": F(1, 2)}]
    net = [realized(g, {h: 1})["net"] for g in book.values() for h in g]
    assert max(max(v) - v[1] for v in net) == 112
