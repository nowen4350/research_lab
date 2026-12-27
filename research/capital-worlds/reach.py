"""Two physical output comparisons, kept in their own units and time periods."""

import argparse
import json
from fractions import Fraction as F
from itertools import product
from pathlib import Path

from automakers import cutoff, digest, inputs, lock, pair_sum, read, require, rows

HERE = Path(__file__).resolve().parent
STEEL = HERE.parent / "production-graph/steelgraph.json"


def steel_case(mt_u, mt_c, pct_u, pct_c):
    # One percent in the US and half as much in China, over one year.
    us, cn = mt_u * 10000, mt_c * 5000
    full = [us, cn]
    early = [us * pct_u / 100, cn * pct_c / 100]
    return early, full, cutoff(early, full)


def compare(early, full):
    w = cutoff(early, full)
    return dict(
        threshold=str(w),
        threshold_pct=float(100 * w),
        pool_at_pct={
            str(i): [float(a + (b - a) * F(i, 100)) for a, b in zip(early, full, strict=True)]
            for i in (0, 1, 2, 4, 5, 100)
        },
    )


def outlook(panel):
    earlier = panel["2025-10"]
    latest = panel["2026-10"]
    extrap = [max(0, 2 * x - y) for x, y in zip(latest, earlier, strict=True)]
    return {
        "period": "January to October 2027",
        "order": ["US", "China"],
        "primary": latest,
        "rival": extrap,
    }


def collect(root=None):
    data = read(".json")["inputs"]
    companies, national = inputs(data, read("-files.json"), lock())
    group = {k: pair_sum([r[k] for r in companies.values()]) for k in national}
    us, cn = national["2026-10"]
    steel = json.loads(STEEL.read_text(), parse_float=F)["inputs"]["worldsteel"]
    u, c = steel["USA"], steel["CHN"]
    early, full, _ = steel_case(u["Mt"], c["Mt"], u["electric_pct"], c["electric_pct"])
    corners = [
        steel_case(u["Mt"] + a, c["Mt"] + b, u["electric_pct"] + x, c["electric_pct"] + y)[2]
        for a, b, x, y in product([F(-1, 20), F(1, 20)], repeat=4)
    ]
    rate = F(-41, 1000)
    if root:
        f = root / "automakers/v1/cn26.html"
        require(digest(f) == read("-files.json")["documents"]["cn26.html"]["sha256"], "NBS vintage")
        (line,) = [r for r in rows(f) if r.startswith("Motor Vehicles (10,000 sets)")]
        require(F(line.split()[-1]) / 100 == rate, "Growth rate")
        require(
            "statistical coverage" in f.read_text()
            and "different from the coverage" in f.read_text(),
            "Change of scope",
        )
    drop = group["2025-10"][1] - group["2026-10"][1]
    return dict(
        vehicles=compare([F(x, 100) for x in group["2026-10"]], [us / 100, F(cn, 100)]),
        steel=compare(early, full),
        steel_corner_pct=[float(100 * v) for v in (min(corners), max(corners))],
        auto_panel_loss_cn=drop,
        raw_rate_pct=float(100 * (F(cn, national["2025-10"][1]) - 1)),
        portion_of_raw_change=float(F(drop, national["2025-10"][1] - cn)),
        portion_using_rebased_level=float(drop / (cn / (1 + rate) - cn)),
        firm_ratio_needed=float(us / cn),
        outlook=outlook(group),
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path)
    report = collect(cli.parse_args().root)
    require(
        report == json.loads((HERE / "reach-lock.json").read_text()), "Changed thresholds or call"
    )
    print(report)
