"""Exploratory decomposition of the earlier locked import sample. No firm attribution."""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median
from zipfile import ZipFile

from offset_lock import HERE, inputs, verify
from offset_rules import panel, score, seasonal
from paired_exports import compare
from trade_tape import ZERO, member, read_month, sha

GROUP = {
    "Vietnam": b"5520",
    "Thailand": b"5490",
    "Malaysia": b"5570",
    "Indonesia": b"5600",
    "Cambodia": b"5550",
    "Philippines": b"5650",
}
ORIGINS = GROUP | {"Mexico": b"2010", "India": b"5330"}
VN = [GROUP["Vietnam"]]
RESULT = HERE / "diversion.json"


def load(root, period):
    name = f"IMDB{period[2:]}.ZIP"
    source = json.loads((HERE / "files.json").read_bytes())["documents"][name]
    path = root / name
    if sha(path) != source["sha256"]:
        raise ValueError(f"Changed trade file {name}")
    with ZipFile(path) as z:
        names = {
            r[:4]: r[11:].strip().decode() for r in z.read(member(z, "COUNTRY.TXT")).splitlines()
        }
        if any(names[c] != k.upper() for k, c in ORIGINS.items()):
            raise ValueError("Confirm origin codes")
    return read_month(root, period)


def gain(a, b, keys):
    """Count increases separately. A decline in one country cannot cancel another's gain."""
    return sum(max(0, b.get(k, 0) - a.get(k, 0)) for k in keys)


def percentage(x):
    return round(100 * x, 3)


def gaps(rows, keys, haircut, need=100, *, whole=False):
    # Demand is a fixed fraction of the earlier import flow. By default deduct only increases.
    deficits = []
    for r in rows:
        required = need * r["target"]
        kept = 100 * r["outside"] - haircut * gain({} if whole else r["b"], r["c"], keys)
        if kept < 0:
            raise ValueError("Double deduction")
        deficits.append(max(0, required - kept) / required)
    return {"below": sum(x > 0 for x in deficits), "median_gap_pct": percentage(median(deficits))}


def describe(rows):
    exposed = [r for r in rows if r["high"]]
    hits = [r for r in exposed if r["shock"]]
    others = [r for r in exposed if not r["shock"]]
    if not hits or not others:
        raise ValueError("Empty comparison")
    groups = {k: [v] for k, v in ORIGINS.items()} | {"six": list(GROUP.values())}
    origins = {}
    for k, keys in groups.items():

        def grows(r, keys=keys):
            return gain(r["b"], r["c"], keys) > 0

        origins[k] = {
            "gained": sum(map(grows, hits)),
            "prior_gain": sum(gain(r["a"], r["b"], keys) > 0 for r in hits),
            "other_gain": sum(map(grows, others)),
            "other_prior_gain": sum(gain(r["a"], r["b"], keys) > 0 for r in others),
            "gain_half_loss": sum(2 * gain(r["b"], r["c"], keys) >= r["loss"] for r in hits),
            "pivotal": sum(
                r["margin"] >= 0 and 2 * gain(r["b"], r["c"], keys) > r["margin"] for r in hits
            ),
        }
    return {
        "matched": len(rows),
        "high": len(exposed),
        "shock": len(hits),
        "other_high": len(others),
        "replaced_half": sum(r["margin"] >= 0 for r in hits),
        "origins": origins,
        "no_china": {
            "as_observed": gaps(exposed, [], 0),
            "no_vn_gain": gaps(exposed, VN, 100),
            "half_six_gain": gaps(exposed, GROUP.values(), 50),
            "no_six_gain": gaps(exposed, GROUP.values(), 100),
            "no_vn": gaps(exposed, VN, 100, whole=True),
            "no_six": gaps(exposed, GROUP.values(), 100, whole=True),
            "lower_need": gaps(exposed, [], 0, 80),
            "lower_need_no_six_gain": gaps(exposed, GROUP.values(), 100, 80),
        },
    }


def calculate(tapes, metric, *, upstream_root=None):
    a, b, c = tapes
    fixed, _ = panel(a, b, metric)
    rated, _ = score(fixed, c, b, c, metric)
    rows = []
    for r in rated:
        base = r.line

        def volumes(t, base=base):
            values = t.origin[base.code]
            return {k: values.get(k, ZERO)[metric] for k in ORIGINS.values()}

        rows.append(
            dict(
                code=base.code.decode(),
                unit=base.unit.decode(),
                high=base.group == "high",
                shock=r.shock,
                loss=r.loss,
                margin=2 * r.other_gain - r.loss,
                target=base.total,
                outside=r.total - r.china,
                a=volumes(a),
                b=volumes(b),
                c=volumes(c),
            )
        )
    output = {u: describe([r for r in rows if r["unit"] == u]) for u in ("NO", "KG")}

    if upstream_root is not None:
        output["triangle"] = compare(upstream_root, rows, tapes)
    return output


def build(root, loader=load):
    windows = [seasonal(loader(root, f"20{y}04"), loader(root, f"20{y}07")) for y in (23, 24, 25)]
    verify(*windows[:2], inputs(root))
    out = {"summer": calculate(windows, 0), "consumption": calculate(windows, 1)}
    del windows
    out["annual"] = calculate(
        [loader(root, f"20{y}12") for y in (23, 24, 25)], 0, upstream_root=root
    )
    return out


def check(result):
    tri = result["annual"]["triangle"]
    for g in tri["groups"].values():
        if not (
            0 < g["both_years"] <= g["counted"] <= g["products"] <= g["lines"]
            and g["also_rose"] <= g["both_years"]
            and 0 <= g["still_half"] <= g["counted_lines"] <= g["lines"]
            and 0 <= g["below_half"] <= g["below_all"] <= g["counted"]
        ):
            raise ValueError("Missing or inconsistent upstream coverage")
    if tri["groups"]["all"]["lines"] != result["annual"]["NO"]["origins"]["Vietnam"]["pivotal"]:
        raise ValueError("Mismatched pivotal cases")
    for x in tri["examples"].values():
        if x["after"] - x["before"] != x["gain"] or min(x["gain"], x["from_china"]) != x["ceiling"]:
            raise ValueError("Shipment accounting")

    for unit, n, half in [("NO", 1077, 276), ("KG", 919, 283)]:
        s = result["summer"][unit]
        if (s["shock"], s["replaced_half"]) != (n, half):
            raise ValueError("Original sample changed")
    for label in ("summer", "annual", "consumption"):
        for u in ("NO", "KG"):
            r = result[label][u]
            if not 0 < r["replaced_half"] <= r["shock"] < r["high"] <= r["matched"]:
                raise ValueError("Invalid sample")
            if r["other_high"] != r["high"] - r["shock"]:
                raise ValueError("Control coverage")
            for k in (*ORIGINS, "six"):
                z = r["origins"][k]
                if not (
                    0 <= z["pivotal"] <= min(z["gained"], r["replaced_half"])
                    and 0 <= z["gain_half_loss"] <= z["gained"] <= r["shock"]
                    and 0 <= z["prior_gain"] <= r["shock"]
                    and 0 <= z["other_prior_gain"] <= r["other_high"]
                    and 0 <= z["other_gain"] <= r["other_high"]
                ):
                    raise ValueError("Origin counts")
            for key in ["below", "median_gap_pct"]:
                a = {k: v[key] for k, v in r["no_china"].items()}
                if not (
                    0
                    <= a["lower_need"]
                    <= a["as_observed"]
                    <= a["half_six_gain"]
                    <= a["no_six_gain"]
                    <= (r["high"] if key == "below" else 100)
                    and a["as_observed"] <= a["no_vn_gain"] <= a["no_six_gain"]
                    and a["no_vn_gain"] <= a["no_vn"] <= a["no_six"]
                    and a["no_six_gain"] <= a["no_six"] <= (r["high"] if key == "below" else 100)
                    and a["lower_need"] <= a["lower_need_no_six_gain"] <= a["no_six_gain"]
                ):
                    raise ValueError("Shock monotonicity")
    print("Checked two units in three windows or measures, eight countries and eight scenarios")


if __name__ == "__main__":
    data = json.loads(RESULT.read_text())
    check(data)
    if len(sys.argv) > 1:
        root = Path(sys.argv[1])
        with ProcessPoolExecutor(max_workers=3) as pool:
            pending = {
                p: pool.submit(load, root, p)
                for p in (f"20{y}{m}" for m in ("04", "07", "12") for y in (23, 24, 25))
            }
            computed = build(root, lambda _root, p: pending.pop(p).result())
        if pending or computed != data:
            raise ValueError("Trade replay changed")
        print("Rebuilt nine Census files, including the original seasonal comparison")
