from itertools import product

import pytest
from watch import watch


def test_alarm_and_costs_against_all_paths():
    for blocks in (1, 2):
        expected = dict(alarm=0, early=0, measurements=0, missed=0)
        for bits in product((0, 1), repeat=8):
            pr = 1
            ratio = 1
            alarm = None
            for i, bit in enumerate(bits):
                p = 0.01 if i < 4 else 0.25
                pr *= p if bit else 1 - p
                if i % (8 // blocks) == 0:
                    ratio = 1
                ratio *= 25 if bit else 0.75 / 0.99
                if ratio >= 20 * blocks and alarm is None:
                    alarm = i + 1
            n = alarm or 8
            expected["alarm"] += pr * (alarm is not None)
            expected["early"] += pr * (n <= 4)
            expected["measurements"] += pr * (16 - n)
            expected["missed"] += pr * (min(n, 4) * 0.01 + max(n - 4, 0) * 0.25)
        assert watch(16, 2, blocks, 0.01, 0.25, 8, 0.25) == pytest.approx(expected)
