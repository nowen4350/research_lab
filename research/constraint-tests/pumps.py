"""Track dated campaign populations separately from purchaser, part and site links."""

import argparse
import re
from datetime import date
from pathlib import Path

from ct_sources import HERE, documents, read, require
from pypdf import PdfReader

# Page, heading and amount. Keep every dated figure used in the reconciliation.
SOURCES = {
    "toy-old": ("20V-682", "2020-11-09", 2, "Potential Number of Units Affected:", 1517721),
    "toy-amend": ("20V-682", "2020-12-18", 1, "3,356,494 (", 1525742),
    "honda-orig": ("21V-215", "2021-03-25", 1, "Number of potentially involved :", 628124),
    "honda": ("21V-215", "2021-04-08", 1, "Number of potentially involved :", 624552),
    "subaru-1": ("21V-587", "2021-08-10", 1, "Number of potentially involved :", 165026),
    "subaru-2": ("21V-587", "2021-08-25", 1, "Number of potentially involved :", 175968),
    "yaris": ("21V-617", "2021-08-06", 1, "Number of potentially involved :", 31307),
    "mazda-one": ("21V-875", "2021-11-12", 1, "Number of potentially involved :", 121038),
    "mazda-two": ("21V-875", "2022-07-21", 1, "Number of potentially involved :", 121038),
    "fca": ("21V-879", "2021-11-12", 1, "Number of potentially involved :", 1622),
}
# The last four updates retain earlier components unless explicitly amended.
# Selected versions reproduce the totals. A cross-check also asks what was
# already in a dated vehicle report at each supplier report date.
PARENTS = [
    ("denso-mid", "2020-11-17", 1517721, ["toy-old"]),
    ("denso-first-honda", "2021-04-20", 2153866, ["toy-amend", "honda-orig"]),
    ("denso-aug", "2021-08-11", 2318892, ["toy-amend", "honda-orig", "subaru-1"]),
    ("denso-yaris", "2021-08-27", 2350199, ["toy-amend", "honda-orig", "subaru-1", "yaris"]),
    ("denso-rev", "2021-09-30", 2361141, ["toy-amend", "honda-orig", "subaru-2", "yaris"]),
    (
        "denso-final",
        "2021-11-24",
        2483801,
        ["toy-amend", "honda-orig", "subaru-2", "yaris", "mazda-one", "fca"],
    ),
]
REPORTS = {
    "toy-qr": ("toy-amend", "Toyota"),
    "honda-qr": ("honda", "Honda"),
    "subaru-qr": ("subaru-2", "Subaru"),
    "yaris-qr": ("yaris", "Toyota"),
    "mazda-qr": ("mazda-two", "Mazda"),
    "fca-qr": ("fca", "Chrysler"),
}
BUYERS = {
    "American Honda Motor Co., Inc.": "Honda",
    "Ford Motor Company": "Ford",
    "Mazda North American Operations": "Mazda",
    "Mitsubishi Motors North America, Inc.": "Mitsubishi",
    "Subaru of America, Inc.": "Subaru",
    "Toyota Motor North America,Inc.": "Toyota",
    "Magnuson Products, LLC": "Magnuson",
}
PARTS = ("honda", "subaru-2", "yaris", "mazda-one", "mazda-two", "fca")


def dated_total(sources, selected, day):
    codes = [sources[k][0] for k in selected]
    require(len(set(codes)) == len(codes), "campaign counted twice")
    values = []
    for code in codes:
        eligible = sorted(
            (date.fromisoformat(d), n)
            for c, d, _, _, n in sources.values()
            if c == code and date.fromisoformat(d) <= date.fromisoformat(day)
        )
        require(
            eligible and len({d for d, _ in eligible}) == len(eligible),
            f"missing or ambiguous date for {code}",
        )
        values.append(eligible[-1][1])
    return sum(values)


def history():
    rows = []
    for source, day, n, versions in PARENTS:
        require(all(SOURCES[v][1] <= day for v in versions), "version from the future")
        require(sum(SOURCES[v][-1] for v in versions) == n, "unreconciled components")
        current = dated_total(SOURCES, versions, day)
        rows.append(
            dict(
                source=source,
                day=day,
                reported=n,
                versions=versions,
                as_dated=current,
                delta=n - current,
            )
        )
    return rows


def pages(path):
    return [
        "\n".join(" ".join(t.split()) for t in p.extract_text().splitlines())
        for p in PdfReader(path).pages
    ]


def quarter_rows(text):
    # Ignore annual summaries. Require the printed report number, not the row position.
    matches = re.findall(
        r"^([1-8]) [A-Z]{3} \d+, \d{4} (\d{4}-[1-4]) ([\d,]+) ([\d,]+) [\d,]+ [\d,]+$", text, re.M
    )
    out = {}
    for num, q, total, done in matches:
        require(q not in out, "duplicate quarterly observation")
        out[q] = (int(num), int(total.replace(",", "")), int(done.replace(",", "")))
    require(
        out and sorted(v[0] for v in out.values()) == list(range(1, len(out) + 1)), "quarter gaps"
    )
    return out


def part_numbers(text):
    return {
        part.strip().split()[0]
        for row in re.findall(r"^Component Part Number : (.+)$", text, re.M)
        for part in row.split(",")
    }


def extract(root):
    docs = documents("pumps", root)
    texts = {
        k: pages(path) for k, path in docs.items() if path.suffix == ".pdf" and k != "aisan-jp"
    }
    for k, (code, day, p, heading, n) in SOURCES.items():
        t = texts[k][p - 1]
        match = re.search(re.escape(heading) + r"\s*([\d,]+)", t)
        require(match and int(match[1].replace(",", "")) == n, f"vehicle total {k}")
        full = " ".join(texts[k])
        require(code in full, f"vehicle campaign {k}")
        d = date.fromisoformat(day)
        require(
            any(
                d.strftime(pattern).lower() in full.lower()
                for pattern in ("%b %d, %Y", "%B %-d, %Y")
            ),
            f"vehicle date {k}",
        )
    for k, day, n, _ in PARENTS:
        first = texts[k][0]
        d = date.fromisoformat(day)
        require(
            f"{n:,}" in first
            and "20E-085" in first
            and any(
                d.strftime(pat).lower() in first.lower() for pat in ("%B %-d, %Y", "%b %d, %Y")
            ),
            f"supplier count {k}",
        )
    final = " ".join(" ".join(texts["denso-final"]).split()).replace("- ", "-")
    require(all(SOURCES[k][0] in final for k in PARENTS[-1][3]), "changed campaign list")
    sets = {k: part_numbers("\n".join(texts[k])) for k in PARTS}
    require(sets["mazda-one"] < sets["mazda-two"], "changed part list")
    current = [s for k, s in sets.items() if k != "mazda-one"]
    buyers = re.findall(r"^Name : (.+)$", "\n".join(texts["denso-six"][2:]), re.M)
    require(set(buyers) == BUYERS.keys() and len(buyers) == len(BUYERS), "purchasers")
    sites = {}
    for place, n in re.findall(
        r"built at (Mazda .*?): ([\d,]+) units\.", "\n".join(texts["mazda-two"])
    ):
        sites[place] = sites.get(place, 0) + int(n.replace(",", ""))
    require(sum(sites.values()) == SOURCES["mazda-two"][-1], "Mazda rows")
    rows = {}
    for k, (ref, owner) in REPORTS.items():
        q = quarter_rows(texts[k][0])
        start = min(q)
        require(
            q[start][0] == 1 and all(m[1] == SOURCES[ref][-1] for m in q.values()), "denominator"
        )
        idx, n, done = q["2022-3"]
        rows[k] = dict(
            campaign=SOURCES[ref][0],
            issuer=owner,
            n=n,
            first=start,
            first_remedied=q[start][2],
            q3_number=idx,
            q3_remedied=done,
        )
    return dict(
        series=history(),
        purchasers=sorted(BUYERS[b] for b in buyers),
        reports=rows,
        distinct_part_labels={k: len(s) for k, s in sets.items()},
        distinct_current=len(set.union(*current)),
        mazda_report=sites,
    )


def verify(data):
    docs = documents("pumps")
    used = (
        set(SOURCES)
        | {k for k, *_ in PARENTS}
        | set(REPORTS)
        | {
            "yaris-letter",
            "honda-let",
            "denso-six",
            "aisan-history",
            "aisan-jp",
            "aisan-location",
            "aisan-patent",
        }
    )
    require(docs.keys() == used, "missing source")
    require(data["series"] == history(), "changed timeline")
    require(
        [row["delta"] for row in data["series"]] == [0, 3572, 3572, 3572 - 10942, 3572, 3572],
        "amendment",
    )
    require(data["purchasers"] == sorted(BUYERS.values()), "purchaser list")
    q = data["reports"]
    require(q.keys() == REPORTS.keys(), "campaign set")
    for k, (ref, owner) in REPORTS.items():
        row = q[k]
        require(
            (row["campaign"], row["issuer"], row["n"])
            == (SOURCES[ref][0], owner, SOURCES[ref][-1]),
            "mismatched issuer or count",
        )
        y, t = map(int, row["first"].split("-"))
        require(
            row["q3_number"] == 1 + (2022 - y) * 4 + 3 - t and 1 <= row["q3_number"] <= 8,
            "wrong quarter",
        )
        require(0 <= row["first_remedied"] <= row["q3_remedied"] <= row["n"], "invalid totals")
        if row["q3_number"] == 1:
            require(row["first_remedied"] == row["q3_remedied"], "inconsistent first quarter")
    n = sum(row["n"] for row in q.values())
    done = sum(row["q3_remedied"] for row in q.values())
    require(n == data["series"][-1]["as_dated"] == 2480229 and done == 2039106, "campaign sums")
    issuers = {r["issuer"] for r in q.values()}
    require(
        issuers - set(BUYERS.values()) == {"Chrysler"}
        and set(BUYERS.values()) - issuers == {"Ford", "Mitsubishi", "Magnuson"},
        "edge types",
    )
    req = q["honda-qr"], q["mazda-qr"]
    require(
        [(r["first_remedied"], r["q3_remedied"], r["n"]) for r in req]
        == [(245025, 540439, 624552), (49907, 49907, 121038)],
        "Lean comparison",
    )
    require(49907 * 624552 > 245025 * 121038 and 49907 * 624552 < 540439 * 121038, "rank change")
    parts = data["distinct_part_labels"]
    require(
        parts.keys() == set(PARTS)
        and parts["mazda-one"] + 1 == parts["mazda-two"]
        and sum(n for k, n in parts.items() if k != "mazda-one") == data["distinct_current"] == 44,
        "parts",
    )
    sites = data["mazda_report"]
    require(
        sum(sites.values()) == q["mazda-qr"]["n"]
        and sites["Mazda de Mexico Vehicle Operation"] + q["yaris-qr"]["n"] == 31536,
        "manufacturer rows",
    )
    print(f"6 dated totals, 6 campaigns, {done:,} / {n:,} remedied in 2022 Q3 ({done / n:.2%})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    saved = read(HERE / "pumps.json")
    verify(saved)
    if args.check:
        require(extract(args.check) == saved, "source mismatch")
