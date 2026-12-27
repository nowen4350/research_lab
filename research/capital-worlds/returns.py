"""Distance per completed reaction across two uniform semicircles."""

import argparse
from math import asin, fsum, log, pi, sqrt
from pathlib import Path

from data.evidence import anchors, archived, read


def central(q, density=1):
    """Pairs from the nearest half-disks using the origin."""
    if density <= 0 or q < 0:
        raise ValueError("Resource amount")
    return 4 * q * sqrt(2 * q / (pi * density)) / 3


def strip(depth, radius=1, density=1):
    """Pairs and their total distance if meeting is possible along the entire diameter."""
    if radius <= 0 or density <= 0 or not 0 <= depth <= radius:
        raise ValueError("Resource domain")
    t = depth / radius
    c = sqrt((1 - t) * (1 + t))
    mass = density * radius**2 * (t * c + asin(t))
    # Rationalize 1 - c^3 to keep the quadratic term for very small t.
    work = 4 * density * radius**3 * t * t * (1 + c + c * c) / (3 * (1 + c))
    return mass, work


def routed(q, radius=1, density=1):
    total, full = strip(radius, radius, density)
    if not 0 <= q <= total:
        raise ValueError("Amount exceeds the endowment")
    if q == 0 or q == total:
        return 0 if not q else full
    lo, hi = 0, radius
    for _ in range(80):
        depth = (lo + hi) / 2
        if strip(depth, radius, density)[0] < q:
            lo = depth
        else:
            hi = depth
    return strip(hi, radius, density)[1]


def copies(q, sites, fixed, unit, haul):
    """Separate, equally dense territories with replicated geometry."""
    if sites < 1 or int(sites) != sites or min(q, fixed, unit, haul) < 0:
        raise ValueError("Site comparison")
    return sites * fixed + unit * q + haul * sites * central(q / sites)


def separation(x):
    """Reversible ideal separation work / RT per mole of the rarer component."""
    if not 0 < x <= 0.5:
        raise ValueError("Mole fraction")
    return -fsum((x * log(x), (1 - x) * log(1 - x))) / x


def report():
    print("Share of disk, center distance, distributed distance, ratio")
    for p in (0.001, 0.01, 0.1, 0.25, 0.5, 1):
        q = p * pi / 2
        print(p, central(q), routed(q), routed(q) / central(q))
    print("Site count, total bill at setup 0.40, total bill at setup 0.20")
    for n in (1, 2, 3, 4):
        print(n, *(copies(1, n, f, 0, 1) for f in (0.4, 0.2)))
    print("One site saves setup, two save", central(1) - 2 * central(0.5), "distance")
    print("Work/RT per target mole", [(x, separation(x)) for x in (0.5, 0.01, 0.001)])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path)
    args = cli.parse_args()
    report()
    if args.root:
        ledger = read(Path(__file__).with_name("returns-files.json"))
        for k, doc in ledger["documents"].items():
            anchors(archived(args.root / ledger["directory"], Path(k).stem, doc), doc, compact=True)
        print(
            "Checked",
            len(ledger["documents"]),
            "documents and",
            sum(len(d["checks"]) for d in ledger["documents"].values()),
            "passages",
        )
