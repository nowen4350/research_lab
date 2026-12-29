"""Synthetic checks for World-minus-US arithmetic, source flags and monthly comparisons."""

import unittest

from trade_signal_motors import Flows, change, combine, quantities


def pair(**override):
    row = dict(
        period="201801",
        cmdCode="870323",
        reporterCode=156,
        partner2Code=0,
        typeCode="C",
        freqCode="M",
        classificationCode="H5",
        isOriginalClassification=True,
        aggrLevel=6,
        flowCode="M",
        customsCode="C00",
        motCode=0,
        qtyUnitCode=5,
        qtyUnitAbbr="u",
        altQtyUnitAbbr="u",
        isQtyEstimated=False,
        isAltQtyEstimated=False,
        isNetWgtEstimated=True,
        partnerCode=842,
        qty=300.0,
        altQty=300.0,
    )
    world = dict(row, partnerCode=0, qty=1000, altQty=1000)
    obj = {"data": [dict(row, **override), world], "error": "", "count": 2}
    return quantities(obj, "201801", "870323")


class VehicleTest(unittest.TestCase):
    def test_items_are_separate_from_estimated_weight(self):
        self.assertEqual(pair(), Flows(300, 700))
        self.assertIsNone(pair(isQtyEstimated=True))
        self.assertEqual(pair(isNetWgtEstimated=False), pair())

    def test_invalid_pairs(self):
        for issue in (
            dict(partnerCode=0),
            dict(partner2Code=842),
            dict(qty=301),
            dict(qty=300.1, altQty=300.1),
            dict(qty=2000, altQty=2000),
            dict(qtyUnitAbbr="kg"),
            dict(isQtyEstimated=None),
            dict(period="201802"),
            dict(freqCode="A"),
            dict(isOriginalClassification=False),
            dict(cmdCode="870324"),
        ):
            with self.subTest(issue=issue), self.assertRaises(ValueError):
                pair(**issue)

    def test_pool_before_comparing(self):
        after = combine([Flows(100, 100), Flows(20, 750)])
        delta = change(pair(), after)
        self.assertEqual([delta[k] for k in ("us", "outside", "both")], [-180, 150, -30])
        self.assertEqual(delta["us_pct"], -60.0)
        with self.assertRaises(ValueError):
            combine([])


if __name__ == "__main__":
    unittest.main()
