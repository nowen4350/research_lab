"""Test which preferences can rationalize a reported outcome, conditional on the menu."""

import argparse
import json
import re
from fractions import Fraction as F
from pathlib import Path

from pypdf import PdfReader
from world_kernel import Context, Kernel, point

from data.evidence import anchors, archived, normalized, read

HERE = Path(__file__).parent
BASE = (0, 0)
# Page numbers count the title page, as in a PDF viewer.
LABELS = {
    (34, 35): ("neither-link", "services-only", "input-output-only", "full"),
    (33, 37): ("neither-deficit", "aggregate-only", "bilateral-only", "full"),
}


def table(page, optimized):
    """Column filters for Tables 4–7. Fail closed on a changed set of rows."""
    flag = r"(yes|no) "
    number = r"(-?\d+\.\d{3})(?!\d)"
    prefix = flag * 2
    if optimized:
        # The third flag is FreeTrade. Keep only No. Skip the unilateral outcome.
        pattern = prefix + r"no \d+\.\d{2} -?\d+\.\d{3} \d+\.\d{2} " + number
        pattern += r" \d+\.\d{2} " + number
    else:
        pattern = prefix + " ".join([number] * 4)
    text = normalized(page.extract_text()).replace("−", "-")
    found = re.findall(pattern, text)
    rows = {}
    for first, second, *values in found:
        ticks = [F(v) * 1000 for v in values]
        if not all(v.denominator == 1 for v in ticks):
            raise ValueError(values)
        rows[2 * (first == "yes") + (second == "yes")] = list(map(int, ticks))
    if len(found) != 4 or len(rows) != 4:
        raise ValueError(f"Unexpected rows on PDF page {page.page_number + 1}")
    return rows


def rebuild(root):
    ledger = read(HERE / "tariff-inputs.json")
    if len(ledger["documents"]) != 4:
        raise ValueError("Source set changed")
    for name, record in ledger["documents"].items():
        path = archived(root / ledger["version"], Path(name).stem, record)
        anchors(path, record)
    pdf = PdfReader(root / ledger["version"] / "paper.pdf")
    data = {}
    for (opt, hist), labels in LABELS.items():
        nash = table(pdf.pages[opt - 1], True)
        paths = table(pdf.pages[hist - 1], False)
        for i, key in enumerate(labels):
            values = {"alone": paths[i][:2], "both": paths[i][2:], "nash": nash[i]}
            if values != data.setdefault(key, values):
                raise ValueError("Repeated full specification disagrees")
    return data


def reply(row, attempt, success):
    """US has acted. Only an implemented response reaches the bilateral row."""
    if not 0 <= attempt <= 1 or not 0 <= success <= 1:
        raise ValueError("Probabilities must be in [0,1]")
    model = Kernel(
        observe=lambda c: point(c.state),
        policy=lambda agent, signal: {"answer": attempt, None: 1 - attempt},
        execute=lambda c, intent: {intent: success, None: 1 - success},
        transition=lambda c, action: point(tuple(row["both" if action else "alone"])),
        report=lambda c, action, after: point(after),
    )
    events = list(model.events({Context("US increase", None, "China"): 1}))
    return tuple(sum(p * e.after[i] for e, p in events) for i in range(2))


def sequential(row, weight, success, cost=0):
    """US moves first. China attempts only for a strict net gain. US ties go to action.

    Return the US move and the contingent reply, including off-path intentions.
    The response cost is paid by the Chinese decision maker per attempt. It is
    outside the printed national welfare figures on which the US score is based.
    """
    if weight < 0 or cost < 0:
        raise ValueError("Negative weight or cost")
    attempt = int(success * (row["both"][1] - row["alone"][1]) > cost)
    x, y = reply(row, attempt, success)
    return x - weight * y >= 0, bool(attempt)


def weights(chosen, alternatives):
    """All w >= 0 giving a weak best response under own - w * other.

    Return a closed interval, with no upper endpoint for an unbounded set.
    None for the entire result denotes infeasibility.
    """
    if not alternatives:
        raise ValueError("No comparison")
    x, y = chosen
    lo, hi = F(0), None
    for a, b in alternatives:
        # w*(b-y) >= a-x
        if b == y:
            if a > x:
                return None
            continue
        cut = F(a - x, b - y)
        if b > y:
            lo = max(lo, cut)
        else:
            hi = cut if hi is None else min(hi, cut)
    return None if hi is not None and hi < lo else (lo, hi)


def check(data):
    if set(data) != {key for labels in LABELS.values() for key in labels}:
        raise ValueError("Incomplete matched specifications")
    for key, row in data.items():
        x, y = row["both"]
        a, b = row["nash"]
        # Hypotheses of Studies.TariffChoice.reply_mix and .printed.
        if max(x, row["alone"][0]) + F(1, 2) >= 0:
            raise ValueError("Welfare sign changed")
        if not (20 * x + 11 < 2 * a and 2 * b + 11 <= 20 * y):
            raise ValueError(f"Missing rounding certificate for {key}")
        answers = [reply(row, p, 1) for p in (0, 1)]
        if answers != [tuple(row["alone"]), tuple(row["both"])]:
            raise ValueError("US contingent outcomes disagree")
        if weights(answers[1], [BASE, row["nash"]]) is not None:
            raise ValueError("Unexpected supporting weight")
    row = data["full"]
    print("Seven paired specifications. All seven pass the rounding tests.")
    for attempt, success in [(0, 1), (F(1, 2), 1), (1, 1)]:
        chosen = reply(row, attempt, success)
        print(f"Reply {attempt}: minimum weight vs baseline = {weights(chosen, [BASE])[0]}")
    for p in (0, F(3, 7), 1):
        print(
            f"US action, contingent attempt at weight 2/5 and success {p}:",
            sequential(row, F(2, 5), p),
        )
    print("With both alternative outcomes attainable, no nonnegative weight fits a full reply.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path)
    cli.add_argument("--write", type=Path)
    args = cli.parse_args()
    if args.write and not args.root:
        cli.error("Regeneration needs archived inputs")
    saved = HERE / "tariff-results.json"
    results = rebuild(args.root) if args.root else read(saved)
    check(results)
    if args.write:
        args.write.write_text(json.dumps(results, indent=2) + "\n")
    elif args.root and results != read(saved):
        raise ValueError("Raw and saved outcomes differ")
