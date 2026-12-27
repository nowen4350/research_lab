"""Independent checks on paid execution, the next slot and the public game."""

import json
from dataclasses import replace
from itertools import combinations, product
from pathlib import Path

import duckdb
import pytest
from scarcity import Uses, Work, firm_cost, offers, response, software, value

HERE = Path(__file__).parent


def test_every_fill_including_idle_and_partial_workflows():
    # Allow arbitrary assignments to each tool, even leaving usable requests idle.
    cases = 0
    for count, batch in product(range(4), range(1, 4)):
        fills = {(sum(q), sum(x > 0 for x in q)) for q in product(range(batch + 1), repeat=count)}
        for gross, run, build, setup, minutes in product(
            (0, 2, 5), (1, 2, 3), (0, 4), (0, 2), (1, 2)
        ):
            app = Uses(count, batch, gross, run, build, setup, minutes)
            for runtime, time in product((0, 1, 2, 5, 9), (0, 1, 2, 5, 9, 18)):
                net, neg, q = max(
                    (gross * n - run * n - k * (build + setup), -k, n)
                    for n, k in fills
                    if n <= runtime and n * minutes <= time
                )
                assert app.solve(runtime, time) == {
                    "requests": q,
                    "tools": -neg,
                    "value": net,
                    "run_bill": q * run,
                    "uses_minutes": q * minutes,
                }
                cases += 1
    assert cases == 25920


def test_batch_boundaries_and_reported_experiments():
    rows = software()
    for key, totals in {
        "priced": (0, 0, 0, 0, 0),
        "free": (3200, 4800, 3200, 6400, 3200),
        "deployment_free_too": (4800, 7200, 4800, 9600, 4808),
        "costly_runtime": (0, 0, 0, 0, 0),
    }.items():
        names = ("base", "more_time", "more_compute", "more_both", "one_extra_task")
        assert tuple(rows[key][n]["value"] for n in names) == totals
    assert rows["free"]["base"] == {
        "requests": 600,
        "tools": 50,
        "value": 3200,
        "run_bill": 1200,
        "uses_minutes": 1200,
    }
    free = Uses(build=0)
    for slots in range(1202):
        full, partial = divmod(min(slots, 1200), 12)
        answer = free.solve(slots, 2 * slots)
        assert answer["value"] == full * 64 + max(0, 8 * partial - 32)
        assert answer["tools"] == full + (partial > 4)
        assert answer["requests"] == full * 12 + (partial if partial > 4 else 0)


def test_single_use_saving_and_complement():
    for margin, build, adoption in product(range(5), repeat=3):
        paid = Uses(1, 6, 1 + margin, 1, build, adoption, 1)
        free = replace(paid, build=0)
        prev = 0
        for slots in range(7):
            gain = free.solve(slots, 6)["value"] - paid.solve(slots, 6)["value"]
            assert gain == min(build, max(0, slots * margin - adoption))
            assert gain >= prev
            prev = gain


def test_market_for_operator_time():
    # Charge two per minute. This price clears even with strict entry.
    high = Uses(workflows=50, build=0)
    low = replace(high, gross=8)
    demand = [
        replace(group, execution=2 + 2 * group.minutes).solve(900, 2400) for group in (high, low)
    ]
    assert [x["requests"] for x in demand] == [600, 0]
    assert sum(x["uses_minutes"] for x in demand) == 1200
    assert sum(x["value"] for x in demand) == 800
    assert high.solve(900, 1200)["value"] == 800 + 1200 * 2


def test_reallocation_and_incidence():
    # Count optimal plans by enumerating subsets, retaining the tie on least capacity.
    menu = [
        Work(12, 0, 2, 2, 1),
        Work(14, 16, 2, 1, 1),
        Work(7, 4, 2, 1, 2),
        Work(6, 4, 2, 2, 0),
        Work(1, 0, 2, 1, 0),
    ]
    signs = set()
    comparisons = 0
    for jobs in product(menu, repeat=3):
        for review in range(4):
            previous = (0, 0)
            for cap in range(5):
                results = []
                for free in (False, True):
                    plans = []
                    for size in range(4):
                        for subset in combinations(jobs, size):
                            slots = sum(w.slots for w in subset)
                            if slots <= cap and sum(w.review for w in subset) <= review:
                                net = sum(w.benefit - w.run for w in subset)
                                if not free:
                                    net -= sum(w.build for w in subset)
                                plans.append((net, -slots, -size))
                    result = value(jobs, cap, review, free)
                    chosen = [w for w, k in zip(jobs, result["adopt"], strict=True) if k]
                    assert sum(w.slots for w in chosen) == result["slots"]
                    assert sum(w.review for w in chosen) <= review
                    assert result["execution_bill"] == sum(w.run for w in chosen)
                    assert result["value"] == sum(
                        w.benefit - w.run - (0 if free else w.build) for w in chosen
                    )
                    assert (result["value"], -result["slots"], -len(chosen)) == max(plans)
                    results.append(result["value"])
                paid, waived = results
                old_paid, old_waived = previous
                assert paid >= old_paid and waived >= max(paid, old_waived)
                change = (waived - old_waived) - (paid - old_paid)
                assert change == (waived - paid) - (old_waived - old_paid)
                if cap:
                    signs.add((change > 0) - (change < 0))
                    comparisons += 1
                previous = paid, waived
    assert signs == {-1, 0, 1} and comparisons == 2000


def test_switching_and_review():
    cases = offers()
    for key, values in {
        "displacement": (0, 10, 12, 12),
        "both_fit": (10, 10, 12, 22),
        "uptake": (0, 0, 0, 12),
        "limited": (0, 0, 0, 4),
        "time_also_missing": (0, 0, 0, 0),
    }.items():
        a, b = cases[key]["priced"], cases[key]["free"]
        assert tuple(x[y]["value"] for x in (a, b) for y in ("without", "with")) == values
        for row in (a, b):
            loss = row["with"]["value"] - row["without"]["value"]
            assert row["loss"] == loss
            assert row["outcome"] == response(loss)
            assert row["high_refusal"] == response(loss, refusal=14)
            assert row["expensive_to_act"] == response(loss, cost=12)
            assert row["no_value_from_harm"] == "no_demand"
    change = cases["displacement"]
    assert [change[k]["with"]["slots"] for k in ("priced", "free")] == [2, 1]
    assert [change[k]["with"]["execution_bill"] for k in ("priced", "free")] == [2, 2]


def test_value_of_second_half_of_anode_flow():
    # Reuse the published scenarios. Compare one indivisible award at a fixed extra fee.
    source = HERE.parent / "trade-stop" / "solar_battery_results.json"
    line = json.loads(source.read_text())["battery"]
    losses = line["loss_million_by_usable_pct"]
    assert line["order_million"] == 1026
    gains = []
    for day in ("90", "30"):
        half, full = (losses[share][day] for share in ("50", "100"))
        assert 0 <= full <= half <= line["order_million"]
        gains.append(half - full)
    assert gains == pytest.approx([252.038499, 420.064165], abs=1e-6)
    assert gains[0] < 300 < gains[1]
    assert gains[1] - gains[0] == pytest.approx(
        (losses["100"]["90"] - losses["100"]["30"]) - (losses["50"]["90"] - losses["50"]["30"])
    )
    # Earlier acceptance buys 150 days of flow at the same daily rate instead of 90.
    assert gains[0] / 90 == pytest.approx(gains[1] / 150, abs=1e-8)
    assert gains[1] < 300 * 150 / 90 == 500


def test_all_game_nodes_including_indifference():
    # Terminal payoffs are (controller, buyer, path). Earlier option wins each tie.
    seen = set()
    count = 0
    for loss, price, harm, cost, ask, prize in product(range(6), repeat=6):
        after_refusal = max(
            (-ask, 0, "withdraw"),
            (harm - cost - ask, -loss, "denial"),
            key=lambda x: x[0],
        )
        after_request = max(after_refusal, (prize - ask, -price, "concession"), key=lambda x: x[1])
        result = max((0, 0, "no_demand"), after_request, key=lambda x: x[0])[2]
        assert result == response(loss, price, cost, ask, prize, benefit=harm)
        assert (result == "denial") == (cost + ask < harm and loss <= price)
        assert (result == "concession") == (cost < harm and price < loss and ask < prize)
        if harm == loss:
            assert result == response(loss, price, cost, ask, prize)
            assert (result == "denial") == (cost + ask < loss <= price)
        seen.add(result)
        count += 1
    assert count == 46656 and seen == {"denial", "concession", "no_demand"}


def test_anticipated_backup_and_changed_payoffs():
    def burden(loss, price):
        path = response(loss, refusal=price)
        return {"no_demand": 0, "concession": price, "denial": loss}[path]

    assert burden(12, 6) == 6 < 3 + burden(4, 6) == 7
    assert burden(12, 14) == 12 > 3 + burden(4, 14) == 7
    assert 3 + burden(3, 6) == 3 < burden(12, 6)
    assert response(12, benefit=0) == response(12, cost=12) == "no_demand"
    assert response(12, prize=1) == "no_demand"
    assert response(0, benefit=4) == "denial"


def test_separate_software_and_hosting_keep_blanks():
    sql = (HERE / "free_build.sql").read_text()
    with duckdb.connect() as db:
        db.execute("""
            ATTACH ':memory:' AS base;
            CREATE TABLE base.industries AS SELECT * FROM (VALUES
                ('511200','publisher',50,100), ('541511','programmer',25,100),
                ('518200','host',150,200), ('buyer','buyer',120,400)
            ) t(industry,title,intermediate_m,output_m);
            CREATE TABLE base.flows AS SELECT * FROM (VALUES
                ('buyer','511200','purchases',4.0), ('buyer','541511','purchases',NULL),
                ('buyer','518200','purchases',8.0), ('buyer','518200','requirements',NULL),
                ('buyer','511200','requirements',0.1), ('buyer','541511','requirements',0.2)
            ) t(industry,input_code,series,amount)
        """)
        assert db.execute(sql).fetchall() == [
            ("buyer", "buyer", "hosting", 200, None),
            ("buyer", "buyer", "software", None, 2000),
        ]
        db.execute("UPDATE base.flows SET amount=0 WHERE amount IS NULL")
        db.execute("UPDATE base.industries SET intermediate_m=NULL WHERE industry='541511'")
        assert db.execute(sql).fetchall() == [
            ("buyer", "buyer", "hosting", 200, 0),
            ("buyer", "buyer", "software", 100, None),
        ]


def test_reconcile_remaining_expenses_to_statement_lines():
    companies = json.loads((HERE / "bottleneck-files.json").read_text())["companies"]
    results = firm_cost(companies)
    # Annual cost of revenue, selling and general administration, in original units.
    for key, costs in {
        "Microsoft": 87831 + 25654 + 7223,
        "Cloudflare": 552525 + 920817 + 389311,
    }.items():
        residual = 100 * costs / companies[key]["revenue"]
        assert results[key]["remaining_expenses_pct"] == round(residual, 3)
        assert results[key]["margin_if_all_rd_removed_pct"] == round(100 - residual, 3)
    assert results["Cloudflare"]["operating_margin_pct"] < 0


def test_invalid_domains():
    with pytest.raises(ValueError):
        Work(1, 0, 0, 1, 1)
    with pytest.raises(ValueError):
        Uses(minutes=0).solve(1, 1)
    with pytest.raises(ValueError):
        response(3, benefit=-1)
    with pytest.raises(ValueError):
        value([], 1, 1, False)
