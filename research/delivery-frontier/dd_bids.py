"""Reconcile two transformer bid calendars. All money is integer cents."""

import argparse
import re
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
try:
    from data.evidence import anchors, archived, read
finally:
    sys.path.pop(0)

BIDDERS = ("Flanders", "WESCO", "WEG", "JST", "UTB")
FILES = {
    "form",
    "terms",
    "revision",
    "quotes",
    "staff",
    "referral",
    "council",
    "second",
    "rejection",
    "qualification",
    "opening",
    "decision",
}
PRICE = r"([\d,]+\.\d\d)"
LINE = re.compile(PRICE + r"\$ (\d+) " + PRICE + r"\$ (\d+)(?:-(\d+))? (weeks|days)")
LARGE = (650, 10_000)


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def cents(s):
    require(re.fullmatch(PRICE, s), s)
    return int(s.replace(",", "").replace(".", ""))


def page(pdf, n):
    return " ".join(pdf.pages[n - 1].extract_text().split())


def specifications(form):
    """Read only the quantity-bearing order form. Catalog options differ."""
    sections = " ".join(page(form, n) for n in (17, 18))
    spec = re.findall(
        r"1-295-(\d+) 3-PH PAD (\d+) [\d./]+(?: x [\d./]+)? \d+/\d+ \d+/\d+ \d{5} (\d+)", sections
    )
    require(len(spec) == len({s for s, _, _ in spec}) == 13, "stock codes")
    return [(s, int(r), int(n)) for s, r, n in spec]


def compare(tab, form):
    """Join a horizontal page break between quantity and extension on six lines."""
    specs = specifications(form)
    first = page(tab, 1)
    names = re.findall(
        r"\*?(?:Flanders Electric|WESCO Distribution|WEG Transformers USA|"
        r"JST Power Equipment|UTB Transformers)\*?",
        first,
    )
    require(tuple(x.strip("*").split()[0] for x in names) == BIDDERS, "supplier order")
    unavailable = [k for k, x in zip(BIDDERS, names, strict=True) if x.startswith("*")]
    require(unavailable == ["Flanders", "UTB"] and "could not honor" in first, "footnote")
    require("JST Power Equipment (Yangzhou, China)" in page(tab, 9), "plant field")
    codes, rows = [], [""] * len(names)
    for n in range(2, 9):
        p = tab.pages[n - 1].extract_text()
        codes.extend(re.findall(r"Stock Code 1-\s*295-(\d+)", p))
        lines = p.split("Price QTY")[-1]
        if n == 8:
            lines = lines.removeprefix(" Total Price Lead Time")
        if n == 2:
            # Continuation of single-phase stock 630. Only JST bid.
            lines = re.sub(
                r"583,800\.00\$\s+28-30 weeks\s+after approval\s+196 days|-\$\s+No Bid", "", lines
            )
            lines = lines.split("Subsequently")[0]
        cells = [" ".join(x.split()) for x in lines.strip().splitlines() if x.strip()]
        rows = [a + " " + b for a, b in zip(rows, cells, strict=True)]
    require(codes == [s for s, _, _ in specs], "order form and quote order differ")
    totals = re.findall(r"\$" + PRICE + r" 3-PH PAD", page(tab, 9))
    return {
        name: offers(row.strip(), specs, cents(total))
        for name, row, total in zip(BIDDERS, rows, totals, strict=True)
    }


def offers(row, specs, total):
    parsed = LINE.findall(row)
    require(not LINE.sub("", row).strip(), "incomplete quote")
    errors = []
    groups = defaultdict(lambda: dict(lines=0, units=0, kva=0, cents=0))
    for (rate, quantity, amount, low, high, unit), (stock, rating, number) in zip(
        parsed, specs, strict=True
    ):
        require(int(quantity) == number and number > 0 and rating > 0, stock)
        if delta := cents(rate) * number - cents(amount):
            errors.append((stock, delta))
        scale = 7 if unit == "weeks" else 1
        group = groups[int(low) * scale, int(high or low) * scale, LARGE[0] < rating <= LARGE[1]]
        group["lines"] += 1
        group["units"] += number
        group["kva"] += number * rating
        group["cents"] += cents(amount)
    require(sum(g["cents"] for g in groups.values()) == total, "extensions do not add up")
    # Use published extensions throughout. Audit inconsistent unit prices separately.
    return dict(
        total=total,
        extension_errors=len(errors),
        extension_delta=sum(x[1] for x in errors),
        cells=[dict(start=s, end=t, large=b, **g) for (s, t, b), g in sorted(groups.items())],
    )


def jacksonville(opening, decision, qualification):
    """Use the specific item, not percentages printed for adjacent comparisons."""
    text = page(decision, 3)
    choice = re.search(
        r"Van Tran Transformers - \$"
        + PRICE
        + r" .*?Lead Time (\d+) -(\d+) weeks Wesco Distribution, Inc. - \$"
        + PRICE
        + r" .*?Lead Time (\d+) weeks",
        text,
    )
    low, start, end, other, weeks = choice.groups()
    n, rating = map(
        int, re.search(r"TRAPF006 QUANTITY: (\d+) TRANSFORMER, (\d+)KVA", text).groups()
    )
    opened = re.findall(r"\$" + PRICE, page(opening, 2))
    require(len(opened) == 2 and cents(opened[0]) == cents(other), "opening total")
    require("Item 7 is deferred" in page(decision, 5) and "8-10 are approved" in text, "award")
    require("September 15, 2025" in page(qualification, 3), "appendix")
    return dict(
        units=n,
        kva_each=rating,
        opening_cents=cents(opened[1]),
        selected_cents=cents(low),
        alternative_cents=cents(other),
        selected_weeks=[int(start), int(end)],
        alternative_weeks=int(weeks),
    )


def audit(files, root):
    require(set(files) == FILES, "incomplete archive")
    for key, record in files.items():
        anchors(archived(root, key, record), record)

    def pdf(k):
        return PdfReader(root / f"{k}.pdf")

    bids = compare(pdf("quotes"), pdf("form"))
    staff = page(pdf("staff"), 25)
    for row in bids.values():
        require(f"${row['total'] / 100:,.2f}" in staff, "staff total")
    jax = jacksonville(pdf("opening"), pdf("decision"), pdf("qualification"))
    return {"PWC2223024": bids, "1411934848": jax}


def quantity(cells):
    return [sum(g[k] for g in cells) for k in ("lines", "units", "kva")]


def bounded(cells, days):
    """Endpoints for modelled eligible quantities at an inclusive deadline."""
    return {k: quantity([g for g in cells if g[k] <= days]) for k in ("start", "end")}


def check_bids(bids, days):
    fast, slow = bids["JST"], bids["WEG"]
    require(set(bids) == set(BIDDERS), "missing responses")
    for k, row in bids.items():
        cells = row["cells"]
        require(
            quantity(cells) == [13, 42, 19800]
            and quantity([g for g in cells if g["large"]]) == [5, 10, 13000],
            "rating coverage",
        )
        require(
            all(
                0 < g["start"] <= g["end"]
                and 0 < g["lines"] <= g["units"] <= g["kva"]
                and g["cents"] > 0
                for g in cells
            ),
            "invalid cell",
        )
        require(row["total"] == sum(g["cents"] for g in cells), "extensions")
        require(
            (row["extension_errors"], row["extension_delta"])
            == ((1, 120) if k == "Flanders" else (0, 0)),
            "price audit",
        )

    def cost(row, large):
        return sum(g["cents"] for g in row["cells"] if g["large"] == large)

    gap = [cost(fast, b) - cost(slow, b) for b in (False, True)]
    require(gap == [18_709_800, -17_912_200] and sum(gap) == 797_600, "price reversal")
    require((fast["total"], slow["total"]) == (173_171_000, 172_373_400), "comparison totals")
    require(bounded(bids["UTB"]["cells"], 23 * 7)["end"] == [11, 38, 15300], "UTB summary")
    require(bounded(slow["cells"], 87 * 7)["end"] == [6, 12, 14000], "WEG first group")
    windows = {
        k: [max(g[e] for g in v["cells"]) for e in ("start", "end")] for k, v in bids.items()
    }
    require(
        windows
        == {
            "WEG": [644, 658],
            "JST": [196, 196],
            "WESCO": [329, 329],
            "UTB": [245, 245],
            "Flanders": [343, 343],
        },
        "last line",
    )
    return {
        k: [days - j for j in window]
        for k, window in windows.items()
        if k not in ("UTB", "Flanders")
    }


def dates(jax):
    lo, hi = jax["selected_weeks"]
    require(
        (jax["units"], jax["kva_each"]) == (2, 3750)
        and (lo, hi, jax["alternative_weeks"]) == (32, 34, 68),
        "JEA scope",
    )
    require(
        jax["units"] * jax["opening_cents"] == jax["selected_cents"] == 36_060_000
        and jax["alternative_cents"] == 52_979_744,
        "unit versus pair",
    )
    projected = date(2025, 4, 3)
    required = date(2025, 9, 15)
    stated_end = date(2025, 11, 21)
    latest = required - timedelta(weeks=lo)
    require(latest == date(2025, 2, 3) < date(2025, 3, 11), "appendix and opening")
    return [
        (projected + timedelta(weeks=t) - limit).days
        for limit in (required, stated_end)
        for t in (lo, hi)
    ]


def verify(data):
    days = (date(2023, 12, 31) - date(2023, 2, 13)).days
    require((date(2023, 12, 31) - timedelta(days=196)) == date(2023, 6, 18), "latest start")
    gaps = check_bids(data["PWC2223024"], days)
    require(gaps == {"WEG": [-323, -337], "JST": [125, 125], "WESCO": [-8, -8]}, "year end")
    require(dates(data["1411934848"]) == [59, 73, -8, 6], "JEA calendar")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", type=Path)
    args = cli.parse_args()
    files = read(HERE / "bids-files.json")
    data = read(HERE / "bids.json")
    require(set(files) == FILES, "document scope")
    verify(data)
    print("PWC · 5 bids × 13 lines, 42 units, 19,800 kVA. JEA · 2 bids for two 3,750 kVA units.")
    if args.check:
        require(audit(files, args.check) == data, "aggregates differ")
        print(
            f"{len(files)} PDFs, {sum(len(m['checks']) for m in files.values())} markers. "
            "Reconciled 64 of 65 extensions and all 5 lot totals."
        )


if __name__ == "__main__":
    main()
