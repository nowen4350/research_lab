"""Offline calendar and import comparisons. Legal coding is human reviewed."""

import argparse
import hashlib
import json
import re
from datetime import date, datetime
from html import unescape
from pathlib import Path

import articles

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CUTOFF = date(2026, 12, 27)


def read(path):
    return json.loads(path.read_bytes())


def require(ok, label):
    if not ok:
        raise ValueError(label)


def day(value):
    return datetime.fromisoformat(value).date()


def calendar(data, docs):
    pairs = data["pairs"]
    require(set(pairs) == {"tariffs", "ports", "controls"}, "pairs")
    require(day(data["cutoff"]) == CUTOFF, "cutoff")
    other, extension = data["comparison"], data["extension"]
    seen = {*other["sources"], extension["source"]}
    require(extension["announced"] == docs[extension["source"]]["dated"], "announcement")
    require(
        day(extension["announced"]) <= CUTOFF < day(extension["from"]) < day(extension["to"])
        and extension["instrument_specific_implementation"] is None,
        "future implementation",
    )
    spans, matched = {}, []
    for name, pair in pairs.items():
        require(pair["agreement"], "agreement")
        seen.update(pair["agreement"])
        for side in ("US", "CN"):
            row = pair[side]
            start, stop = day(row["start"]), day(row["relief"])
            announced = row["announced"]
            seen.update([announced, row.get("rule", announced), *row["orders"], *row["follow_up"]])
            require(
                row["orders"]
                and row["follow_up"]
                and day(docs[announced]["dated"]) <= start < stop <= CUTOFF,
                name,
            )
            require(all(start < day(docs[k]["dated"]) <= stop for k in pair["agreement"]), name)
            require(all(stop < day(docs[k]["dated"]) for k in row["follow_up"]), "follow-up")
            field = "matched_dispositions" if name == "controls" else "payment"
            require(row[field] is None, "unsupported outcome")
            spans[f"{name}-{side}"] = (stop - start).days
            if name == "tariffs":
                peak, left, stay = (
                    row["peak_percent"],
                    row["remaining_percent"],
                    row["suspended_points"],
                )
                require((peak, left, stay) == (125, 10, 24), "tariff layers")
                require(stop < day(row["last_instruction"]) <= CUTOFF, "follow-up")
        us, cn = (datetime.fromisoformat(pair[s]["relief"]) for s in ("US", "CN"))
        if us.tzinfo and cn.tzinfo and us == cn:
            matched.append(name)

    payer = pairs["ports"]["payer"]
    seen.add(payer["source"])
    require(
        payer["as_of"] == docs[payer["source"]]["dated"]
        and day(pairs["ports"]["US"]["start"])
        <= day(payer["as_of"])
        < day(pairs["ports"]["US"]["relief"])
        and payer["reported_usd"] == 6_400_000
        and payer["collector_split"] is payer["refunded_usd"] is None,
        "payment",
    )
    cn = pairs["controls"]["CN"]
    require(
        cn["suspended_notices_2025"] == [55, 56, 57, 58, 61, 62]
        and other["notice"] == 18
        and other["us_customer_receipt"] is None
        and other["rescission_in_stays"] is False,
        "notice coverage",
    )
    require(
        day(other["start"])
        < day(cn["relief"])
        < day(other["general_approvals_reported_by"])
        < day(other["catalogue_effective"])
        <= CUTOFF,
        "catalogue",
    )
    require(set(cn["deferred"]) == {"I(1)", "I(2)"}, "clauses")
    leads = []
    for key in ("relief", "page_date"):
        leads.append([(day(v) - day(cn[key])).days for v in cn["deferred"].values()])
    require(leads == [[24, 24], [23, 23]], "preemption")
    require(set(matched) == {"tariffs", "ports"}, "simultaneous")
    require(seen == {k for k in docs if not k.endswith(".json")}, "evidence coverage")
    return spans, matched, leads


def windows(rows):
    """Treat missing counts as unknown. Sum first, then take ratios."""

    def total(year, months):
        keys = [f"{year + (m > 12)}{(m - 1) % 12 + 1:02}" for m in months]
        values = [rows[k] for k in keys]
        require(
            all(type(a) is int and type(b) is int and 0 <= a <= b for a, b in values),
            f"missing or invalid {keys}",
        )
        return [sum(a for a, _ in values), sum(b - a for a, b in values)]

    result = {}
    for y in (2023, 2024, 2025):
        result[y] = [total(y, m) for m in ((9, 10), (12, 13), (13, 14))]
    result[2026] = [total(2026, (9, 10))]
    require(all(rows[m] == [None, None] for m in ("202607", "202608")), "unreported months")
    require(len(rows) == 19, "month coverage")
    return result


def manifest(data, docs):
    require(len(docs) == 57, "manifest coverage")
    require(
        {k for k in docs if k.endswith(".json")} == {f"art{m}.json" for m in data["imports"]},
        "monthly inputs",
    )
    require(sum("archive" in r for r in docs.values()) == 24, "archive coverage")
    require(sum(len(r.get("checks", [])) for r in docs.values()) == 95, "passage coverage")
    originals = {
        study: read(ROOT / "research" / study / "files.json")["documents"]
        for study in ("leverage", "trade-stop")
    }
    for k, r in docs.items():
        require(
            Path(k).name == k
            and r["url"].startswith("https://")
            and r["bytes"] > 0
            and re.fullmatch("[0-9a-f]{64}", r["sha256"]),
            k,
        )
        if "archive" in r:
            study = r["archive"].split("/")[0]
            require(study in {"trade-stop", "leverage"} and r["archive"] == f"{study}/v1/{k}", k)
            old = originals[study][k]
            require(all(r[field] == old[field] for field in ("sha256", "url", "bytes")), k)
        require(day(r["retrieved"]) <= CUTOFF, k)
        if k.endswith(".json"):
            require(k[3:9] in data["imports"] and r["url"] == articles.SERIES.format(k[3:9]), k)
        else:
            require(r["checks"] and r["locator"] and day(r["dated"]) <= day(r["retrieved"]), k)


def check_file(path, name, record, rows):
    require(
        path.stat().st_size == record["bytes"]
        and hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"],
        name,
    )
    if name.endswith(".json"):
        key = name[3:9]
        require(list(articles.counts(read(path), key)) == rows[key], name)
        return
    if name.endswith(".pdf"):
        from pypdf import PdfReader

        reader = PdfReader(path)
        pages = {}
        for probe in record["checks"]:
            number, phrase = probe.split(":", 1)
            if number not in pages:
                text = reader.pages[int(number) - 1].extract_text()
                pages[number] = "".join(text.split())
            require("".join(phrase.split()) in pages[number], f"{name}: {probe}")
    else:
        raw = path.read_text(encoding="utf8")
        text = " ".join(unescape(re.sub("<[^>]*>", " ", raw)).split())
        for probe in record["checks"]:
            require(probe in text or probe in raw, f"{name}: {probe}")


def offset(prior, current):
    """How much of the year-on-year decline could all other net growth replace?"""
    loss, gain = prior[0] - current[0], current[1] - prior[1]
    return loss, gain, round(100 * max(0, gain) / loss, 2) if loss > 0 else None


def check(data, docs):
    manifest(data, docs)
    spans, matched, leads = calendar(data, docs)
    totals = windows(data["imports"])
    print(f"Local date differences {spans}, same instant {matched}, prevented by days {leads}")
    print("Sep-Oct / Dec-Jan / Jan-Feb [China, other] and year-on-year percent changes")
    for y, counts in totals.items():
        changes = (
            [
                [round(100 * (a / b - 1), 2) for a, b in zip(p, q, strict=True)]
                for p, q in zip(counts, totals[y - 1], strict=False)
            ]
            if y > 2023
            else []
        )
        print(y, counts, changes)
    print("China sequential %", round(100 * (totals[2025][1][0] / totals[2025][0][0] - 1), 2))
    for y, i in [(2025, 1), (2025, 2), (2026, 0)]:
        print(y, i, "China loss, other gain, offset %", offset(totals[y - 1][i], totals[y][i]))
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, help="private policy-reversal/v1 directory")
    parser.add_argument("--archive", type=Path, help="existing release sha256 directory")
    args = parser.parse_args()
    if bool(args.data) != bool(args.archive):
        parser.error("supply both private roots or neither")
    data = read(HERE / "truces.json")
    docs = read(HERE / "truces-files.json")["documents"]
    check(data, docs)
    print(f"{len(docs)} records, 3 pairs, 1 comparison, 17 usable months of 19")
    if args.data:
        for k, r in docs.items():
            path = args.archive / r["sha256"] if "archive" in r else args.data / k
            check_file(path, k, r, data["imports"])
        probes = sum(len(r.get("checks", [])) for r in docs.values())
        print(f"Verified {len(docs)} files, {probes} passages and 19 monthly extracts")


if __name__ == "__main__":
    main()
