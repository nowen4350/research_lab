"""Public observation dates and a separate game of accepting a supplier."""

import argparse
import hashlib
import json
import re
from datetime import UTC, date, datetime
from fractions import Fraction as F
from pathlib import Path
from statistics import median

from data.evidence import anchors, html_text, normalized, read

HERE = Path(__file__).resolve().parent


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def chart(text):
    # Read, never execute, the public data literal. Use UTC even for early dates.
    block = text.split("_Flourish_data = ", 1)[1].split("]}", 1)[0]
    rows = re.findall(r'"color":"(First [^"]+)".{0,290}?"x":new Date\((\d+)\),"y":"([^"]+)"', block)
    kinds = (
        "First battlefield appearance",
        "First Chinese analysis",
        "First PLA training or hardware evidence",
    )
    panels = {}
    require(len(rows) == 15, "Expected fifteen plotted dates")
    for kind, v, key in rows:
        obs = panels.setdefault(key, {})
        require(kind in kinds and kind not in obs, "Unique milestones")
        obs[kind] = datetime.fromtimestamp(int(v) // 1000, UTC).date().isoformat()
    require(
        len(panels) == 5 and all(len(x) == 3 for x in panels.values()), "Five complete observations"
    )
    return [[p[k] for k in kinds] for p in panels.values()]


def verify(root, ledger):
    folder = root / ledger["directory"]
    for name, entry in ledger["documents"].items():
        path = folder / name
        require(hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256"], name)
        if "checks" in entry:
            anchors(path, entry, compact=True)
            d = date.fromisoformat(entry["date"])
            marker = f"published: {d.day} {d:%B %Y}"
            require(normalized(marker) in normalized(html_text(path)), name)
    return chart((folder / "figure.html").read_text())


def stats(days):
    return dict(
        total=sum(days),
        mean=sum(days) / len(days),
        median=median(days),
        leave_one_out=[(sum(days) - v) / (len(days) - 1) for v in days],
    )


def delays(rows):
    a, b, c = zip(*[[date.fromisoformat(v) for v in row] for row in rows], strict=True)
    require(
        len(rows) == 5 and all(x <= y <= z for x, y, z in zip(a, b, c, strict=True)),
        "Milestone order",
    )

    def delta(first, last):
        return [(v - u).days for u, v in zip(first, last, strict=True)]

    to_print = delta(a, b)
    to_visible = delta(a, c)
    return dict(
        to_print=to_print,
        to_visible=to_visible,
        after_print=delta(b, c),
        publication=stats(to_print),
        visibility=stats(to_visible),
        longest_share=max(to_print) / sum(to_print),
        four_months_or_less=sum(x <= 120 for x in to_print),
    )


def contract(prior, price_factor, false_pass, test_cost):
    """Committed buyer, supplier knows own capability. In exact currency units."""
    require(
        0 <= prior <= 1 and 0 <= false_pass <= 1 and min(price_factor, test_cost) >= 0, "Inputs"
    )
    capable = 2 * price_factor < 6
    weak = 6 * false_pass > 7 * price_factor
    applicant_share = prior * capable + (1 - prior) * weak
    net = 6 * prior * capable - 8 * (1 - prior) * weak * false_pass - test_cost * applicant_share
    return net, capable, weak


def best(price_factor, false_pass, prior=F(2, 5)):
    values = {
        "decline": F(0),
        "demo": contract(prior, price_factor, 1, 0)[0],
        "test": contract(prior, price_factor, false_pass, 1)[0],
    }
    return dict(best=max(values, key=values.get), payoffs={k: str(v) for k, v in values.items()})


def report(rows, ledger):
    d = delays(rows)
    dates = {
        k: date.fromisoformat(v["date"]) for k, v in ledger["documents"].items() if "date" in v
    }
    return dict(
        rows=rows,
        **d,
        uk_statement_gaps={
            k: (dates[k] - dates["deal.html"]).days
            for k in ("trial.html", "promise.html", "open.html", "ukaccord.html")
        },
        screening=[best(1, 0), best(F(1, 10), 0), best(F(1, 10), F(1, 5)), best(F(1, 10), F(2, 5))],
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path)
    cli.add_argument("--save", action="store_true")
    a = cli.parse_args()
    ledger = read(HERE / "spillover-files.json")
    dest = HERE / "spillover.json"
    out = report(verify(a.root, ledger) if a.root else read(dest)["rows"], ledger)
    if a.save:
        require(a.root, "Need the dated records")
        dest.write_text(json.dumps(out, indent=2) + "\n")
    else:
        require(out == read(dest), "Rebuild changed")
    print(out["publication"], out["visibility"], out["uk_statement_gaps"], out["screening"])
    if a.root:
        print("Nine archived inputs, fifteen dates from one figure and seven UK statements")


if __name__ == "__main__":
    main()
