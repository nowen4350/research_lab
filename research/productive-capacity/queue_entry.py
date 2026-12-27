"""Office work and entry. Separate CAISO score arithmetic from the hypothetical contest."""

import argparse
import hashlib
import json
from collections import Counter
from decimal import Decimal
from fractions import Fraction as Q
from itertools import groupby
from pathlib import Path

INPUTS = Path(__file__).with_suffix(".json")


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def capped_range(failed, passed, capped, *, low_fail=3, low_pass=3):
    """Count only eligible bins. The second pass chart omits the empty 10–15 bin."""
    a, b = sum(failed[low_fail:]), sum(passed[low_pass:])
    check(len(failed) >= low_fail > 0 and len(passed) >= low_pass > 0, "Missing lower bins")
    check(min(*failed, *passed, capped) >= 0 and capped <= a + b, "Impossible margins")
    return max(0, capped - b), min(a, capped)


def counts(base, limit, cost, value, slots):
    """Number entering with deterministic participation on a tie."""
    check(min(base, limit, value, slots) >= 0 and cost > 0, "Invalid contest")
    return min(limit, max(0, slots * value // cost - base)) if value >= cost else 0


def finished(base, extra, slots, incumbent=Q(4, 5), new=Q(1, 10)):
    """Uniform admission and no throughput ceiling after admission."""
    check(min(base, extra, slots) >= 0, "Negative applicants or places")
    check(0 <= incumbent <= 1 and 0 <= new <= 1, "Invalid completion rates")
    total = base + extra
    if total == 0:
        return Q(0)
    return min(Q(1), Q(slots, total)) * (base * incumbent + extra * new)


def capacity(share):
    """100 full reviews initially. The exposed fraction uses 1/1000 of its former time."""
    check(0 <= share <= 1, "Invalid share")
    return 100 // (1 - Q(999, 1000) * Q(share))


def priority(base, limit, cost, value, slots, incumbent=Q(4, 5), new=Q(1, 10)):
    """Admit committed incumbents first. Additional projects compete for what remains."""
    n = counts(0, limit, cost, value, max(slots - base, 0))
    return n, min(slots, base) * incumbent + min(n, max(slots - base, 0)) * new


def run():
    for value in [1000, 125, 100]:
        n = counts(100, 10000, 101, value, 200)
        print("Private value", value, n, "finished", float(finished(100, n, 200)))
    print("Priority", priority(100, 10000, 101, 1000, 200))
    print("Minimum marginal success for recovery", (Q(80, 200) * 1980 - 80) / 1880)
    for cost, slots in [(1100, 100), (101, 100), (101, 200), (101, 729), (101, 730)]:
        n = counts(100, 10000, cost, 1000, slots)
        print(cost, slots, n, round(float(finished(100, n, slots)), 4))
    threshold = next(
        k for k in range(100, 1001) if finished(100, counts(100, 10000, 101, 1000, k), k) >= 80
    )
    print("First recovery", threshold, "share", float(Q(threshold - 100, threshold) * Q(1000, 999)))
    for u in [0, 50, 80, 90, 95, 99, 100]:
        slots = capacity(Q(u, 100))
        n = counts(100, 10000, 101, 1000, slots)
        print(
            "Review share %",
            u,
            "slots",
            slots,
            "entrants",
            n,
            "finished",
            float(finished(100, n, slots)),
        )


def check_scores(data):
    for key, figure in data["figures"].items():
        a, b = figure["failed"], figure["passed"]
        check(sum(a) + sum(b) == figure["count"], key)
        f, p = figure["failed_low_bins"], figure["passed_low_bins"]
        check(data[key][:2] == [sum(a[f:]), sum(b[p:])], "Changed score bands")
        lo, hi = capped_range(a, b, data[key][2], low_fail=f, low_pass=p)
        print(key, "failed", sum(a), "at cap", lo, hi, "below cap", sum(a) - hi, sum(a) - lo)


def bars(page, figure):
    """Re-read indexed color bars. The fixed PDF has a one-pixel outline."""
    obj = page["/Resources"]["/XObject"]["/Im0"]
    palette = obj["/ColorSpace"][3].get_object().get_data()
    pixels, width = obj.get_data(), obj["/Width"]
    check(len(pixels) == width * obj["/Height"], "Pixel layout")
    for series, rgb in (("failed", "ff99ff"), ("passed", "5b9bd5")):
        color = next(i for i in range(len(palette) // 3) if palette[3 * i : 3 * i + 3].hex() == rgb)
        heights = (pixels[x::width].count(color) for x in range(width))
        decoded = [
            round((h + 1) * figure["axis_max"] / figure["axis_pixels"])
            for h, _ in groupby(heights)
            if h
        ]
        check(decoded == figure[series], f"Chart mismatch {series} {decoded}")


def history(workbook, sheets):
    """Read the December 2026 CAISO snapshot, counting positions, not unique developers."""
    import openpyxl

    book = openpyxl.load_workbook(workbook, read_only=True, data_only=True)
    check(book.sheetnames == sheets, "Sheets changed")
    groups = {"C08", "C09", "C10"}
    totals, downstream = Counter(), Counter()
    ids = set()
    mw = Counter()
    for sheet, status, study in zip(
        book, ("ACTIVE", "COMPLETED", "WITHDRAWN"), (29, 28, 26), strict=True
    ):
        rows = iter(sheet.values)
        check("Report Run Date: 12/27/2026" in next(rows), "Vintage")
        next(rows)
        next(rows)
        header = [str(cell).replace("\n", " ") for cell in next(rows)]
        shift = int(status == "WITHDRAWN")
        check(
            header[5 + shift] == "Study Process" and header[15 + shift] == "Net MWs to Grid", status
        )
        check(
            header[study].startswith("System Impact")
            and header[study + 1].startswith("Facilities"),
            status,
        )
        if status == "COMPLETED":
            check(header[26] == "Actual On-line Date", status)
        for row in rows:
            if not row[4]:
                continue
            totals[status] += 1
            check(row[4] == status, status)
            if row[5 + shift] not in groups:
                continue
            check(row[1] is not None and str(row[1]) not in ids, "Duplicate or empty position")
            ids.add(str(row[1]))
            check(2015 <= row[3].year <= 2017, "Outside expected years")
            downstream[status] += 1
            if row[study : study + 2] == ("Complete", "Complete"):
                downstream[status + "_both"] += 1
            mw[status] += Decimal(str(row[15 + shift]))
            if status == "COMPLETED":
                if row[26] is None:
                    downstream["undated"] += 1
                else:
                    check(row[26] >= row[3], "Invalid operating date")
                    for years in (5, 8):
                        if row[26].date() <= row[3].date().replace(year=row[3].year + years):
                            downstream[f"by{years}"] += 1
                            mw[f"by{years}"] += Decimal(str(row[15]))
    book.close()
    return {
        "all_rows": dict(totals),
        "clusters": dict(downstream),
        "net_mw": {k: str(v) for k, v in mw.items()},
    }


def verify(root, data):
    from pypdf import PdfReader

    base = root / data["directory"]
    for name, row in data["documents"].items():
        path = base / name
        check(
            path.stat().st_size == row["bytes"]
            and hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"],
            name,
        )
    rule = (base / "ndrc.html").read_text(encoding="utf-8")
    for item in data["documents"]["ndrc.html"]["checks"]:
        check(item in rule, item)
    doc = PdfReader(base / "intake.pdf")
    for i, phrase in data["documents"]["intake.pdf"]["checks"]:
        text = " ".join(doc.pages[i - 1].extract_text().split())
        check(phrase in text, phrase)
    for key, figure in data["figures"].items():
        bars(doc.pages[figure["page"] - 1], figure)
        check(
            f"{data[key][2]} projects received the maximum"
            in " ".join(doc.pages[{"full": 8, "energy": 14}[key]].extract_text().split()),
            key,
        )
    rows = history(base / "caiso.xlsx", data["documents"]["caiso.xlsx"]["sheets"])
    check(rows == data["history"], f"Changed cohort {rows}")
    print("Verified 3 digests, 19 passages, both chart pairs and all queue rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    args = parser.parse_args()
    data = json.loads(INPUTS.read_text())
    check_scores(data)
    print(data["history"])
    run()
    if args.root:
        verify(args.root, data)
