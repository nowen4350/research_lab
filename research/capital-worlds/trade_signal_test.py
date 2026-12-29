"""Offline checks. Run explicitly because this study owns only trade_signal* files."""

import itertools
import math
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import duckdb
import numpy as np
from trade_signal_data import CN, JP, PRIVATE, US, Market, Route, World, annual, project
from trade_signal_events import counts, event, exposed
from trade_signal_fit import SCALE, design, features, origins, predict, ridge, train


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

    @unittest.skipUnless(Path(".git").exists(), "Requires a Git checkout")
    def test_private_outputs(self):
        paths = [str(PRIVATE / name) for name in ("RUN.md", "predictions.json", "k/2017.parquet")]
        ignored = subprocess.check_output(["git", "check-ignore", *paths], text=True)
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


if __name__ == "__main__":
    unittest.main()
