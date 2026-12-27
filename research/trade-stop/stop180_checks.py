"""Small checks use published records, synthetic networks and the locked scientific stack."""

import itertools
import json
import math
from fractions import Fraction as Q

import numpy as np
from figaro import Network
from stop180_certificates import Schedule, physical, thresholds
from stop180_grid import GRID, table
from stop180_inputs import BRIDGE, GOODS, HERE, HORIZON
from stop180_network import Case, Production, batch, ration
from stop180_portfolio import optimum
from stop180_screen import LOCK, SCREEN, digest


def demand(ok, message):
    if not ok:
        raise ArithmeticError(message)


def synthetic():
    # The US requires four equal units, one from China and three from a third area.
    # The third-area producer in turn requires half its input from China.
    n = len(GOODS)
    i, j = GOODS.index("C26"), GOODS.index("C29")
    z = np.zeros((3, n, 3, n))
    f = np.zeros((3, n, 3, 4))
    z[1, i, 0, j], z[2, i, 0, j] = 1, 3
    raw = GOODS.index("C25")
    z[1, raw, 2, i], z[2, raw, 2, i] = 1, 1
    f[:, :, :, 0] = 4
    net = Network(["US", "CN", "MX"], GOODS, z, f, np.zeros((3, n, 3)), np.zeros((6, 3, n)))
    r = np.zeros((n, n))
    r[raw, i] = r[i, j] = 1

    def model(days=0, **kw):
        return Production(net, r, [days] * n, [days] * n, Case(**kw))

    def measure(m):
        p, _, _ = m.run()
        return (1 - p[:, j].mean()) * 180

    for policy, match in itertools.product(GRID["policy"], GRID["match"]):
        m = model(scope="none", replace=1, policy=policy, match=match)
        demand(np.allclose(m.run()[0], 1), "No-shock loss")
    for d in [0, 15, 20, 90, 180]:
        specific = measure(model(days=d, scope="direct"))
        pool = measure(model(days=d, scope="direct", match="pool"))
        demand(abs(specific - 0.25 * max(0, 165 - d)) < 1e-8, "Check reserved stock")
        demand(abs(pool - max(0, 0.25 * 165 - d)) < 1e-8, "Check pooled stock")
    world = measure(model())
    demand(abs(world - (0.25 * 165 + 0.75 * 0.5 * 150)) < 1e-8, "Third-area timing")
    demand(abs(measure(model(scope="us_only")) - 41.25) < 1e-8, "Bilateral controls")
    demand(
        abs(measure(model(scope="direct", replace=1, divert=1, qualification=60)) - 11.25) < 1e-8,
        "Untimely or lost substitute",
    )
    demand(
        abs(measure(model(scope="direct", replace=1, divert=0)) - 41.25) < 1e-8,
        "Created replacement",
    )
    demand(measure(model(transit=180)) < 1e-8, "Blocked previously loaded material")
    for policy in GRID["policy"]:
        m = model(0, policy=policy, replace=1, divert=0.2)
        m.run()
    for rule, answer in [("lines", 0.6), ("pool", 0.6), ("independent", 0.42), ("disjoint", 0.3)]:
        x, _, _, _ = batch(
            np.zeros((2, 1)),
            np.array([[0.6], [0.7]]),
            np.zeros((2, 1)),
            np.array([0, 0]),
            np.ones((2, 1), bool),
            1,
            rule,
            1,
        )
        demand(abs(x.item() - answer) < 1e-8, "Incorrect loss overlap")


def conservation():
    # Enumerate integer orders including zero home markets and zero residual demand.
    items = [
        (q, h, f, x)
        for q in range(7)
        for h in range(q + 1)
        for f in range(q + 1)
        for x in [0, 0.25, 0.8, 1]
    ]
    q, h, f, x = np.array(items).T
    for policy in GRID["policy"]:
        loc, away, left = ration(x, q, h, f, policy)
        demand(np.all((loc >= 0) & (loc <= 1) & (away >= 0) & (away <= 1)), "Ration fractions")
        if policy == "home":
            total = h * loc + (q - h) * away
        else:
            total = (q - f) * loc + left
            demand(np.all((left >= 0) & (left <= f + 1e-10)), "Final flow")
        demand(np.allclose(total, x * q), "Ration conservation")
    return len(items) * 3


def published():
    model = json.loads((HERE / "stop180.json").read_text())
    cert = json.loads((HERE / "stop180-rates.json").read_text())
    screen = json.loads(SCREEN.read_text())
    demand(digest(screen) == json.loads(LOCK.read_text())["predictions_sha256"], "Screen changed")
    demand(model["common_clocks"] == thresholds(), "Clock changes")
    for key, rec in model["reference"].items():
        demand(
            abs(sum(d["days"] for d in rec["binding"].values()) - rec["days"]) < 1e-4,
            "Attribution sum",
        )
        demand(abs(rec["days"] / 1.8 - rec["loss_pct"]) < 1e-4, "Days or percentage")
        if key in screen:
            demand(rec["loss_pct"] == screen[key]["world"], "Frozen rank changed")
        fixed = model["stock_bounds"][key]["loss_pct_by_movable_pct"]["0"]
        demand(abs(fixed[0] - model["contrasts"]["direct"][key]) < 1e-4, "Stock timing")
    demand(len(model["reference"]) == 18, "Sector coverage")
    grid = model["grid"]
    total = math.prod(map(len, GRID.values()))
    demand(grid["axes"] == GRID and grid["all"]["cases"] == total, "Grid changed")
    for key, counts in grid["all"]["industries"].items():
        for measure in ("first", "top3", "possible3", "over10", "no_loss"):
            demand(
                counts[measure]
                == sum(group["industries"][key][measure] for group in grid["by_match"].values()),
                "Grid margins",
            )
    trials = physical()
    for name, row in cert["rows"].items():
        a, b, rate, base, extra, s, scale, missing = row
        demand(a + b == HORIZON and min(row) >= 0 and scale > 0, "Invalid date, quantity or unit")
        item = Schedule(*(Q(v, scale) for v in (rate, base, extra, s)), a)
        demand(item.missed() * scale == missing, "Check exact loss")
        demand(item.solve() == cert["days_lost"][name], "Re-solve daily production LP")
        if name in trials:
            demand(row == trials[name].ticks(), "Check against physical benchmarks")
    demand(len(cert["rows"]) == 13, "Missing LPs")
    a = np.zeros((2, len(BRIDGE)))
    a[1, :4] = 1
    rank = table(a)
    demand(
        rank["all_zero"] == 1
        and rank["industries"]["C16"]["first"] == 0
        and rank["industries"]["C16"]["top3"] == 0
        and rank["industries"]["C16"]["possible3"] == 1,
        "Zero or tied leaders",
    )
    demand(optimum([(Q(4), Q(1, 4)), (Q(3), Q(3, 4))], Q(5, 4)) == 2, "Inventory LP")
    return total


def check():
    synthetic()
    n = conservation()
    total = published()
    print(
        f"Checked {n} allocation balances, network controls, 13 LPs, 18 sectors, "
        f"{total} saved scenarios by margins and the frozen predictions."
    )
