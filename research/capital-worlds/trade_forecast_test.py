"""Small synthetic checks for the dated Census replay. No empirical outcomes here."""

import io
import json
import math
import random
import subprocess
import sys
from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path
from zipfile import ZipFile, ZipInfo

import pytest
import trade_forecast
from trade_forecast_challenge import candidates, generate, path_counts, public_new, radius, smoothed
from trade_forecast_data import (
    CLASSES,
    HERE,
    LAST,
    ROOT,
    TITLES,
    Report,
    check,
    cutoff,
    encode,
    month,
    parse,
    read_panel,
    release_date,
    sha,
    sources,
)
from trade_forecast_early import ABSENT, LEDGER, Preliminary, documents, timely
from trade_forecast_forms import bounds, form_points, generate_forms, public_forms
from trade_forecast_forms_data import GOODS, detail, parse_line, select
from trade_forecast_forms_score import match_kg, score_products, summarize_matches
from trade_forecast_lock import public_check, summary, validate
from trade_forecast_model import (
    DEVELOP,
    METHODS,
    available,
    events,
    features,
    interval,
    predict,
    ridge,
    simple,
)
from trade_forecast_score import aggregate, loss, paired, score_new, score_one, within_class_offset
from trade_forecast_vintage import compare_columns, preliminary_audit, rescore


def reports(n=86):
    rng = random.Random(99)
    return [
        Report(
            t,
            month(t + 2, 7),
            tuple(rng.randrange(500, 3000) for _ in range(6)),
            tuple(rng.randrange(500, 3000) for _ in range(6)),
        )
        for t in range(n)
    ]


def example_pages():
    pages = ["FOR RELEASE AT 8:30 AM EST, FEBRUARY 6, 2019 FINAL STEEL PRODUCTS NOVEMBER 2018"]
    for name, title in zip(("2", "2a", "2b", "2c"), TITLES, strict=True):
        pages.append(
            f"Not seasonally adjusted Exhibit {name}. U.S. Imports for consumption of "
            f"{title}Steel Products From Selected Countries and Areas\n"
            "Quantity in metric tons/value in thousands of dollars. Rounding.\n"
            "2018 Data November October November October Final Final Final Final\n"
            "Areas Quantity Value\n"
            f"Total Census Basis {'3,300 6,000' if name == '2' else '1,100 2,000'} "
            "999 998 997 996 995 994\n"
            f"China {'300 600' if name == '2' else '100 200'} 888 887 886 885 884 883\n"
            "Hong Kong 0 0 0 0 0 0 0 0\n"
        )
    return pages


def test_exhibit_current_column_country_and_class_order():
    pages = example_pages()
    row, tables = parse(94, pages[:1] + pages[2:] + pages[1:2])
    assert row.release == date(2019, 2, 6)
    assert row.tonnes == (100, 100, 100, 1000, 1000, 1000)
    assert row.usd_k == (200, 200, 200, 1800, 1800, 1800)
    assert tables[1][0][2] == 888


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("China ", "Taiwan "),
        ("China ", "China 1 2\nChina "),
        ("1,100", "bad"),
        ("metric tons", "net tons"),
        ("November", "July"),
        ("2018", "2017"),
        ("Exhibit 2a.", "Exhibit 2b."),
        ("100 200", "199 200"),
        ("Final Final", "Preliminary Final"),
    ],
)
def test_exhibit_rejects_changed_scope_or_incomplete_data(old, new):
    pages = example_pages()
    assert old in pages[2]
    pages[2] = pages[2].replace(old, new)
    with pytest.raises(ValueError):
        parse(94, pages)


def test_invalid_cover_and_companion():
    with pytest.raises(ValueError, match="before month end"):
        release_date(94, example_pages()[0].replace("2019", "2018"))
    with pytest.raises(ValueError, match="companion"):
        release_date(4, example_pages()[0], "other report")


def test_official_marker_is_zero_only_with_the_definition():
    pages = example_pages()
    pages[1] = pages[1].replace("China 300", "China 200")
    pages[2] = pages[2].replace("China 100", "China (-)")
    with pytest.raises(ValueError, match="zero notation"):
        trade_forecast.census_zero(pages[2])
    pages[2] = trade_forecast.census_zero(
        pages[2].replace(
            "Rounding.", "(-) Represents zero or less than one half of measurement shown. Rounding."
        )
    )
    assert parse(94, pages)[0].tonnes[:3] == (0, 100, 100)
    with pytest.raises(ValueError, match="Bad China row"):
        parse(
            94,
            [
                *pages[:2],
                trade_forecast.census_zero(pages[2].replace("China 0", "China 1(-)2")),
                *pages[3:],
            ],
        )


def test_delayed_report_and_future_mutations_do_not_change_a_prediction():
    t = DEVELOP.start
    history = reports()
    history[t - 3] = replace(history[t - 3], release=cutoff(t))
    assert available(history, t)[-1].t == t - 4
    expected = predict(history, [t])
    assert expected[0]["h"] == 4
    altered = history[: t - 3] + [
        replace(r, tonnes=(10**8,) * 6, usd_k=(1,) * 6) for r in history[t - 3 :]
    ]
    assert predict(altered, [t]) == expected == predict(history[: t - 3], [t])
    assert predict(altered, [t + 1]) != predict(history, [t + 1])


def test_consecutive_inputs_required():
    series = reports()
    with pytest.raises(ValueError):
        available(series[:40] + series[41:], DEVELOP.start)
    for targets in ([], [72, 72], [71], [74, 72]):
        with pytest.raises(ValueError):
            predict(series, targets)


def test_seasonal_and_constant_baselines():
    series = reports()
    t = DEVELOP.start
    prefix = available(series, t)
    assert simple(prefix, t, 0)["seasonal"] == series[t - 12].tonnes[0]
    constant = [replace(r, tonnes=(1500,) * 6) for r in series]
    row = predict(constant, [t])[0]
    assert set(row["q10_25_50_75_90"]) == set(METHODS)
    for entries in row["q10_25_50_75_90"].values():
        assert set(entries) == set(CLASSES)
        assert all(q == [1500] * 5 for q in entries.values())


def test_ridge_normal_equations_even_with_duplicate_columns():
    rng = random.Random(7)
    for n in (1, 4, 25):
        for width in (2, 5, 11):
            rows = [[rng.random() for _ in range(width - 1)] + [1.0] for _ in range(n)]
            for row in rows:
                row[0] = 1.0
            labels = [rng.random() for _ in rows]
            penalties = [2] + [8] * (width - 1)
            fit = ridge(rows, labels, penalties)
            for j in range(width):
                errors = (
                    x[j] * (math.sumprod(x, fit) - y) for x, y in zip(rows, labels, strict=True)
                )
                assert abs(math.fsum(errors) + penalties[j] * fit[j]) < 1e-10


def test_only_economic_features_see_relative_prices():
    t = 72
    sample = list(available(reports(), t))
    expensive = [*sample[:-1], replace(sample[-1], usd_k=(10**7, *sample[-1].usd_k[1:]))]
    assert features(sample, t, 0, False) == features(expensive, t, 0, False)
    assert features(sample, t, 0, True) != features(expensive, t, 0, True)


def test_interval_calibration_and_event_boundary():
    with pytest.raises(ValueError):
        interval(10, [1] * 17)
    assert interval(100, [1.2] * 36) == [100, 100, 100, 120, 120]
    assert interval(100, [0.5 + i / 20 for i in range(21)]) == [60, 75, 100, 125, 140]
    prior = [2, 2, 2, 2, 2, 2]
    assert events(prior, prior) == (0, 0)
    assert events([1, 2, 2, 2, 2, 2], prior) == (1, 0)
    assert events([1, 2, 2, 2, 2, 3], prior) == (1, 1)


def test_inputs_complete_and_private_panel_locked(tmp_path):
    lock = json.loads((HERE / "trade_forecast_inputs.json").read_bytes())
    files = dict(sources())
    assert {k: v[0] for k, v in lock["documents"].items()} == files
    assert sum(k.startswith("steelf_") for k in files) == LAST + 1
    assert all(len(v[1]) == 64 for v in lock["documents"].values())
    (tmp_path / "work").mkdir()
    (tmp_path / "work" / "panel.jsonl").write_bytes(encode({"example": 0}))
    with pytest.raises(ValueError, match="Panel digest"):
        read_panel(tmp_path, sha(b"locked"))


def test_generated_rows_are_ignored(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_bytes((HERE.parents[1] / ".gitignore").read_bytes())
    files = [ROOT / "work" / f"{stem}.jsonl" for stem in ("panel", "primary", "challenge")]
    files.extend(
        ROOT.parent / name
        for name in (
            "v1/resolution/first.json",
            "v1/work/later_columns.jsonl",
            "v1/resolution/products/first.json",
            "v1/resolution/products/example.zip",
            "preliminary/work/early.jsonl",
            "preliminary/work/challenge_scores.jsonl",
            "forms/work/forms.jsonl",
            "forms/work/scores.jsonl",
            "forms/input/example.zip",
            "pin_files.json",
        )
    )
    result = subprocess.run(
        ["git", "check-ignore", *map(str, files)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )
    check([Path(x) for x in result.stdout.splitlines()] == files, "Private file not ignored")


def test_public_lock_and_bad_scores():
    lock = public_check()
    assert {k: obj["class_months"] for k, obj in lock["history"].items()} == {
        "development": 108,
        "primary": 180,
        "challenge": 66,
    }
    row = lock["january_2027"]
    with pytest.raises(ValueError, match="Release timing"):
        validate({**row, "last_release": row["cutoff_et"]}, 192)
    with pytest.raises(ValueError, match="prediction count"):
        summary([], [])
    row["q10_25_50_75_90"]["median6"]["alloy"][1] = 0
    with pytest.raises(ValueError, match="quantiles"):
        validate(row, 192)


def test_wis_equals_mean_quantile_score_including_ties():
    rng = random.Random(41)
    for _ in range(500):
        values = sorted(rng.randrange(100) for _ in range(5))
        y = rng.randrange(120)
        result = loss(values, y, 10)
        expected = (
            math.fsum(
                2 * (prob - (y < q)) * (y - q)
                for prob, q in zip((0.1, 0.25, 0.5, 0.75, 0.9), values, strict=True)
            )
            / 5
        )
        assert result["wis_t"] == pytest.approx(expected)
        assert result["scaled_wis"] == pytest.approx(expected / 10)
    edges = [loss([1, 2, 3, 4, 5], y, 1) for y in range(7)]
    totals = aggregate(edges)
    assert (totals["inside80"], totals["inside50"]) == (5, 3)
    assert totals["above80"] == totals["below80"] == 1
    with pytest.raises(ValueError):
        aggregate([])


def test_paired_resampling_preserves_gain():
    s = [float(n + 1) for n in range(23)]
    panel = {"a": s, "b": [3 * x for x in s], "c": [x / 2 for x in s]}
    result = paired(panel, "c", ("a", "b"), draws=80)
    assert result["best_baseline"] == "a"
    assert result["gain_lo"] == result["gain_hi"] == result["gain"] == 0.5
    with pytest.raises(ValueError):
        paired({"a": s, "c": s[:-1]}, "c", ("a",), draws=80)


def test_wrong_resolution_month_fails_and_true_zero_counts():
    lock = public_check()["january_2027"]
    row = Report(192, month(194, 9), (0,) * 6, (0,) * 6)
    scores = score_one(lock, row)
    assert scores["outcomes"] == [1, 0]
    assert scores["brier"]["paired"][1] == (2 / 36) ** 2
    assert all(cell["below80"] for cell in scores["losses"]["median6"])
    with pytest.raises(ValueError, match="Target clock"):
        score_one(lock, replace(row, t=191))


def test_resolution_receipt_cannot_rewrite_the_first_capture(monkeypatch, tmp_path):
    row = Report(192, month(194, 9), (2000,) * 6, (1000,) * 6)
    monkeypatch.setattr(trade_forecast, "read_pdf", lambda t, file: (row, None))
    early = datetime(2027, 3, 9, 13, 29, tzinfo=UTC)
    due = datetime(2027, 3, 9, 13, 30, tzinfo=UTC)
    with pytest.raises(ValueError, match="time"):
        trade_forecast.capture(tmp_path, b"fixture", early)
    with pytest.raises(ValueError, match="original"):
        trade_forecast.capture(tmp_path, b"fixture", due, True)
    result = trade_forecast.capture(tmp_path, b"fixture", due)
    assert result["resolution"]["metrics"]["pooled"]["n"] == 3
    assert trade_forecast.capture(tmp_path, b"fixture", due) == result
    with pytest.raises(ValueError, match="correction"):
        trade_forecast.capture(tmp_path, b"changed", due)
    later = trade_forecast.capture(tmp_path, b"changed", due, True)
    assert later["correction"] and later["pdf_sha256"] != result["pdf_sha256"]
    assert json.loads((tmp_path / "resolution" / "first.json").read_bytes()) == result


def test_published_arithmetic_and_coverage_accounting():
    primary = trade_forecast.public_results()["primary"]
    primary["gate"]["positive_lower_endpoint"] = not primary["gate"]["positive_lower_endpoint"]
    with pytest.raises(ValueError, match="Decision"):
        trade_forecast.check_summary(primary, 60)
    primary["metrics"]["pooled"]["below80"] += 1
    with pytest.raises(ValueError, match="accounting"):
        trade_forecast.check_summary(primary, 60)


@pytest.mark.parametrize(
    ("name", "switch", "wins_above"),
    [
        ("alloy", 5735, False),
        ("stainless", 2355, False),
        ("carbon", 40615, True),
        ("alloy_bars", 393097, True),
    ],
)
def test_january_wis_switches(name, switch, wins_above):
    """A difference of WIS values is linear between adjacent forecast quantiles.

    Check each endpoint, the only integer switch, and the constant outer tails.
    The common positive scale does not change the winner.
    """
    if name in CLASSES:
        calls = public_check()["january_2027"]["q10_25_50_75_90"]
        a, b = calls["median6"][name], calls["smooth"][name]
    else:
        calls = public_forms()["january_2027"]["q_kg"]
        a, b = calls["direct"][name], calls["seasonal"][name]
    for y in {0, *a, *b, switch - 1, switch, max(a + b) + 1}:
        difference = loss(a, y, 1)["wis_t"] - loss(b, y, 1)["wis_t"]
        assert difference != 0
        assert (difference < 0) == ((y >= switch) == wins_above)


def test_cli_before_the_month_and_before_pdf_never_fetches(monkeypatch, tmp_path, capsys):
    class Clock:
        @staticmethod
        def now(tz):
            return datetime(2026, 12, 29, tzinfo=tz)

    monkeypatch.setattr(trade_forecast, "datetime", Clock)
    monkeypatch.setattr(
        trade_forecast.urllib.request, "urlopen", lambda *_a, **_kw: pytest.fail("Fetch")
    )
    for command, message in [("resolve", "month has not ended"), ("resolve-products", "PDF first")]:
        monkeypatch.setattr(
            sys, "argv", ["trade_forecast.py", "--root", str(tmp_path), command, "--fetch"]
        )
        with pytest.raises(SystemExit) as error:
            trade_forecast.main()
        assert error.value.code == 2 and message in capsys.readouterr().err
    assert not (tmp_path / "resolution").exists()


def test_unexpected_download_cannot_become_a_final(monkeypatch, tmp_path, capsys):
    response = tmp_path / "result.pdf"
    response.write_bytes(b"<html>Not available</html>")
    monkeypatch.setattr(
        sys,
        "argv",
        ["trade_forecast.py", "--root", str(tmp_path), "resolve", "--pdf", str(response)],
    )
    with pytest.raises(SystemExit) as error:
        trade_forecast.main()
    assert error.value.code == 2 and "Unresolved" in capsys.readouterr().err
    assert not (tmp_path / "resolution").exists()


def test_explicit_download_identifies_the_study_and_missing_is_pending(monkeypatch):
    url = trade_forecast.FINAL_URL

    def open_result(request, timeout):
        assert request.full_url == url and timeout == 60
        assert "FT900A" in request.get_header("User-agent")
        return io.BytesIO(b"fixture")

    monkeypatch.setattr(trade_forecast.urllib.request, "urlopen", open_result)
    assert trade_forecast.download(url) == b"fixture"

    def missing(_request, timeout):
        raise trade_forecast.urllib.error.HTTPError(url, 404, "Not found", {}, None)

    monkeypatch.setattr(trade_forecast.urllib.request, "urlopen", missing)
    with pytest.raises(SystemExit, match="Pending"):
        trade_forecast.download(url)


def test_ten_missing_early_reports_and_three_calendars():
    files = json.loads(LEDGER.read_bytes())["documents"]
    assert len(ABSENT) == 10
    assert {name: pair[0] for name, pair in files.items()} == dict(documents())
    assert sum(name.endswith(".pdf") for name in files) == 181
    assert sum(name.endswith(".html") for name in files) == 3


def test_early_information_and_revision_guard():
    t = 108
    h = reports(120)
    early = {r.t: Preliminary(r.t, month(r.t + 1, 23), month(r.t + 1, 22), r.tonnes) for r in h}
    assert timely(early, t)
    prefix = available(h, t)
    base, used = candidates(prefix, early, t)
    assert used and base["raw"] == base["early"]
    assert base["smooth"] == [round(simple(prefix, t, j)["smooth"]) for j in range(6)]
    assert base["raw"][0] == smoothed([r.tonnes[0] for r in h[: t - 1]])
    original = generate(h, early, [t])
    shifted = {u: r for u, r in early.items() if u <= t - 2}
    assert generate(prefix, shifted, [t]) == original
    shifted[t - 2] = replace(early[t - 2], modified=cutoff(t))
    assert not timely(shifted, t)
    delayed, used = candidates(prefix, shifted, t)
    assert not used and delayed["early"] == delayed["raw"] == delayed["smooth"]
    assert candidates(prefix, {}, t) == (delayed, None)
    assert candidates(prefix[:-1], early, t)[1] is None


def test_resampling_preserves_the_decline_but_can_change_offset():
    paths = [[1, 2, 2, 2, 2, 3], [3, 2, 2, 2, 2, 1]]
    assert path_counts(paths, [2] * 6) == [1, 1]
    assert path_counts(paths, [2] * 6, True) == [2, 1]
    errors = [math.log(i + 1) for i in range(36)]
    assert radius(errors, 0.8) == pytest.approx(30)
    assert radius(errors, 0.5) == pytest.approx(19)


def test_apparent_offset_can_hide_uncovered_classes():
    previous = [2] * 6
    current = [1, 1, 2, 2, 2, 4]
    assert events(current, previous) == (1, 1)
    assert not within_class_offset(current, previous)
    assert within_class_offset([1, 1, 2, 3, 3, 2], previous)
    assert within_class_offset([2, 1, 2, 2, 3, 2], previous)


def test_supplement_digest_and_score_comparison():
    base = public_check()["january_2027"]
    lock = public_new(base)
    assert lock["history"]["challenge"]["preliminary_used"] == 17
    assert lock["history"]["primary"]["preliminary_used"] == 56
    sample = Report(192, month(194, 9), (5000, 2100, 29000, 3, 4, 5), (12,) * 6)
    trial = score_new(base, lock["january_2027"], sample)
    assert all(c["inside80"] == 1 for c in trial["losses"]["joint"])
    assert trial["losses"]["smooth"] == score_one(base, sample)["losses"]["smooth"]
    assert trial["brier"]["independent"][0] == trial["brier"]["paired"][0]


def test_absolute_brier_resampling_with_zero_losses():
    daily = {"zero": [0.0] * 12, "paired": [0.25] * 12}
    results = paired(daily, "paired", ("zero",), draws=80, relative=False)
    assert results["gain"] == results["gain_lo"] == results["gain_hi"] == -0.25


def test_metric_field_keeps_kg_and_rejects_stale_files():
    line = (
        f"5700 {'China':30} {'WIRE DRAWN':.<38}23 C 0000000900 0000000001.102 "
        "000000816.70 0000000001.001 000000899.10 01 2019"
    )
    assert parse_line(line, 96) == ("5700", ("C", "23"), "WIRE DRAWN", 1001, 900)
    with pytest.raises(ValueError, match="Wrong month"):
        parse_line(line, 97)
    with pytest.raises(ValueError, match="Country"):
        parse_line(line.replace("5700", "1220"), 96)


def product_panel():
    data = {}
    for t in range(96, 150):
        data[t] = {(k, g): [1000 * t, 200] for k, g, _ in GOODS.values()}
        data[t].update({(k, "98"): [1000 * t if t != 97 else 0, 200] for k in "ASC"})
    return data


def test_form_selection_excludes_one_gap_and_points_follow_actual_calendar():
    table = product_panel()
    assert {v["eligible"] for v in select(table).values()} == {1}
    base = public_check()["january_2027"]
    levels = [table[t] for t in range(120, 132)]
    for h in (3, 4):
        answers, _ = form_points(
            levels, 192, {**base, "h": h, "last_month": f"2026-{13 - h:02}"}, None
        )
        assert answers["seasonal"]["carbon_wire"] == (119 + h) * 1000
        assert answers["fast"] == answers["direct"]
        assert (
            answers["allocate_pooled"]["carbon_wire"]
            == 500 * base["q10_25_50_75_90"]["pooled"]["carbon"][2]
        )
    assert bounds(0, [1] * 36) == [0] * 5


def test_unpublished_product_changes_cannot_affect_a_rolling_forecast():
    from trade_forecast_data import ym

    table = product_panel()
    base = public_check()["january_2027"]
    for t in range(110, 133):
        assert t - 3 in table
    parents = {
        t: {
            **base,
            "target": ym(t),
            "last_month": ym(t - 3),
            "last_release": month(t - 1, 7).isoformat(),
        }
        for t in range(110, 133)
    }
    early = {t: {"preliminary_usable": None} for t in parents}
    original = generate_forms(table, {}, parents, early, through=132)
    assert len(original) == 1 and original[0]["calibration_n"] == 20
    reduced = {k: v for k, v in table.items() if k <= 129}
    assert original == generate_forms(reduced, {}, parents, early, through=132)


def sample_zip(
    *, empty=None, duplicate=False, reference="01 2027", name="fstldata.txt", reverse=False
):
    """Synthetic layout only. No empirical rows."""
    lines = []
    for steel, group, label in GOODS.values():
        product = label.ljust(40 - len(group), ".") + group
        for code, country in (("5700", "China"), ("1220", "Canada")):
            if code == "5700" and steel == empty:
                continue
            lines.append(
                f"{code} {country:30} {product} {steel} 0000000900 0000000001.102 "
                f"000000816.70 0000000001.001 000000899.10 {reference}"
            )
    if duplicate:
        lines.append(lines[0])
    if reverse:
        lines.reverse()
    data = io.BytesIO()
    with ZipFile(data, "w") as archive:
        archive.writestr(ZipInfo(name), "\r\n".join(lines))
    return data.getvalue()


def test_reported_zero_is_distinct_from_a_missing_file_or_nonreconciling_row():
    values = (1, 1, 0, 1, 1, 1)
    row = Report(192, month(194, 9), values, values)
    table, count = detail(io.BytesIO(sample_zip(empty="C")), row)
    assert count == 5 and table["C", "23"] == [0, 1001]
    data = public_forms()["january_2027"]
    result = score_products(data, table, 192)
    assert result["china_kg"]["carbon_wire"] == 0
    assert result["losses"]["direct"][2]["below80"] == 1
    assert result["losses"]["direct"][2]["ae_t"] == 5298.801
    with pytest.raises(ValueError, match="Wrong product call"):
        score_products(data, table, 191)
    for parameters, issue in [
        ({}, "China total"),
        ({"duplicate": True}, "Duplicate"),
        ({"name": "pstldata.txt"}, "Missing"),
        ({"reference": "12 2026"}, "Wrong month"),
    ]:
        with pytest.raises(ValueError, match=issue):
            detail(io.BytesIO(sample_zip(**parameters)), row)


def test_product_capture_needs_and_preserves_the_original_pdf(monkeypatch, tmp_path):
    row = Report(192, month(194, 9), (1,) * 6, (1,) * 6)
    monkeypatch.setattr(trade_forecast, "read_pdf", lambda t, file: (row, None))
    due = datetime(2027, 3, 9, 13, 30, tzinfo=UTC)
    first, changed = sample_zip(), sample_zip(reverse=True)
    save = trade_forecast.capture_products
    with pytest.raises(ValueError, match="first"):
        save(tmp_path, first, due)
    original = trade_forecast.capture(tmp_path, b"pdf", due)
    saved = save(tmp_path, first, due)
    assert saved["pdf_sha256"] == original["pdf_sha256"]
    assert saved["resolution"]["china_kg"] == dict.fromkeys(GOODS, 1001)
    assert saved == save(tmp_path, first, due)
    with pytest.raises(ValueError, match="correction"):
        save(tmp_path, changed, due)
    corrected = save(tmp_path, changed, due, True)
    assert corrected["zip_sha256"] != saved["zip_sha256"]
    updated = trade_forecast.capture(tmp_path, b"another pdf", due, True)
    pair = save(tmp_path, first, due, True, updated["pdf_sha256"])
    assert pair["zip_sha256"] == saved["zip_sha256"] and pair["pdf_sha256"] != saved["pdf_sha256"]
    folder = tmp_path / "resolution"
    assert json.loads((folder / "products" / "first.json").read_bytes()) == saved
    (folder / (original["pdf_sha256"] + ".pdf")).write_bytes(b"wrong")
    with pytest.raises(ValueError, match="Saved PDF changed"):
        save(tmp_path, first, due)


def test_gross_offset_can_strictly_increase_twice_without_more_trade():
    old = {("C", "23"): [10, 2], ("A", "41"): [20, 0]}
    new = {("C", "23"): [4, 4], ("C", "24"): [2, 4], ("S", "99"): [0, 20]}
    result = match_kg(new, old)
    assert result == {"gross": 26, "same_group_type": 2, "same_type": 6, "national": 26}
    assert match_kg(new, old, True)["gross"] == 6
    mates = summarize_matches([result, match_kg(new, old, True)])
    assert mates["same_group_type"]["fraction"] == 4 / 32
    assert mates["same_type"]["full_months"] == 1 and mates["national"]["full_months"] == 2
    with pytest.raises(ValueError):
        summarize_matches([])


def test_offset_bounds_when_goods_enter_or_leave():
    rng = random.Random(35)

    def draw():
        return {
            (k, str(g)): (rng.randrange(10), rng.randrange(10))
            for k in "ASC"
            for g in range(6)
            if rng.random() > 0.25
        }

    for _ in range(500):
        current, old = draw(), draw()
        outcome = match_kg(current, old)
        keys = set(current) | set(old)
        differences = [
            tuple(a - b for a, b in zip(old.get(k, (0, 0)), current.get(k, (0, 0)), strict=True))
            for k in keys
        ]
        lost = sum(d for d, _ in differences if d > 0)
        unmet = sum(min(d, max(0, d + g)) for d, g in differences if d > 0)
        assert outcome["gross"] == lost and outcome["same_group_type"] == lost - unmet
        assert lost >= outcome["national"] >= outcome["same_type"] >= lost - unmet >= 0


def test_later_columns_must_reconcile_and_are_excluded_from_predictions():
    def row(multiple):
        return (
            (50, 25, 11 * multiple, 25, 13 * multiple, 93),
            (100, 57, 20 * multiple, 58, 23 * multiple, 79),
        )

    tables = [row(n) for n in (3, 1, 1, 1)]
    assert compare_columns(tables, 2) == [11, 11, 11, 9, 9, 9]
    assert compare_columns(tables, 4) == [13, 13, 13, 10, 10, 10]
    with pytest.raises(ValueError, match="totals"):
        compare_columns([row(2), *tables[1:]], 4)
    with pytest.raises(ValueError, match="comparison"):
        compare_columns(tables, 0)
    panel = reports()
    t = DEVELOP.start
    issued = predict(panel, [t])
    unchanged = encode(issued)
    audit = rescore(panel, issued, [t], {t: (0,) * 6})
    assert audit["china_cells_changed"] == 3
    assert audit["later"]["median6"]["width80_t"] == audit["original"]["median6"]["width80_t"]
    assert audit["later"]["median6"]["inside80"] == 0
    assert unchanged == encode(issued) and panel[t].tonnes[0] > 0


def test_post_cover_stamp_and_unresolved_preliminary_pair():
    panel = [Report(0, month(2, 7), (10,) * 6, (100,) * 6)]
    early = {
        t: Preliminary(t, month(t + 1, 22), month(t + 1, 24), (10, 10, 15, 5, 5, 5))
        for t in range(2)
    }
    for_each = dict.fromkeys(CLASSES, [1, 2, 3, 4, 5])
    changed = {**for_each, "carbon": [1, 2, 3, 4, 6]}
    row = {"preliminary_usable": True, "quantiles": {"early": for_each, "raw": changed}}
    stats = preliminary_audit(panel, early, {"sample": [row, {"preliminary_usable": False}]})
    assert stats["reports"] == stats["post_cover_stamps"] == 2
    assert stats["usable_lag_days_min_median_max"] == [24, 24, 24]
    assert stats["paired_months"] == 1 and stats["china_cells"] == 3 and stats["unchanged"] == 2
    assert stats["max_absolute_revision_over_final"] == 0.5
    assert stats["adjusted_vs_raw"]["sample"] == {
        "timely_cells": 3,
        "same_point": 3,
        "same_all_quantiles": 2,
    }
