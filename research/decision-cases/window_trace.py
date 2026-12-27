"""Match historical product evidence and test the timing of a loss of alternative supply."""

import argparse
import hashlib
import json
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from pathlib import Path

from air_imports import air_tape, by_code, origins

from data.evidence import anchors, html_text, read

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "window-inputs.json"
OUTPUT = HERE / "window-results.json"
SMALL = "8415103040"
MODEL = "AW0822CW1W"
MONTHS = range(1, 11)
PERIODS = ["2407", "2410"] + [f"{y}{m:02d}" for y in (25, 26) for m in MONTHS]
MARKETS = ("china", "thailand", "indonesia", "total")


def census(root, period):
    _, (ytd, mo, consumption, _) = air_tape(root, period)

    def small(tape):
        points = origins(Counter({k: v for k, v in tape.items() if k[0] == SMALL.encode()}))
        return {k: points[k] for k in MARKETS}

    return {
        "ytd": small(ytd),
        "month": small(mo),
        "consumption": small(consumption),
        "all_lines_ytd": {k.decode(): v for k, v in sorted(by_code(ytd).items())},
    }


def un_file(period):
    # The broad queries for these months hit the preview service's row cap.
    if 202508 <= period <= 202510:
        return f"part-{period}-3040.json"
    return f"stat-{period}.json"


def comtrade(doc, period):
    rows = doc["data"]
    if doc["error"] or not 0 < doc["count"] == len(rows) < 500:
        raise ValueError("Missing or truncated UN page")
    scope = {
        "period": period,
        "reporterCode": 842,
        "flowCode": "M",
        "qtyUnitCode": 5,
        "partner2Code": -1,
        "customsCode": "-1",
        "mosCode": "-1",
        "motCode": -1,
        "freqCode": "M",
        "classificationCode": "H6",
        "typeCode": "C",
    }
    # August to October 2025 have several records per partner. Sum the matching lines.
    trade = Counter()
    for r in rows:
        if r["cmdCode"] != SMALL:
            continue
        n = r["qty"]
        if (
            any(r[k] != v for k, v in scope.items())
            or r["partnerCode"] <= 0
            or n is None
            or n < 0
            or n != int(n)
        ):
            raise ValueError("Different scope or unit")
        trade[r["partnerCode"]] += int(n)
    if not trade:
        raise ValueError("Missing small line")
    return {
        "total": trade.total(),
        "china": trade[156],
        "thailand": trade[764],
        "indonesia": trade[360],
    }


def matching(rows, specs):
    """One count per bill per exact model. Do not infer unit counts from mixed loads."""
    bills, orders, hits, bands = set(), set(), [], Counter()
    mentions = Counter()
    window = mixed = 0
    for row in rows:
        date, bill, *fields = row.split()
        if bill in bills or fields[:3] != ["LG", "SOURCING", "INC"] or fields[4] != "kg":
            raise ValueError("Bill repeated or layout changed")
        bills.add(bill)
        models = set(re.findall(r"\bAW[A-Z0-9]{8}\b", row))
        if not models <= specs.keys():
            raise ValueError("Missing capacity check")
        mentions.update(models)
        window += bool(models)
        mixed += len(models) > 1
        for model in models:
            # Use Btu_IT/h. Leave nominal 10,000 units on the boundary for review.
            n = specs[model]["btu_h"]
            bands[
                "boundary" if n == 10000 else "below" if n * 2930711 < 2930 * 10**7 else "above"
            ] += 1
        if MODEL in models:
            order = re.search(r"\bPO\.(\d+)\b", row)
            if not order:
                raise ValueError("Missing purchase order")
            orders.add(order[1])
            hits.append((date, fields[5], len(models)))
    if not hits:
        raise ValueError("No exact bill")
    return {
        "bills": len(bills),
        "window_bills": window,
        "mixed_window_bills": mixed,
        "model_bill_pairs": dict(sorted(mentions.items())),
        "capacity_screen": dict(bands),
        "exact_bills": len(hits),
        "distinct_orders": len(orders),
        "exact_mixed": sum(n > 1 for _, _, n in hits),
        "exact_headings": dict(Counter(h for _, h, _ in hits)),
        "first": min(h[0] for h in hits),
        "last": max(h[0] for h in hits),
    }


def compressors(text, year):
    pairs = re.findall(rf"841430 [^0-9]+ {year} (Thailand|Indonesia) [\d,.]+ ([\d,]+) Item\b", text)
    if len(pairs) != 2 or {k for k, _ in pairs} != {"Thailand", "Indonesia"}:
        raise ValueError("Expected two named item counts")
    return {k.lower(): int(v.replace(",", "")) for k, v in pairs}


def extract(root, inputs):
    for name, record in inputs["documents"].items():
        path = root / name
        with path.open("rb") as stream:
            if (
                path.stat().st_size != record["bytes"]
                or hashlib.file_digest(stream, "sha256").hexdigest() != record["sha256"]
            ):
                raise ValueError(f"Input changed: {name}")
        if "checks" in record:
            anchors(path, record, compact=True)

    def page(name):
        return " ".join(html_text(root / name).split())

    entity = read(root / "gleif.json")["data"]["attributes"]["entity"]
    address = entity["legalAddress"]
    if address["country"] != "TH" or not address["addressLines"][0].startswith("18/16 "):
        raise ValueError("Review factory address lead")
    rows = re.split(r"(?=2022-\d\d-\d\d )", page("snc-bill.html"))[1:]
    matched = matching(rows, inputs["specs"])
    if MODEL in page("snc-ship.html"):
        raise ValueError("Review possible later model link")
    with ProcessPoolExecutor(max_workers=3) as pool:
        tapes = dict(zip(PERIODS, pool.map(census, [root] * len(PERIODS), PERIODS), strict=True))
    return {
        "census": tapes,
        "monthly_un": {
            p: comtrade(read(root / un_file(200000 + int(p))), 200000 + int(p))
            for p in PERIODS
            if not p.startswith("24")
        },
        "china_compressors": {
            str(y): compressors(page(f"wits-THA-{y}-from.html"), y) for y in (2024, 2025)
        },
        "historical_match": matched,
    }


def checks(months):
    """Compare the *same* no-mainland benchmark at every monthly deadline."""
    out = []
    for old, new in months:
        if any(
            min(v.values()) < 0 or sum(v[k] for k in MARKETS[:-1]) > v["total"] for v in (new, old)
        ):
            raise ValueError("Inconsistent origin totals")
        delta = {k: new[k] - old[k] for k in MARKETS}
        margin = delta["total"] - delta["china"]
        pool = new["thailand"] + new["indonesia"]
        if pool <= 0 or margin < 0 or margin >= pool:
            raise ValueError("No interior cumulative loss threshold")
        out.append({"delta": delta, "outside_gain": margin, "exposed_pool": pool})
    if not out or any(
        b["exposed_pool"] < a["exposed_pool"] for a, b in zip(out, out[1:], strict=False)
    ):
        raise ValueError("Missing or decreasing cumulative pool")
    # floor(p * pool) units unavailable through each deadline, all others carried.
    # First failing p is (margin+1)/pool. Compare integers before rounding.
    critical = min(
        range(len(out)), key=lambda i: Fraction(out[i]["outside_gain"] + 1, out[i]["exposed_pool"])
    )
    return {"through_month": out, "first_binding_month": critical + 1}


def reserve(path, loss):
    if not 0 <= loss <= 1:
        raise ValueError("Loss rate outside unit interval")
    # Keep the final loss fixed. Return latest, proportional and earliest stock.
    rows = path["through_month"]
    n = rows[-1]["exposed_pool"]
    k = int(loss * n)
    levels = [0, 0, 0]
    for r in rows:
        i = r["exposed_pool"]
        counts = (max(0, k - (n - i)), int(loss * i), min(i, k))
        levels = [max(a, b - r["outside_gain"]) for a, b in zip(levels, counts, strict=True)]
    return levels


def cumulative(rows):
    running = {k: 0 for k in MARKETS}
    for row in rows:
        running = {k: running[k] + row[k] for k in MARKETS}
        yield running


def results(observations):
    tapes = observations["census"]
    if set(tapes) != set(PERIODS) or set(observations["monthly_un"]) != set(PERIODS[2:]):
        raise ValueError("Missing period")
    for tape in tapes.values():
        if tape["all_lines_ytd"][SMALL] != tape["ytd"]["total"]:
            raise ValueError("Different general totals")

    def series(year, field):
        keys = [f"{year}{m:02d}" for m in MONTHS]
        if field == "monthly_un":
            return cumulative(observations[field][p] for p in keys)
        rows = (tapes[p][field] for p in keys)
        return cumulative(rows) if field == "month" else rows

    analysis = {}
    for source in ("ytd", "month", "consumption", "monthly_un"):
        a = checks(zip(series(25, source), series(26, source), strict=True))
        a["stock_at_6_percent"] = reserve(a, Fraction(6, 100))
        analysis[source] = a
    return {"observed": observations, "deadlines": analysis}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--root", type=Path)
    mode.add_argument("--check", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    inputs = read(INPUTS)
    if args.output and not args.root:
        parser.error("Rebuild from raw inputs before writing")
    observed = extract(args.root, inputs) if args.root else read(OUTPUT)["observed"]
    data = results(observed)
    if args.output:
        args.output.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    elif data != read(OUTPUT):
        raise ValueError("Different window results")
    print(
        f"{len(observed['census'])} Census periods, "
        f"{len(observed['monthly_un'])} UN months, {len(data['deadlines'])} timing comparisons"
    )
    if args.root:
        print(
            f"{len(inputs['documents'])} inputs, "
            f"{sum(len(r.get('checks', [])) for r in inputs['documents'].values())} passages, "
            f"{observed['historical_match']['bills']} bills"
        )


if __name__ == "__main__":
    main()
