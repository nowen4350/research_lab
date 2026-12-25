"""Cross-border comparisons with the US, China and 48 other areas solved jointly."""

from compatibility import global_limits
from market_allocation import shock, world
from origin_trace import pct


def scenarios(net):
    direct = shock(net)
    further = shock(net, interdiction=0.25)
    withheld = shock(net, withhold=0.25)
    both = shock(net, interdiction=0.25, withhold=0.25)
    return {
        "two_way": (direct, {}),
        "reroute": (direct, {"expansion": 0.10}),
        "further_access": (further, {}),
        "third_country_inputs": (withheld, {}),
        "both": (both, {}),
        "qualified_both": (both, {"scale": global_limits(net, both)}),
        "qualified": (direct, {"scale": global_limits(net, direct)}),
        "qualified_further": (further, {"scale": global_limits(net, further)}),
        "qualified_indirect": (withheld, {"scale": global_limits(net, withheld)}),
    }


def joint(net, log=print):
    results = {}
    for name, (keep, flags) in scenarios(net).items():
        scores = {}
        for target in ("total", "common"):
            sol, y = world(net, keep, objective=target, **flags)
            scores[target] = pct(sol.level / y)
            log(name, target, scores[target])
        if scores["total"] < scores["common"] or scores["total"] > 100:
            raise AssertionError("Incompatible delivery fractions")
        results[name] = scores
    layers = [
        ("reroute", "two_way"),
        ("two_way", "further_access"),
        ("two_way", "third_country_inputs"),
        ("two_way", "qualified"),
        ("qualified", "qualified_further"),
        ("qualified", "qualified_indirect"),
        ("qualified_indirect", "qualified_both"),
        ("qualified_further", "qualified_both"),
        ("both", "qualified_both"),
        ("third_country_inputs", "both"),
        ("further_access", "both"),
        ("further_access", "qualified_further"),
        ("third_country_inputs", "qualified_indirect"),
    ]
    if not all(results[a][m] >= results[b][m] for a, b in layers for m in ["total", "common"]):
        raise AssertionError("Increasing capacity cannot hurt a feasible optimum")
    sol, y = world(net, shock(net), objective="basket")
    results["two_way"]["all_industries"] = pct(sol.level / y)
    if results["two_way"]["all_industries"] > results["two_way"]["common"]:
        raise AssertionError("Every-industry guarantee must imply area guarantee")
    return results
