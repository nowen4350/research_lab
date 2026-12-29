"""Constructed line splits, rates and industry differences."""

import pytest
from retaliation_robust import national_check
from retaliation_scope import filters


def test_full_schedule_preserves_slots_and_does_not_open_partial_groups():
    a, b, c, d, x, y, t = "111101", "111201", "111301", "111401", "111501", "111502", "111601"
    info = {a: "food", b: "food", c: "food", d: "wood", x: "food", t: "food"}
    national = {
        k: dict(listed=2 if k == a else 0, all=k == a, lines=3 if k == c else 2) for k in (*info, y)
    }
    taxes = {a: {15}}

    def screen(keys):
        return filters(set(info), [a], [(k,) for k in keys], info, national, taxes)

    out = screen([b, c, d, x])
    assert len(out["uniform"]) == 4
    assert out["slots"] == [(b,), (d,), (x,)]
    assert out["heading"] == [(b,), (d,)]
    assert out["industry"] == [(b,), (x,)]
    taxes[a] = {10, 15}
    assert not screen([b])["uniform"]
    taxes[a] = {10}
    national[a]["all"] = False
    assert not screen([b])["uniform"]
    national[a]["all"] = True
    national[b]["listed"] = 1
    with pytest.raises(ValueError, match="basket"):
        screen([b])


def test_only_one_rate_within_each_changed_chapter():
    a, b, c, d = "111101", "111201", "111301", "111401"
    info = dict.fromkeys([a, b, c, d], "wood")
    national = {k: dict(listed=int(k in (a, b)), all=k in (a, b), lines=1) for k in info}
    out = filters(set(info), [a, b], [(c, d)], info, national, {a: {10}, b: {15}})
    assert not any(out.values())
    with pytest.raises(ValueError, match="Missing"):
        filters(set(info), [a, b], [(c, d)], info, national, {a: {10}})


def test_transfer_items_one_by_one():
    a, b, c = "112211", "112212", "112233"
    keys = [a + "00", a + "10", b + "00", b + "10", c + "00"]
    options = [(b,), (c,)]
    assert national_check(keys, {10: keys[:2]}, [a], options) == {(b,)}
    assert not national_check(keys, {10: [keys[0]], 15: [keys[1]]}, [a], options)
    assert not national_check(keys, {10: [keys[0]]}, [a], options)
    with pytest.raises(ValueError, match="Ambiguous"):
        national_check(keys, {10: keys[:2], 15: keys[:1]}, [a], options)
