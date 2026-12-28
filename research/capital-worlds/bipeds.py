"""When can one market have 100 million accepted bipeds from future cohorts?"""

import argparse
import json
import re
from pathlib import Path

from data.evidence import anchors, archived, read

HERE = Path(__file__).resolve().parent
FILES = HERE / "biped-files.json"
RESULT = HERE / "bipeds.json"
PROOFS = HERE.parents[1] / "proofs"
GOAL = 100_000_000
PEAK = 11_000_000
SEED = 100_000


def ramp(seed, limits, factor=(2, 1)):
    """Accepted additions, excluding the seed. No unused annual capacity carries."""
    p, q = factor
    if min(p, q) < 1 or seed < 0:
        raise ValueError("Need positive growth factor and nonnegative initial additions")
    path = []
    for limit in limits:
        if limit < 0:
            raise ValueError("Negative annual ceiling")
        seed = min(seed * p // q, limit)
        path.append(seed)
    return path


def live(path, life):
    if life < 0:
        raise ValueError("Negative service life")
    return sum(path[max(0, len(path) - life) :])


def minimum_seed(limits, life, factor=(2, 1), target=GOAL):
    """Monotonicity permits bisection. The starting rate may be as large as the peak."""
    if factor[0] < factor[1]:
        raise ValueError("Need nondecreasing growth allowance")
    lo, hi = 0, max(limits, default=0)

    def meets(n):
        return live(ramp(n, limits, factor), life) >= target

    if not meets(hi):
        return None
    while lo < hi:
        mid = (lo + hi) // 2
        if meets(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo


def verify_lean():
    src = (PROOFS / "Studies/Bipeds.lean").read_text()
    if f"possible (budget seed {PEAK}) 10 10 {GOAL} ↔ 2000000 ≤ seed" not in src:
        raise ValueError("Check checkpoint statement")
    checks = re.findall(
        r"#guard live \(installed \(budget (\d+) (\d+)\)\) (\d+) (\d+) == (\d+)",
        (PROOFS / "CheckBipeds.lean").read_text(),
    )
    if len(checks) != 5 or len(set(checks)) != 5:
        raise ValueError("Missing calibration examples")
    for row in checks:
        seed, peak, n, life, total = map(int, row)
        if live(ramp(seed, [peak] * n), life) != total:
            raise ValueError(f"Reconcile Lean and Python on {row}")


def verify_anchors(docs):
    """Require the numerical passages used in the cases, even without the raw files."""
    required = {
        "unitree.pdf": ["产量 5,716 545 9", "出货量 5,511 537 9", "销量 5,215 412 5"],
        "altmarch.pdf": ["人形机器人 - - 2.26 4.50 7.50", "四足机器人 - - 3.46 6.90 11.50"],
        "tesla1.pdf": [
            "designed for 1 million robots a year",
            "long-term annual production capacity of 10 million robots",
        ],
        "tesla3.pdf": ["California Optimus - Early Ramp", "Texas Optimus - Construction"],
        "figure.html": ["one robot per hour cycle time"],
        "outlook.html": ["in use by 2050, at 302.3 million", "U.S. at 77.7 million"],
        "target.html": ["up to 12,000 humanoid robots per year"],
        "ministry.html": ["产量超4万台", "预计全年将突破10万台"],
        "g1.html": ["23~43 joint motors"],
        "r1.html": ["Total Joints) 20 26 26-40"],
        "july.html": ["约18000台", "单款双足人形机器人（G1）累计生产下线约11000台"],
    }
    if set(docs) != set(required):
        raise ValueError("Changed document set")
    for name, passages in required.items():
        if set(passages) - {rec["text"] for rec in docs[name]["checks"]}:
            raise ValueError(f"Revisit the transcription in {name}")


def build():
    out = {}
    for label, peak, factor in [
        ("free_double", GOAL, (2, 1)),
        ("limited_double", PEAK, (2, 1)),
        ("limited_half_growth", PEAK, (3, 2)),
        ("larger_double", 20_000_000, (2, 1)),
    ]:
        path = ramp(SEED, [peak] * 14, factor)
        out[label] = dict(
            path=path,
            stock_2035={str(life): live(path[:9], life) for life in (5, 6, 10)},
            stock_2040={str(life): live(path, life) for life in (5, 10, 14)},
            first_2026=minimum_seed([peak] * 14, 10, factor),
            first_2030=minimum_seed([peak] * 10, 10, factor),
        )
    required = GOAL // 10
    return dict(
        goal=GOAL,
        annual=required,
        seed=SEED,
        cases=out,
        turnover=[
            dict(life=t, minimum_annual=(GOAL + t - 1) // t, max_at_combined_designs=t * PEAK)
            for t in (5, 8, 9, 10, 14)
        ],
        unitree=dict(
            production=5716,
            shipped=5511,
            sold=5215,
            project=[0, 0, 22600, 45000, 75000],
            sites_at_full_rate=(required + 74999) // 75000,
            sites_at_four_fifths=(required + 59999) // 60000,
            sites_started_together=(GOAL - 1) // (22600 + 45000 + 75000 * 6) + 1,
        ),
        figure_lines=(required + 11999) // 12000,
        g1_motors=23 * required,
        g1_installed=23 * GOAL,
        r1_joint_positions=20 * required,
        china_all_humanoids_2050=302_300_000,
        us_all_humanoids_2050=77_700_000,
        china_min_biped_basis_points=(GOAL * 10000 + 302_300_000 - 1) // 302_300_000,
        max_other_delay_or_loss=10 * PEAK - GOAL,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    docs = read(FILES)["documents"]
    verify_anchors(docs)
    verify_lean()
    if args.root:
        for name, doc in docs.items():
            path = archived(args.root / "walkers/v1", Path(name).stem, doc)
            anchors(path, doc, compact=True)
        print(
            "Verified",
            len(docs),
            "documents and",
            sum(len(x["checks"]) for x in docs.values()),
            "passages.",
        )
    result = build()
    if args.write:
        args.write.write_text(json.dumps(result, indent=2) + "\n")
    elif result != read(RESULT):
        raise ValueError("Bipedal scenario or site count changed")
    print("Four growth paths, five Lean examples and eleven source files checked.")


if __name__ == "__main__":
    main()
