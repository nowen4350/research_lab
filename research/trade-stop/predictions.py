"""Predictions locked ahead of the specified historical windows. Integer quantities only."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Window:
    """All quantities in one unit and population, including the named source."""

    total: int
    named: int

    def __post_init__(self):
        if not (type(self.total) is int and type(self.named) is int):
            raise TypeError("Use integer natural units")
        if not 0 <= self.named <= self.total:
            raise ValueError("Source is not a subset of total")

    @property
    def rest(self):
        return self.total - self.named


def compare(old, new):
    if old is None or new is None:
        return None
    return {
        "base": old.total,
        "after": new.total,
        "named_base": old.named,
        "named_after": new.named,
        "lost": old.named - new.named,
        "other_change": new.rest - old.rest,
        "net": new.total - old.total,
    }


def decide(ac, compressor, gas, later):
    """Each argument is a compare record or None. Keep missing and contrary evidence."""
    result = dict.fromkeys(("equipment", "transfer", "lng", "recovery"), "open")
    if ac and ac["named_base"] > 0:
        result["equipment"] = (
            "pass"
            if 10 * ac["named_after"] < 7 * ac["named_base"]
            and 2 * ac["other_change"] >= ac["lost"]
            else "fail"
        )
    if compressor and ac and min(compressor["lost"], ac["lost"]) > 0:
        result["transfer"] = (
            "pass"
            if compressor["other_change"] * ac["lost"] < ac["other_change"] * compressor["lost"]
            else "fail"
        )
    if gas and gas["named_base"] > 0:
        result["lng"] = (
            "pass"
            if 10 * gas["named_after"] < 3 * gas["named_base"]
            and 0 < gas["other_change"] < gas["lost"]
            else "fail"
        )
    if gas and later and min(gas["base"], later["base"]) > 0:
        result["recovery"] = (
            "pass"
            if later["after"] * gas["base"] > gas["after"] * later["base"]
            and later["after"] * 20 >= 19 * later["base"]
            else "fail"
        )
    return result
