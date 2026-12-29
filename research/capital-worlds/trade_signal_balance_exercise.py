"""Separate movement in the following year from coverage relative to the pre-loss level."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
from trade_signal_balance import SQL, Totals, abroad, audit, follow
from trade_signal_replay import ledger, specification


def totals(us, outside):
    return Totals(2, 100_000, us, outside, 20_000, 50_000, 1000, 500, 0, 0)


class BalanceTest(unittest.TestCase):
    def test_release_scope(self):
        docs = ledger()
        paths = specification()["files"]
        self.assertEqual(paths, sorted(docs))
        self.assertEqual(len(paths), 107)
        self.assertEqual(len({a["sha256"] for a in docs.values()}), len(paths))
        self.assertEqual(sum(a["bytes"] for a in docs.values()), 870_418_100)
        self.assertFalse(any(s.endswith(("parquet", "RUN.md", ".log")) for s in paths))

    def test_fresh_growth_can_coexist_with_a_cumulative_shortfall(self):
        b = totals(10_000, 20_000)
        short = totals(7000, 16_000)
        covered = totals(7000, 23_000)
        both = [("a", b, short), ("b", b, covered)]
        r = follow(both, {"a": totals(7000, 19_000), "b": totals(8000, 23_000)})
        self.assertEqual([r["short"][k] for k in ("new_full", "fixed_full")], [1, 0])
        self.assertEqual([r["covered"][k] for k in ("new_full", "fixed_full")], [0, 1])
        self.assertEqual(follow(both, {})["covered"]["observed"], 0)

    def test_annual_identity_and_missing_data(self):
        b = totals(10_000, 500)
        start = {k: b for k in "abcd"}
        c, losses = audit(
            start, {"a": totals(7000, 3500), "b": totals(0, None), "c": totals(7001, 6000)}
        )
        self.assertEqual(c["eligible"], 4)
        self.assertEqual(c["observed_us"], 3)
        self.assertEqual(c["losses"], 2)
        self.assertEqual(c["full"], 1)
        self.assertEqual([k for k, _, _ in losses], ["a"])

    def test_foreign_benchmarks_do_not_need_a_us_route_to_china(self):
        csv = (
            "t,i,j,k,v,q\n"
            "2019,124,156,100001,10,12\n"
            "2019,842,826,100001,5,14\n"
            "2019,842,124,100001,0.05,NA\n"
            "2019,124,826,100001,10,50\n"
            "2019,156,826,100001,10,300\n"
            "2019,392,826,100001,10,300\n"
            "2019,124,842,100001,10,300\n"
        )
        with TemporaryDirectory() as dirname, duckdb.connect() as conn:
            p = Path(dirname) / "trade.csv"
            p.write_text(csv)
            rows = conn.execute(SQL.read_text(), {"filename": str(p), "year": 2019}).fetchall()
        self.assertEqual(len(rows), 1)
        z = Totals(*rows[0][1:])
        self.assertEqual((z.us, z.outside, z.us_away, z.others_away), (0, 12000, 14000, 50000))
        records = [("a", totals(10_000, 2000), z)]
        self.assertEqual(abroad(records, 0), {})
        c = abroad(records, 1)["us_down_others_flat_or_up"]
        self.assertEqual([c[k] for k in ("us_exit", "full")], [1, 1])


if __name__ == "__main__":
    unittest.main()
