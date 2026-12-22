from fractions import Fraction as F
from itertools import product

from worlds import Stage, commissioned, organization, signals, value


def test_queue_conservation():
    for old, incoming, slots in product(range(8), repeat=3):
        stage = Stage(slots, 2, old)
        done = stage.step(incoming)
        assert done <= slots and stage.queued + done == old + incoming
        assert stage.spent == 2 * done


def test_organization():
    for n, requests, days, free, review in product(
        (1, 2, 3), (0, 12), (0, 10), (False, True), range(26)
    ):
        row = organization(teams=n, requests=requests, days=days, free_code=free, reviewers=review)
        assert row["delivered"] == days * min(n * min(requests, 10 if free else 6), review, 20)
        assert row["backlog"] + row["delivered"] == n * days * requests
    assert organization(free_code=True, reviewers=12)["review_queue"] == 80
    assert organization(reviewers=12)["review_queue"] == 0


def test_information():
    for name, states in signals():
        assert sum(w * p for w, p, _ in states) == F(1, 1000)
        net = value(states, damage=10000, prevention=50, fee=1)
        assert (
            net == {"perfect": F(17, 2), "selective": F(1411, 200), "noisy": -1, "known": -1}[name]
        )
    assert value([(1, F(1, 1000), 1)], 10000, 50) == 0


def test_shock_and_recovery():
    for daily in (12, 16):
        installed = supplied = 0
        parts = [16] * 4 + [0] * 4 + [16] * 2
        for t, (done, waiting, stock) in enumerate(commissioned([daily] * 10, parts, 16)):
            installed += done
            supplied += parts[t]
            assert stock + installed == supplied + 16
            assert waiting + installed == daily * (t + 1)
            assert min(stock, waiting) == 0
        assert installed == 112
