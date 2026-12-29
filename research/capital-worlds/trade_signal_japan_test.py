"""Synthetic integrity and outcome checks for national Japanese files."""

import unittest

from trade_signal_japan import (
    USA,
    Flow,
    Line,
    examples,
    label,
    parse,
    retained,
    threshold_draws,
    total,
)
from trade_signal_japan_score import at_six, quarter_check, stress


def line(ukg, akg, unum=10, anum=20, units=("NO", "KG")):
    return Line(
        units,
        {USA: Flow(10_000, (ukg,) + (0,) * 11, unum), 1: Flow(20_000, (akg,) + (0,) * 11, anum)},
    )


class JapanTest(unittest.TestCase):
    def test_year_passes_but_quarter_fails(self):
        a = line(10_000, 5000)
        late = Line(
            ("NO", "KG"),
            {
                USA: Flow(1000, (5000,) + (0,) * 11, 5),
                1: Flow(1000, (5000, 0, 0, 5000) + (0,) * 8, 25),
            },
        )
        self.assertTrue(label(a, late)["full"])
        self.assertEqual(quarter_check(a, late), (False, False))
        # Early excess shipments can bridge a later shortfall only with carry-over.
        old = Line(("NO", "KG"), {USA: Flow(10000, (5000, 0, 0, 5000) + (0,) * 8, 10)})
        self.assertEqual(quarter_check(old, line(5000, 5000)), (True, False))

    def test_sublines_and_masks(self):
        a, b = "841234567", "841234568"
        first = {a: line(10_000, 5000), b: line(10_000, 5000)}
        last = {a: line(2000, 5000), b: line(10_000, 13000)}
        self.assertEqual(at_six(first, last)["multiple_full"], 1)
        self.assertEqual(at_six(first, last).get("multiple_full_exact", 0), 0)
        self.assertNotIn("multiple_full", at_six(first, {b: last[b]}))
        c = stress(first, last, {"84"})
        self.assertEqual(c["loss"], 1)
        self.assertEqual(c.get("unmasked", 0), 0)
        self.assertEqual(c["annual"], 0)

    def test_period_partner_and_quantity(self):
        fixture = ["2", "2023", "'841234567'", "304", "NO", "KG", "12", "24", "36"] + [
            "1",
            "2",
            "3",
        ] * 12
        hs, i, units, flow = parse(fixture, 2023, 16)
        self.assertEqual((hs, i, units), ("841234567", 304, ("NO", "KG")))
        self.assertEqual((flow.number, flow.kg, flow.value), (12, 24, 36))
        for k, value in [
            (0, "1"),
            (1, "2024"),
            (2, "'999000111'"),
            (3, "U.S."),
            (8, "35"),
            (10, ""),
        ]:
            bad = fixture.copy()
            bad[k] = value
            with self.assertRaises(ValueError):
                parse(bad, 2023, 16)

    def test_counts_versus_kilograms(self):
        old, new = line(10000, 20000), line(7000, 23000, 5, 24)
        self.assertTrue(label(old, new)["full"])
        self.assertFalse(label(old, new, True)["full"])
        self.assertIsNone(label(old, None))
        self.assertIsNone(label(old, line(7000, 23000, units=("", "KG"))))
        with self.assertRaises(ValueError):
            total(line(7000, 23000, units=("TH", "KG")), True)
        self.assertTrue(retained(old, new, line(12000, 23000)))
        self.assertFalse(retained(old, new, line(12000, 22999)))

    def test_absence_differs_from_disappearance(self):
        old = line(10000, 10000)
        new = Line(("NO", "KG"), {1: Flow(1000, (20000,) + (0,) * 11, 40)})
        self.assertTrue(label(old, new)["full"])
        self.assertIsNone(label(old, None))
        with self.assertRaises(ValueError):
            examples({}, {"a": line(9999, 100)})

    def test_threshold_uses_original_denominators(self):
        old = line(20000, 10000)
        draws = threshold_draws(examples({}, {"a": old}), {"a": line(10000, 12000)})
        num, den = draws[0]
        self.assertEqual(num / den, 2.5)
        self.assertTrue(50000 * den >= 20000 * num)
        self.assertFalse(49999 * den >= 20000 * num)


if __name__ == "__main__":
    unittest.main()
