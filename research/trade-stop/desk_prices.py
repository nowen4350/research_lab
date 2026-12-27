"""Where does compensation for office work enter US and Chinese purchases?"""

import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORT = HERE / "desk_prices.json"
YEARS = (2022, 2023, 2024)
PAIR = ("US", "CN")
TECH = ("J62_63",)
OFFICE = (*TECH, "M69_70", "M71", "M73")
WIDE = (*OFFICE, "K64", "K65", "K66")
ITEMS = ("tech", "office", "wide", "factory", "all", "us_wide", "cn_wide", "direct_wide")


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def solve(z, gross, primary, bills):
    """Rows supply columns. Solve cost shares without counting an upstream bill twice."""
    import numpy as np

    live = gross > 0
    check(np.all(gross >= 0) and np.all(z >= 0), "Negative supply")
    check(not np.any(z[:, ~live]) and not np.any(bills[~live]), "Empty columns")
    check(np.max(np.abs(z.sum(axis=0) + primary - gross)) < 1e-4, "Unbalanced costs")
    inv = np.divide(1.0, gross, out=np.zeros_like(gross, dtype=float), where=live)
    a = z * inv
    # A power with column sums strictly below one certifies convergence.
    size = np.ones(len(gross))
    for _k in range(1, 101):
        size = size @ a
        if size.max() < 1 - 1e-6:
            break
    else:
        raise ValueError("No contraction witness")
    b = np.column_stack((bills, primary)) * inv[:, None]
    cost = np.linalg.solve(np.eye(len(gross)) - a.T, b)
    check(np.max(np.abs(cost - a.T @ cost - b)) < 1e-10, "Equation residual")
    check(np.max(np.abs(cost[:, -1] - live.astype(float))) < 1e-9, "Reconstruction")
    check(np.min(cost[:, :-1]) >= -1e-10, "Negative compensation")
    return cost[:, :-1], b[:, :-1], (_k, round(float(size.max()), 7))


def table(w):
    import numpy as np

    g = w.output + w.inventory.sum(axis=2)
    payroll = w.other[0]
    check(np.min(payroll) >= 0 and set(WIDE) <= set(w.sectors), "Scope or payroll")
    manufacturing = np.array([s.startswith("C") for s in w.sectors])
    check(manufacturing.sum() == 19, "Manufacturing count")
    columns = [payroll * np.isin(w.sectors, group) for group in (TECH, OFFICE, WIDE)]
    columns += [payroll * manufacturing, payroll]
    columns += [
        columns[2] * np.equal(np.arange(w.c), w.areas.index(code))[:, None] for code in PAIR
    ]
    costs, direct, witness = solve(
        w.z.reshape(w.n, w.n),
        g.ravel(),
        w.other.sum(axis=0).ravel(),
        np.stack(columns).reshape(len(columns), -1).T,
    )
    shares = np.column_stack((costs, direct[:, 2]))
    out = {
        "power_bound": list(witness),
        "inactive": int((g == 0).sum()),
        "above_gross": int((w.z.sum(axis=(0, 1)) > g + 0.001).sum()),
    }

    def weighted(basket):
        check(basket.sum() > 0, "No purchases")
        mix = basket.ravel() / basket.sum()
        return {name: round(float(100 * x), 7) for name, x in zip(ITEMS, mix @ shares, strict=True)}

    for code in PAIR:
        i = w.areas.index(code)
        final = w.final[:, :, i, :]
        all_orders = final.sum(axis=-1)
        local = np.zeros_like(all_orders)
        local[i] = manufacturing
        out[code] = {
            "orders": weighted(all_orders),
            "households": weighted(final[:, :, 1]),
            "investment": weighted(final[:, :, 3]),
            "manufactures": weighted(all_orders * manufacturing),
            "common": weighted(local),
        }
        for j in np.flatnonzero(manufacturing):
            check(g[i, j] > 0, "Inactive plant")
            unit = np.zeros_like(all_orders)
            unit[i, j] = 1
            out[code][w.sectors[j]] = weighted(unit)
    # The dual check follows 50 baskets forward through quantities. Each
    # compensation bill follows the location of production, not ownership.
    gross = g.ravel()
    inverse = np.divide(1.0, gross, out=np.zeros_like(gross), where=gross > 0)
    system = np.eye(w.n) - w.z.reshape(w.n, w.n) * inverse
    baskets = w.final.sum(axis=-1).reshape(w.n, w.c)
    needed = np.linalg.solve(system, baskets)
    check(np.min(needed) > -1e-7, "Negative induced output")
    out["border"] = {}
    for name, bill in zip(ITEMS[:3], columns[:3], strict=True):
        payments = (needed * (bill.ravel() * inverse)[:, None]).reshape(w.c, w.s, w.c).sum(axis=1)
        check(
            np.allclose(
                payments.sum(axis=0), baskets.T @ costs[:, ITEMS.index(name)], rtol=1e-10, atol=1e-7
            ),
            "Primal and dual disagree",
        )
        net = payments.sum(axis=0) - payments.sum(axis=1)
        check(abs(net.sum()) < 1e-5, "World transfers fail to cancel")
        out["border"][name] = {}
        for code in PAIR:
            i = w.areas.index(code)
            imported = payments[:, i].sum() - payments[i, i]
            exported = payments[i].sum() - payments[i, i]
            scale = 100 / baskets[:, i].sum()
            out["border"][name][code] = {
                "imports": round(float(imported * scale), 7),
                "exports": round(float(exported * scale), 7),
                "net": round(float(net[i] * scale), 7),
                "foreign_orders_pct": round(float(100 * exported / payments[i].sum()), 7),
            }
    return out


def verify_network():
    """Two suppliers with a cycle. Use the closed form as an independent check."""
    import numpy as np

    for a in range(10):
        for b in range(10):
            z = np.array([[0.0, a], [b, 0.0]])
            costs = np.array([10.0 - b, 10.0 - a])
            compensated = np.diag(costs)
            result, _, _ = solve(z, np.array([10.0, 10.0]), costs, compensated)
            oracle = np.array([[10, b], [a, 10]]) @ compensated / (100 - a * b)
            check(np.allclose(result, oracle, rtol=1e-13, atol=1e-13), "Closed form")
    print("Matched 100 cyclic supply examples")


def rebuild(root):
    from figaro import DEMAND, PRIMARY, read

    verify_network()
    ledger = json.loads((HERE / "files.json").read_text())["documents"]["io.tsv.gz"]
    path = root / "trade-stop/v1/io.tsv.gz"
    with path.open("rb") as f:
        check(hashlib.file_digest(f, "sha256").hexdigest() == ledger["sha256"], "FIGARO digest")
    check(PRIMARY[0] == "D1" and DEMAND == ["P3_S13", "P3_S14", "P3_S15", "P51G"], "Codes")
    return {str(year): table(w) for year, w in read(path, YEARS)}


def exposure(row, inside, rest=0, *, factory=None):
    """Percentage points of a fixed basket. Remove 99.9% of the task bill."""
    if factory is None:
        factory = rest
    check(0 <= min(inside, rest, factory) <= max(inside, rest, factory) <= 1, "Task fractions")
    return 0.999 * (
        row["wide"] * inside
        + (row["all"] - row["wide"] - row["factory"]) * rest
        + row["factory"] * factory
    )


def crossing(us, cn, *, factory_only=False):
    """Relative take-up outside selected industries for equal basket exposure."""
    gap = us["wide"] - cn["wide"]
    delta = cn["factory"] - us["factory"] if factory_only else cn["all"] - us["all"] + gap
    return gap / delta if delta else None


def compare(data):
    check(list(data) == list(map(str, YEARS)), "Missing vintages")
    for year, annual in data.items():
        us, cn = (annual[code] for code in PAIR)
        print(year, annual["power_bound"], annual["inactive"], annual["above_gross"])
        codes = [k for k in us if k.startswith("C")]
        check(len(codes) == 19 and us.keys() == cn.keys(), "Mismatched sectors")
        for country in (us, cn):
            for row in country.values():
                check(
                    set(row) == set(ITEMS)
                    and 0 <= row["tech"] <= row["office"] <= row["wide"] <= row["all"] + 1e-6,
                    "Nesting",
                )
                check(row["factory"] + row["wide"] <= row["all"] + 1e-6, "Disjoint scopes")
                check(row["cn_wide"] + row["us_wide"] <= row["wide"] + 1e-6, "Source double count")
            for item in ITEMS:
                check(
                    abs(sum(country[k][item] for k in codes) / 19 - country["common"][item]) < 2e-7,
                    "Common weights",
                )
        for scope, regions in annual["border"].items():
            for code, flow in regions.items():
                check(abs(flow["net"] - flow["imports"] + flow["exports"]) < 2e-7, "Net payments")
                if scope == "wide":
                    row = annual[code]["orders"]
                    check(
                        abs(row["wide"] - row[code.lower() + "_wide"] - flow["imports"]) < 2e-7,
                        "Foreign share",
                    )
        print("CN larger", [k for k in codes if cn[k]["wide"] > us[k]["wide"]])
        for name in ("orders", "manufactures", "common", "C26", "C28"):
            u, v = us[name], cn[name]
            print(
                name,
                *(
                    round(x, 4)
                    for x in (
                        u["wide"],
                        v["wide"],
                        u["factory"],
                        v["factory"],
                        crossing(u, v),
                        crossing(u, v, factory_only=True),
                        exposure(u, 0.5, 0.1),
                        exposure(v, 0.5, 0.1),
                    )
                ),
            )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path)
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    if args.output and not args.root:
        cli.error("--output requires original inputs")
    data = rebuild(args.root) if args.root else json.loads(REPORT.read_text())
    compare(data)
    if args.output:
        args.output.write_text(json.dumps(data, indent=2) + "\n")
    elif args.root:
        check(data == json.loads(REPORT.read_text()), "Changed salary exposure")
        print("Matched three 3200-sector systems and all baskets")
