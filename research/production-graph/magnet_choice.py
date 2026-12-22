"""Information value for a hypothetical annual magnet allocation."""

import sys
from pathlib import Path

from robot_demand import MILLION, PATHS, ledger, needed

sys.path.append(str(Path(__file__).resolve().parents[1] / "observability"))
from observation_graph import Node, decide


def need_t(millions, kg, shape, life):
    return round(max(needed(ledger(millions * MILLION, shape, life, kg))) / 1000)


def plan(known_size, budget=1, undercost=3):
    """Costs are annual tonnes of unnecessary reservation or weighted shortfall."""

    def burden(required):
        return {
            f"reserve_{t}": -max(t - required, undercost * (required - t))
            for t in range(0, 525000, 25000)
        }

    choices = {
        "fleet": {100: 1, 1000: 1},
        "kg": {2: 1, 3: 1},
        "path": dict.fromkeys(PATHS, 1),
        "life": {5: 1, 12: 1},
    }
    nodes = {k: Node((), lambda v=v: v, "Equal scenario weights", 0) for k, v in choices.items()}
    nodes["required"] = Node(
        tuple(choices),
        lambda *args: {need_t(*args): 1},
        "Smallest constant annual outside supply in tonnes",
    )
    r = decide(nodes, "required", {"fleet": 1000} if known_size else {}, budget, burden)
    return {
        "worlds": r["states"],
        "now": r["stop"],
        "first": r["choice"],
        "gain": float(r["gain"]),
        "gains": {k: float(v) for k, v in r["gains"].items()},
    }


def options():
    return {
        f"{'fixed' if fixed else 'open'}_{k}_checks_{penalty}x": plan(fixed, k, penalty)
        for fixed in (False, True)
        for k in (1, 2)
        for penalty in (1, 3)
    }
