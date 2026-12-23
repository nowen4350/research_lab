import pytest
from ledger import read
from next_supply import change, energy, errors, net, realization, result, share


def unit(i, sheet, mw=120, tech="Solar Photovoltaic", status="OP", **dates):
    record = {
        "Plant ID": 1,
        "Generator ID": str(i),
        "Technology": tech,
        "Net Summer Capacity (MW)": mw,
        "Status": f"({status})",
    }
    for prefix in ("Operating", "Planned Operation", "Planned Retirement", "Retirement"):
        year, month = dates.get(prefix.replace(" ", "_"), (None, None))
        record |= {prefix + " Year": year, prefix + " Month": month}
    return sheet, record


def solar(rows, vintage=2026, target=2027):
    return {k: v["solar_pv"] for k, v in change(rows, vintage, target).items()}


BASE = unit(0, "Operating", Operating=(2010, 1))


def test_midyear_events_are_differences_in_annual_average():
    rows = [
        BASE,
        unit(1, "Operating", Operating=(2026, 6)),  # Half of 2026, all of 2027.
        unit(2, "Planned", Planned_Operation=(2027, 3)),
        unit(3, "Operating", Operating=(1990, 1), Planned_Retirement=(2027, 9)),
        unit(4, "Retired", Operating=(1990, 1), Retirement=(2026, 4)),
        unit(5, "Planned", Planned_Operation=(2028, 1)),
        unit(6, "Retired", Operating=(1990, 1), Retirement=(2025, 12)),
    ]
    got = solar(rows)
    assert got == pytest.approx({"carryover": 60 - 40, "additions": 90, "retirements": 30})


@pytest.mark.parametrize("start", [(2025, 5), (2026, 2), (2026, 12), (2027, 7)])
@pytest.mark.parametrize("end", [None, (2027, 8), (2027, 12), (2028, 3)])
def test_split_matches_direct_time_online(start, end):
    dates = {"Operating": start} | ({"Planned_Retirement": end} if end else {})
    got = solar([BASE, unit(1, "Operating", **dates)])
    assert net(got) == pytest.approx(120 * (share(start, end, 2027) - share(start, end, 2026)))


def test_overdue_events_move_to_december_and_storage_is_omitted():
    rows = [
        BASE,
        unit(1, "Planned", Planned_Operation=(2026, 2)),
        unit(2, "Operating", Operating=(1990, 1), Planned_Retirement=(2024, 2)),
        unit(3, "Planned", tech="Batteries", Planned_Operation=(2027, 1)),
        unit(4, "Operating", status="OS", Operating=(2026, 6)),
    ]
    assert solar(rows) == {"carryover": 0, "additions": 120, "retirements": 120}


def test_bad_records_fail():
    with pytest.raises(ValueError, match="Ambiguous"):
        solar([BASE, BASE])
    with pytest.raises(ValueError, match="date"):
        solar([BASE, unit(1, "Retired", Operating=(1990, 1))])
    reverse = unit(1, "Retired", Operating=(2026, 9), Retirement=(2026, 3))
    with pytest.raises(ValueError, match="exits before"):
        solar([BASE, reverse])
    with pytest.raises(ValueError, match="scope"):
        solar([])
    with pytest.raises(ValueError):
        errors([])


def test_energy_is_net_generation_before_losses():
    parts = {"carryover": {"nuclear": 1000}, "additions": {}, "retirements": {"nuclear": 500}}
    assert net(energy(parts, {"nuclear": 50})) == pytest.approx(4.38 - 2.19)


def test_adjustment_uses_only_years_complete_at_planning_date():
    data = {k: v for k, v in read("next-supply-results.json").items() if k != "summary"}
    rows = data["years"]
    assert sorted(rows) == [str(y) for y in range(2019, 2026)]
    changed = {**rows, "2023": {**rows["2023"], "later": dict.fromkeys(rows["2023"]["later"], 1e6)}}
    # The November 2023 list, used for 2024, predates complete 2023 records.
    assert realization(changed, 2023) == realization(rows, 2023)
    assert realization(changed, 2024) != realization(rows, 2024)
    assert realization(rows, 2019) is None


def test_saved_aggregates_reproduce_and_reconcile():
    saved = read("next-supply-results.json")
    assert result({k: v for k, v in saved.items() if k != "summary"}) == saved
    plan = saved["plan_2027"]
    assert sum(plan["listed_net_by_technology_twh"].values()) == pytest.approx(
        net(plan["listed"]), abs=0.01
    )
    power = read("power-inputs.json")["us_net_generation_twh"]
    assert all(saved["generation_twh"][k] == v for k, v in power.items() if k != "2019")
