"""Numerical checks for the shipping study, including in a release archive."""

import itertools
import json
import math
import subprocess
import unittest
from collections import Counter
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

import duckdb
import numpy as np
from trade_signal_data import CN, JP, PRIVATE, US, Market, Route, World, annual, project
from trade_signal_diagnostics import (
    assignment,
    attribution,
    contrasts,
    coverage,
    durable,
    mass_balance,
    observed,
    previous,
    same_origins,
    two_bases,
    world_stress,
)
from trade_signal_events import counts, event, exposed
from trade_signal_fit import SCALE, YEARS, Origin, design, features, origins, predict, ridge, train
from trade_signal_prior import FILE, Base, band, evidence, interval, summarize
from trade_signal_score import Scored, brier, pair_score, ranks, sensitivity


class Projection(unittest.TestCase):
    def test_routes_and_units(self):
        csv = (
            "t,i,j,k,v,q\n"
            "2017,842,156,010101,100,10.125\n"
            "2017,410,156,010101,3.5,2\n"
            "2017,410,392,010101,1,\n"
            "2017,410,842,010101,1,3\n"
            "2017,410,484,010101,1,4\n"
            "2017,842,410,010101,2,0.5\n"
            "2017,484,410,010101,2,NA\n"
            "2017,156,410,010101,20,5\n"
        )
        with TemporaryDirectory() as tmp, duckdb.connect(config={"threads": 1}) as conn:
            path = Path(tmp)
            with ZipFile(path / "mini.zip", "w") as z:
                z.writestr("BACI_HS17_Y2017_V202601.csv", csv)
                z.writestr("BACI_HS17_Y2018_V202601.csv", csv)
            with ZipFile(path / "mini.zip") as z:
                file = project(conn, z, 2017, path)
                self.assertEqual(file, project(conn, z, 2017, path))
                ch = annual(conn, file, CN)["010101"]
                jp = annual(conn, file, JP)["010101"]
                self.assertEqual(ch.us.kg, 10_125)
                self.assertEqual(ch.outside[410], Route(3500, 2000, 1000, 4000, 0, 2000, 500))
                self.assertEqual(ch.world, World(3000, 4000, 2000))
                self.assertEqual((jp.us.kg, jp.gap), (0, 1000))
                with self.assertRaises(duckdb.InvalidInputException):
                    project(conn, z, 2018, path)
                file.write_bytes(b"truncated")
                with self.assertRaises(ValueError):
                    project(conn, z, 2017, path)

    def test_private_outputs(self):
        names = (
            "RUN.md",
            "predictions.json",
            "k/2017.parquet",
            "jp/2025-6.csv",
            "motors/201801-870323.json",
            "balance_draft.log",
            "flows.csv",
        )
        paths = [str(PRIVATE / name) for name in names]
        with TemporaryDirectory() as checkout:
            subprocess.run(["git", "init", "-q"], cwd=checkout, check=True)
            root = Path(__file__).resolve().parents[2]
            (Path(checkout) / ".gitignore").write_bytes((root / ".gitignore").read_bytes())
            ignored = subprocess.check_output(
                ["git", "check-ignore", *paths], text=True, cwd=checkout
            )
        self.assertEqual(ignored.splitlines(), paths)


def sample(us, *others):
    flows = {i: Route(1000, v) for i, v in enumerate(others, 1)}
    if us != "absent":
        flows[US] = Route(100_000, us)
    return Market.build(flows)


class Changes(unittest.TestCase):
    def test_full_identity(self):
        checks = 0
        for u, end, a, b in itertools.product(range(1, 9), range(9), range(9), range(9)):
            result = event(sample(u, a), sample(end, b))
            self.assertEqual(result.loss, end * 10 <= u * 7)
            if result.loss:
                self.assertEqual(result.covers(), end + b >= u + a)
            else:
                self.assertIsNone(result.covers())
            checks += 1
        self.assertEqual(checks, 5832)

    def test_net_not_gross(self):
        base = sample(10_000, 2000, 8000)
        self.assertTrue(exposed(base))
        self.assertTrue(event(base, sample(7000, 13000)).covers())
        r = event(base, sample(7000, 11500, 0))
        self.assertEqual(r.fall, 3000)
        self.assertEqual(r.change, 1500)
        self.assertTrue(r.covers(1, 2))
        self.assertFalse(r.covers())
        self.assertFalse(exposed(sample(9999)))

    def test_missing_and_absent(self):
        base = sample(10_000)
        self.assertTrue(event(base, sample("absent", 10_000)).covers())
        self.assertIsNone(event(base, None).loss)
        self.assertIsNone(event(base, sample(None, 10_000)).loss)
        self.assertIsNone(event(base, sample(6000, None)).covers())
        self.assertIsNone(event(sample(10_000, None), sample(6000, 10000)).covers())
        with self.assertRaises(ValueError):
            event(sample(0), base)
        with self.assertRaises(ValueError):
            counts({}, {})
        with self.assertRaises(ValueError):
            Market.build({})


class Forecasts(unittest.TestCase):
    def test_no_current_year_denominator(self):
        old = {"010101": sample(20_000, 50_000)}
        lag = {"010101": sample(10_000, 55_000)}
        data = {2020: old, 2021: lag}
        (pre,) = origins(data, 2022, False)
        (post,) = origins(data, 2022, True)
        self.assertAlmostEqual(pre.x["us_share"], 2 / 13)
        self.assertAlmostEqual(post.x["us_share"], 2 / 7)
        self.assertEqual(post.gap, 10_000)
        self.assertEqual(post.x["filled"], 0)
        for current in (sample(10_000, 60_000), sample(300_000, 60_000), sample(None, 60_000)):
            self.assertTrue(post.label("later", current))
            self.assertFalse(post.label("later", sample(current.us.kg, 59_999)))
        self.assertIsNone(post.label("later", sample(5000, None)))
        self.assertIsNone(pre.label("full", sample(7100, 60_000)))
        self.assertTrue(pre.label("full", sample(7000, 58_000)))
        with self.assertRaises(ValueError):
            post.label("loss", lag[pre.hs])
        with self.assertRaises(ValueError):
            pre.label("later", lag[pre.hs])
        with self.assertRaises(ValueError):
            origins({2021: lag, 2020: lag}, 2022, True)

    def test_share_concentration_and_unknowns(self):
        x = features(sample(10_000, 100, 300), sample(None, None))
        self.assertAlmostEqual(x["hhi"], 0.625)
        self.assertAlmostEqual(x["large"], 0.75)
        self.assertEqual(x["us_unknown"], 1)
        self.assertEqual(x["a_unknown"], 1)
        self.assertTrue(all(math.isfinite(v) for v in features(sample(10_000), None).values()))
        with self.assertRaises(ValueError):
            features(sample(10_000, None), None)

    def test_fit_failures(self):
        with self.assertRaises(ValueError):
            ridge(np.ones((5, 2)), np.zeros(5))
        with self.assertRaises(ValueError):
            ridge(np.array([[1.0, np.nan], [1, 2]]), np.array([1, 0]))
        b = ridge(np.ones((4, 1)), np.array([0, 0, 0, 1]))
        self.assertAlmostEqual(b[0], math.log(1 / 3))

    def test_training_stops_and_scaler_frozen(self):
        data = {}
        for y in range(2017, 2022):
            data[y] = {
                f"{n + 1:06d}": sample(
                    (30_000, 12_000)[(n + y) % 2], (10_000, 15_000, 35_000)[(n + y) % 3]
                )
                for n in range(12)
            }
        fits, sizes = train(data)
        self.assertEqual(sizes["loss"], (36, 18))
        scores = predict(fits, data, 2022)
        self.assertEqual(len(scores["later"]), 6)
        self.assertEqual(scores["loss"][0][1]["pool"], SCALE // 2)
        data[2022] = {"000001": sample(1, 10**12)}
        newer, updated = train(data)
        self.assertEqual(sizes, updated)
        self.assertEqual(scores, predict(newer, data, 2022))
        rows = [r for r, _ in scores["loss"]]
        _, stats = design(rows, ("us_size",), [])
        first, _ = design(rows[:1], ("us_size",), [], stats)
        self.assertAlmostEqual(abs(first[0, 1]), 1)


class ScoreChecks(unittest.TestCase):
    def test_all_pair_ties(self):
        for scores in itertools.product(range(3), repeat=5):
            rows = [Scored(2023, "12", i <= 1, {"a": p}) for i, p in enumerate(scores)]
            expected = sum(2 * (p > n) + (p == n) for p in scores[:2] for n in scores[2:])
            self.assertEqual(pair_score(rows, "a"), (expected, 6))

    def test_no_pairs_across_years_or_chapters(self):
        rows = [
            Scored(2023, "1212", True, {"a": 4}),
            Scored(2023, "1211", False, {"a": 4}),
            Scored(2022, "1212", False, {"a": 1}),
            Scored(2023, "8912", True, {"a": 7}),
        ]
        ranked = ranks(rows, ["a"])
        self.assertEqual(ranked["pairs"], 1)
        self.assertEqual(ranked["auc_pooled_equal_cell"]["a"], [0.5, 0.5])
        with self.assertRaises(ValueError):
            ranks(rows[1:], ["a"])

    def test_hindsight_baselines_refit_on_resampling(self):
        rows = [
            Scored(2022, "12", False, {"a": SCALE, "b": 0, "main": SCALE // 2}),
            Scored(2022, "34", True, {"a": SCALE, "b": 0, "main": SCALE // 2}),
        ]
        errors = brier(rows, ["a", "b", "main"])
        s = sensitivity(rows, errors, 2, [0, 1])
        self.assertEqual(s["gain"], 0.25)
        self.assertEqual(s["drop"], [-0.25, -0.25])
        self.assertEqual(s["resample"], [-0.25, 0.25])
        with self.assertRaises(ValueError):
            brier([], ["a"])
        with self.assertRaises(ValueError):
            brier([Scored(2024, "00", False, {"a": -1})], ["a"])


class EvidenceChecks(unittest.TestCase):
    def test_worst_assignment(self):
        trials = 0
        for measured, missed, unknown in itertools.product(range(1, 6), range(5), range(5)):
            known = measured + missed + 2
            for forced, d in itertools.product(range(missed + 1), range(measured + 1)):
                counts = Counter(
                    eligible=known + unknown,
                    known_us=known,
                    loss=measured + missed,
                    weighed_losses=measured,
                    rise=d,
                    half=d,
                    full=d,
                    rise_partial=forced,
                    half_partial=forced,
                    full_partial=forced,
                )
                # z unknown US outcomes become losses, y of which are covered.
                # x of the gaps on known losses are covered, including forced successes.
                candidates = [
                    (
                        (d + x + y) / (measured + missed + z),
                        (measured + missed + z - d - x - y) / (known + unknown),
                    )
                    for z in range(unknown + 1)
                    for y in range(z + 1)
                    for x in range(forced, missed + 1)
                ]
                rates = summarize(counts)
                for k, values in zip(
                    ("full_given_loss", "loss_and_less_than_half"),
                    zip(*candidates, strict=True),
                    strict=True,
                ):
                    self.assertEqual(rates[k]["bounds"], [min(values), max(values)])
                trials += 1
        self.assertEqual(trials, 1500)
        with self.assertRaises(ValueError):
            interval(1, 0, 1)

    def test_inaccessible_years_cannot_affect_a_dated_answer(self):
        source = json.loads(FILE.read_text())
        allowed = blocked = 0
        bases = [None] + [
            Base(y, 10_000, a, 100_000)
            for y in range(2017, 2026)
            for a in (0, 40_000, 190_000, 200_000, 400_000)
        ]
        for year, pilot, base in itertools.product(range(2018, 2028), (False, True), bases):
            cutoff = min(year - 1, base.year if base else year - 1)
            window = range(2018 if pilot else 2019, min(cutoff, 2021) + 1)
            options = dict(
                as_of=date(year, 1, 1), base=base, retrospective=True, include_pilot=pilot
            )
            if not window or (base and base.year >= year):
                with self.assertRaises(ValueError):
                    evidence(**options)
                blocked += 1
                continue
            expected = evidence(**options)
            hidden = {y: v if int(y) in window else None for y, v in source.items()}
            with patch("trade_signal_prior.FILE") as f:
                f.read_text.return_value = json.dumps(hidden)
                self.assertEqual(evidence(**options), expected)
            self.assertEqual(expected["training_outcome_years"], [y for y in window if y > 2018])
            self.assertEqual(expected["pilot_2018_included"], 2018 in window)
            allowed += 1
        self.assertEqual((allowed, blocked), (412, 508))

    def test_closed_years(self):
        self.assertEqual(band(1, 19), "5_to_below_20")
        self.assertEqual(band(1, 4), "at_least_20")
        self.assertEqual(band(1, 20), "below_5")
        with self.assertRaises(ValueError):
            evidence(date(2026, 1, 21))
        with self.assertRaises(ValueError):
            evidence(date(2019, 8, 22), retrospective=True)
        for m in (
            Base(2022, 10000, 0, 100000),
            Base(2021, 9999, 10, 100000),
            Base(2021, 10000, -1, 200000),
            Base(2020, 10000, 0, 5),
        ):
            with self.assertRaises(ValueError):
                evidence(date(2022, 1, 1), m, retrospective=True)
        early = evidence(date(2019, 8, 22), retrospective=True, include_pilot=True)
        self.assertEqual(early["rates"]["full_given_loss"]["yes"], 156)
        self.assertIsNone(early["rates"]["retain"]["rate"])
        latest = evidence(date(2026, 1, 22))
        self.assertEqual(latest["training_outcome_years"], [2019, 2020, 2021])
        self.assertEqual(latest["rates"]["full_given_loss"]["observed"], 1319)
        self.assertEqual(latest["qualified_substitute_bounds"], [0, 1])
        old = evidence(date(2026, 1, 22), Base(2019, 10000, 0, 100000))
        self.assertEqual(old["training_outcome_years"], [2019])


class Diagnostics(unittest.TestCase):
    def test_non_reused_controls_against_enumeration(self):
        with self.assertRaises(ValueError):
            assignment({})
        # All nonempty signed 2 by 3 graphs. Distinct powers give a unique distance optimum.
        keys = list(itertools.product(range(2), range(3)))
        covered = 0
        for signs in itertools.product((None, -1, 0, 1), repeat=6):
            edges = {
                k: (2**j / 32, v)
                for j, (k, v) in enumerate(zip(keys, signs, strict=True))
                if v is not None
            }
            if not edges:
                continue
            valid = []
            for a, b in itertools.product((None, 0, 1, 2), repeat=2):
                if a == b and a is not None:
                    continue
                picked = [(x, y) for x, y in enumerate((a, b)) if y is not None]
                if all(key in edges for key in picked):
                    valid.append(
                        (
                            -len(picked),
                            sum(edges[key][0] for key in picked),
                            sum(edges[key][1] for key in picked),
                        )
                    )
            count, _, opt = min(valid)
            differences = [v for n, _, v in valid if n == count]
            out = assignment(edges)
            self.assertEqual((out["pairs"], out["gap_count"]), (-count, opt))
            self.assertEqual(out["possible_counts"], [min(differences), max(differences)])
            covered += 1
        self.assertEqual(covered, 4095)

    def test_giveback_against_a_second_baseline(self):
        self.assertEqual(previous(13, 10), "jump")
        self.assertEqual(previous(7, 10), "fall")
        self.assertEqual(previous(9, 10), "steady")
        self.assertEqual(previous(10, 0), "zero")
        k = "010101"
        old, peak, after = sample(10_000, 70_000), sample(20_000, 20_000), sample(10_000, 40_000)
        data = {CN: {2020: {k: old}, 2021: {k: peak}, 2022: {k: after}}}
        pred = {t: {CN: {"loss": [], "full": []}} for t in YEARS}
        for task in ("loss", "full"):
            pred[2022][CN][task] = [
                (
                    Origin(2022, k, peak, {}),
                    dict.fromkeys(("share", "count", "local", "sector", "supply"), SCALE // 2),
                )
            ]
        c = two_bases(data, pred, CN)
        for task in ("loss", "full"):
            self.assertEqual(c[task]["one"]["yes"], 1)
            self.assertEqual(c[task]["both"]["yes"], 0)
        self.assertEqual(c["loss"]["prior_change"]["jump"]["loss_but_at_least_old_us"], 1)

    def test_different_products_do_not_cancel(self):
        old = {"11": sample(10_000, 5000), "22": sample(10_000, 5000)}
        end = {"11": sample(6000, 90000), "22": sample(4000, 2000)}
        stat = mass_balance(observed({2023: old, 2024: end}, (2024,)))
        self.assertEqual(stat["us_lost_kg"], 10000)
        self.assertEqual(stat["matched_kg"], 4000)
        self.assertEqual(stat["share_kg"], 0.4)
        self.assertEqual(stat["leave_one_chapter"], [0, 1])

    def test_joint_origin_floor(self):
        for changes in itertools.product(range(3), repeat=6):
            a, b, c = [sample(10_000, *changes[i : i + 2]) for i in (0, 2, 4)]
            result = same_origins(a, b, c)
            self.assertLessEqual(result, min(b.kg - a.kg, c.kg - a.kg))
        data = {
            2019: {"a": sample(10_000, 5_000, 5_000)},
            2020: {"a": sample(6000, 10_000, 5_000)},
            2021: {"a": sample(11_000, 5_000, 10_000)},
        }
        r = durable(data, [2020])["retain"]
        self.assertEqual(r["full"], 1)
        self.assertEqual(r["repeat_origins"], 0)
        self.assertEqual(r["still_low"], 0)

    def test_adversarial_debits(self):
        m = Market.build({US: Route(100_000, 10_000), 344: Route(1000, 1000)}, World(10, 10))
        n = Market.build(
            {US: Route(50_000, 5000), 344: Route(61_000, 6100, via_kg=200)}, World(20, 20)
        )
        (p,) = observed({2019: {"a": m}, 2020: {"a": n}}, [2020])
        flags = attribution(p)
        self.assertEqual(flags["net_offset"], 1)
        self.assertEqual(flags["no_transit_markets"], 0)
        self.assertEqual(flags["less_possible_us_inflow"], 0)
        self.assertEqual(flags["similar_prices"], 1)
        self.assertEqual(world_stress([p])["expand_or_flat_adjusted"], 0)

    def test_missing_outside_only_adds(self):
        data = {
            2019: {"a": sample(10_000), "b": sample(10_000, None)},
            2020: {"a": sample(5000, 6000, None), "b": sample(5000, 3000)},
        }
        c = coverage(data, [2020])
        self.assertEqual(c["eligible_bounds"], [1.0, 1.0])
        self.assertEqual(c["any_bounds"], [0.5, 0.5])

    def test_match_does_not_choose_by_offset(self):
        before = {k: sample(20_000, 30_000) for k in ["111111", "111112", "221111"]}
        end = {
            "111111": sample(5000, 31000),
            "111112": sample(20500, 1000),
            "221111": sample(20000, 31000),
        }
        data = {2018: before, 2019: before, 2020: end}
        for q in (0, 1000, 500_000):
            end["111112"] = sample(20500, q)
            n, sample_pairs = contrasts(data, list(observed(data, [2020])))
            self.assertEqual(n, 1)
            self.assertEqual(sample_pairs[0][1].hs, "111112")


if __name__ == "__main__":
    unittest.main()
