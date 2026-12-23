"""The broker measures posts. The price panel measures settlements. Neither counts use."""

from datetime import datetime, timedelta
from itertools import product
from zoneinfo import ZoneInfo

import pytest
from gpu_market import SITE, category, facts, rack_kw, rows
from ledger import read
from rental_prices import END, MARKETS, cents, change, compare, example, fortnight, silicon

ITEM = """
<li data-testid="listing-row">
  <h2><a href="/listings/one">New cooling &amp; power</a></h2>
  <p data-testid="row-id">ID: 00000000-0000-0000-0000-000000000001</p>
  <span data-testid="listing-category">Colo</span>
  <span data-testid="listing-sold">Sold</span>
</li>"""


def test_posts_follow_cursors_and_count_ids_not_titles():
    url = SITE + "listings?category=Colo"
    pages = {
        url: ITEM + '<a href="/listings?category=Colo&amp;cursor=a" rel="next">More</a>',
        url + "&cursor=a": ITEM.replace("0001", "0002"),
    }
    entries = category(pages, "Colo")
    assert len(entries) == 2
    assert all(r.sold and r.title == "New cooling & power" for r in entries.values())
    pages[url + "&cursor=a"] = ITEM
    with pytest.raises(ValueError, match="Repeated ID"):
        category(pages, "Colo")
    with pytest.raises(ValueError, match="Empty"):
        rows("")
    with pytest.raises(ValueError, match="Repeated listing"):
        rows(ITEM * 2)


def test_private_and_condition_fields():
    with pytest.raises(ValueError, match="visibility"):
        rows(ITEM.replace("listing-sold", "listing-private"))
    assert facts("<dt>Availability</dt><dd>Used next week</dd>") == {}
    label = "<dt>Condition</dt><dd>Used</dd>"
    assert facts(label) == {"Condition": "Used"}
    with pytest.raises(ValueError, match="Repeated Condition"):
        facts(label * 2)


def test_density_preserves_unknowns_and_rejects_unit_changes():
    assert rack_kw("About 30 to 35 kW per cabinet") == 35
    assert rack_kw("17.5 kW") == 17.5
    assert rack_kw("Subject to engineering review") is None
    assert rack_kw("") is None
    with pytest.raises(ValueError):
        rack_kw("2 MW")


def test_market_partitions_and_missing_condition_bounds():
    data = read("gpu-market-results.json")
    assert data["front_page"] == {"Colo": 18, "GPUs": 12}
    cards, halls = data["hardware"], data["space"]
    for panel, key in [(cards, "public_conditions"), (halls, "public_statuses")]:
        visible = panel["posts"] - panel["sold_badge"] - panel["private_without_sold_badge"]
        assert visible == sum(panel[key].values()) > 0
    unsold = cards["posts"] - cards["sold_badge"]
    assert unsold == 46
    assert (
        cards["used_if_missing_all_no_or_all_yes"]
        == [cards["public_conditions"]["Used"], unsold - cards["public_conditions"]["New"]]
        == [6, 28]
    )
    assert cards["canceled"] == {"posts": 3, "gpu_positions_if_distinct": 25 * 72 + (250 + 120) * 8}
    assert halls["highest_displayed_kw"] == 35 < halls["request_min_kw_per_rack"] == 140
    assert halls["at_least_requested_density"] == 0 < halls["numeric_rack_density_fields"] == 12


def test_calendar_includes_clock_change_and_checks_each_model():
    zone = ZoneInfo("America/New_York")
    days = [END - timedelta(days=89 - i) for i in range(90)]
    data = [
        {
            "timestamp": datetime(d.year, d.month, d.day, tzinfo=zone).isoformat(),
            "index_value": 1.24,
        }
        for d in days
    ]
    series = {"success": True, "gpu_type": "B300", "data": data}
    assert cents(series, "B300") == [124] * 90
    with pytest.raises(ValueError, match="Wrong price"):
        cents(series, "B200")
    data[20]["index_value"] = 0.001
    with pytest.raises(ValueError, match="whole cents"):
        cents(series, "B300")
    data[20] = data[21]
    with pytest.raises(ValueError, match="displaced"):
        cents(series, "B300")
    with pytest.raises(ValueError):
        cents({**series, "data": []}, "B300")


def test_sensitivity_uses_adjacent_equal_windows_with_common_end_date():
    result = compare([10] * 30 + [40] * 30 + [20] * 30)
    assert result["mean_change_pct"] == result["median_change_pct"] == -50
    assert result["mean_vs_first_pct"] == 100
    assert result["equal_gross_constant_hours_change_pct"] == 100
    assert compare(list(range(90, 0, -1)))["lower_at_widths_7_to_45"] == 39
    assert compare([10] * 90)["lower_at_widths_7_to_45"] == 0
    with pytest.raises(ValueError):
        compare([1] * 89)


def test_revenue_ceiling_against_all_short_sales_schedules():
    # Include zeros, ties, variable daily rates and sales concentrated on high-price days.
    for prices in product(range(4), repeat=3):
        if not sum(prices):
            continue
        for limit in range(1, 4):
            gross = [
                sum(p * q for p, q in zip(prices, sales, strict=True))
                for sales in product(range(limit + 1), repeat=3)
            ]
            for old in range(limit + 1):
                scenario = example(5, sum(prices), old, limit)
                assert scenario["maximum_cents"] == max(gross)
                assert scenario["can_match"] == any(x >= old * 5 for x in gross)
    with pytest.raises(ValueError):
        example(5, 4, 5, 4)


def test_published_windows_and_b300_threshold():
    record = read("rental-results.json")
    assert record["through"] == "2026-12-22" and record["days_per_window"] == 30
    panel = record["markets"]
    assert set(panel) == set(MARKETS)
    for row in panel.values():
        first, prior, latest = row["sum_daily_cents"]
        assert row["mean_usd_per_gpu_hour"] == [round(v / 3000, 4) for v in (first, prior, latest)]
        assert row["mean_change_pct"] == change(latest, prior) < 0
        assert row["median_change_pct"] < 0
        assert row["mean_vs_first_pct"] == change(latest, first)
        assert row["equal_gross_constant_hours_change_pct"] == change(prior, latest)
    assert [m for m, r in panel.items() if r["mean_vs_first_pct"] < 0] == ["B300"]
    _, prior, latest = panel["B300"]["sum_daily_cents"]
    assert record["b300_scenario"] == example(prior, latest)
    assert prior * 89 < latest * 100 < prior * 90
    assert 90 * prior - 100 * latest == 4670


def test_pairing_ignores_banner_and_extra_day_but_rejects_gaps():
    days = [END + timedelta(days=i) for i in range(-28, 2)]
    entries = [
        f'<tr><th scope="row">{d:%b} {d.day}, {d.year}</th><td>1.{i:02}</td></tr>'
        for i, d in enumerate(days)
    ]
    page = (
        "neo-cloud segment 90% (7D)<table>B300 rental price trend" + "".join(entries) + "</table>"
    )
    assert silicon(page, "B300") == list(range(101, 129))
    for missing in [page.replace(entries[2], ""), page.replace(entries[3], entries[4])]:
        with pytest.raises(ValueError, match="thirty"):
            silicon(missing, "B300")
    with pytest.raises(ValueError, match="Wrong Silicon"):
        silicon(page, "A100")
    with pytest.raises(ValueError, match="four complete"):
        fortnight([100] * 29)
    assert fortnight([100] * 14 + [150] * 14)["change_14d_pct"] == 50


def test_same_dates_two_benchmarks_five_families():
    record = read("rental-comparison.json")
    assert (record["from"], record["through"]) == ("2026-11-25", "2026-12-22")
    families = record["families"]
    assert set(families) == {"A100", "H100", "H200", "B200", "B300"}
    for pair in families.values():
        assert set(pair) == {"ornn", "silicon_data"}
        for panel in pair.values():
            a, b, c, d = panel["weekly_sums_cents"]
            assert panel["change_14d_pct"] == change(c + d, a + b)
            assert panel["change_7d_pct"] == change(d, c)
        assert pair["ornn"]["change_14d_pct"] < 0 < pair["silicon_data"]["change_14d_pct"]
    assert {k for k, v in families.items() if v["silicon_data"]["change_7d_pct"] < 0} == {
        "B200",
        "B300",
    }
