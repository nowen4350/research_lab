"""Follow one IP license across consolidation, loss attribution and sales geography."""

import argparse
import re
from fractions import Fraction as F
from pathlib import Path

from ct_sources import HERE, anchors, archived, documents, read, require
from pypdf import PdfReader

# Fiscal year, source key, group statement, geographic table, JiHu statement.
ANNUALS = (
    (2022, "fy22", 87, 104, 116),
    (2023, "fy23", 91, 109, 124),
    (2024, "gitlab-before", 92, 111, 127),
    (2026, "gitlab", 87, 103, 115),
)
ITEMS = {
    "revenue": "Revenue",
    "cost": "Cost of revenue",
    "gross": r"Gross profit(?: \(loss\))?",
    "rd": "Research and development",
    "expenses": "Total operating expenses",
    "operating": "Loss from operations",
    "net": "Net loss",
    "outside": "Net loss attributable to noncontrolling interest",
}
REGIONS = {
    "us": "United States",
    "europe": "Europe",
    "asia": "Asia Pacific",
    "total": "Total revenue",
}

# FY25 is an image. Cross-check all these numbers against overlapping text tables.
# Entries are ordered 2025, 2024, 2023 on both pages.
IMAGE_114 = [
    [618658, 122651, 17940, 759249],
    [473021, 93292, 13593, 579906],
    [352975, 61820, 9541, 424336],
]
IMAGE_130 = [
    [7588, 2252, 5336, 1841, 12692, -7356, -6074, -2793],
    [6451, 2414, 4037, 5338, 14571, -10534, -8614, -3859],
    [4743, 1731, 3012, 6818, 25003, -21991, -19699, -8385],
]
# FY25 p.112, net loss (original, adjustment, revised) then attributable to GitLab.
REVISIONS = {
    "2023": [-180696, -1096, -181792, -172311, -1096, -173407],
    "2024": [-428033, -1503, -429536, -424174, -1503, -425677],
}


def table_line(text, pattern, n):
    """Read whole-number statement rows only, including parentheses and zero dashes."""
    hits = []
    for raw in text.splitlines():
        line = " ".join(raw.split())
        match = re.fullmatch(pattern + r"[ .]+([()\d$, —]+)", line)
        if match:
            tokens = match[1].replace("$", " ").split()
            require(len(tokens) == n, "unexpected columns for " + pattern)
            hits.append(
                [
                    0 if t == "—" else int(t.replace(",", "").replace("(", "-").replace(")", ""))
                    for t in tokens
                ]
            )
    require(len(hits) == 1, "need one row " + pattern)
    return hits[0]


def record(rows, year, values):
    require(rows.setdefault(str(year), values) == values, f"unreconciled repeat for {year}")


def read_rows(text, headers, n):
    columns = {key: table_line(text, p, n) for key, p in headers.items()}
    return [{k: v[i] for k, v in columns.items()} for i in range(n)]


def filings(root):
    inputs = documents("ownership", root)
    earlier = read(HERE / "renewals-files.json")["documents"]
    more = read(HERE / "ownership-files.json")["reused"]
    require(more.keys() == {"gitlab", "gitlab-before"}, "reused annuals")
    for k, checks in more.items():
        inputs[k] = archived(root / "renewals", k, earlier[k])
        anchors(inputs[k], earlier[k] | dict(checks=checks))
    years, region, as_filed, group = {}, {}, {}, {}
    for fy, key, statement, geography, venture in ANNUALS:
        pages = PdfReader(inputs[key]).pages
        profile = pages[geography - 1].extract_text()
        require("region of the customer" in " ".join(profile.split()), "region definition")
        for i, r in enumerate(read_rows(profile, REGIONS, 3)):
            if fy - i >= 2022:
                record(region, fy - i, r)
        n = min(3, fy - 2021)
        detail = pages[venture - 1].extract_text()
        for i, r in enumerate(read_rows(detail, ITEMS, n)):
            record(years, fy - i, r)
        group_rows = read_rows(
            pages[statement - 1].extract_text(),
            dict(
                net="Net loss", outside=ITEMS["outside"], parent="Net loss attributable to GitLab"
            ),
            3,
        )
        for i, row in enumerate(group_rows):
            year = fy - i
            if year < 2022:
                continue
            if fy == 2026:
                record(group, year, row)
            else:
                record(as_filed, year, row)
    for i, (geog, results) in enumerate(zip(IMAGE_114, IMAGE_130, strict=True)):
        record(region, 2025 - i, dict(zip(REGIONS, geog, strict=True)))
        record(years, 2025 - i, dict(zip(ITEMS, results, strict=True)))
    record(group, 2022, as_filed["2022"])
    for yr, (net, _, revised, parent, _, updated) in REVISIONS.items():
        outside = as_filed[yr]["outside"]
        require(as_filed[yr] == dict(net=net, outside=outside, parent=parent), "original loss")
        record(group, int(yr), dict(net=revised, outside=outside, parent=updated))
    print("Four text filings, four locked page images, two sets of regional and venture overlaps")
    return dict(jihu=years, locations=region, consolidated=group, revisions=REVISIONS)


def gap(u, v, c, d):
    return c * v - d * u


def threshold(u, v, c, d):
    """The inputs put the faster reported region first. Budgets are absolute."""
    diff = gap(u, v, c, d)
    require(min(u, v, c, d) > 0 and diff > 0, "need a strict comparison")
    first = F(diff, u + v)
    both = F(diff, u + v + c + d)
    require(first < min(c, d) and both < min(u, v, c, d), "outside theorem scope")
    return first, both


def contrast(a, b):
    u, v, c, d = a["us"], a["asia"], b["us"], b["asia"]
    winner = "us"
    if gap(u, v, c, d) < 0:
        u, v, c, d = v, u, d, c
        winner = "asia"
    first, both = threshold(u, v, c, d)
    half = F(1, 2)
    # Allow independent half-unit errors, so the signed gap can move against
    # the winner or the loser. This also admits errors between other regions.
    lo = threshold(u + half, v - half, c - half, d + half)
    hi = threshold(u - half, v + half, c + half, d - half)

    def flip(t):
        return t.numerator // t.denominator + 1

    cases = []
    for j, tie in enumerate([first, both]):
        require(lo[j] <= tie <= hi[j], "rounding range")
        k = flip(tie)

        def check(i, j=j):
            return gap(u + j * i, v - j * i, c - i, d + i)

        require(check(k - 1) >= 0 > check(k) and check(tie) == 0, "first reversal")
        cases.append(dict(tie=str(tie), first_flip=k, rounding=[flip(lo[j]), flip(hi[j])]))
    return dict(
        faster=winner, determinant=gap(u, v, c, d), follow_up_only=cases[0], each_period=cases[1]
    )


def summarize(results):
    regions = results["locations"]
    return results | dict(
        growth={str(y): contrast(regions[str(y - 1)], regions[str(y)]) for y in range(2023, 2027)}
    )


def verify(s):
    require(len(documents("ownership")) == 5, "five new sources")
    years = {str(y) for y in range(2022, 2027)}
    require(
        all(s[k].keys() == years for k in ("jihu", "locations", "consolidated")), "missing year"
    )
    for yr in years:
        j, r, g = (s[k][yr] for k in ("jihu", "locations", "consolidated"))
        require(r["total"] == r["us"] + r["europe"] + r["asia"], "regional sum")
        require(
            j["gross"] == j["revenue"] - j["cost"] and j["operating"] == j["gross"] - j["expenses"],
            "venture operating bridge",
        )
        require(
            g["net"] == g["parent"] + g["outside"] and g["outside"] == j["outside"], "attribution"
        )
        if yr in ("2025", "2026"):
            require(
                r["total"] == read(HERE / "renewals.json")["gitlab"]["sales"][int(yr) - 2025],
                "issuer totals",
            )
    require(s["revisions"] == REVISIONS, "tax revision")
    for yr, (net, d, after, parent, e, p_after) in s["revisions"].items():
        g = s["consolidated"][yr]
        require(
            net + d == after == g["net"] and parent + e == p_after == g["parent"] and d == e,
            "revision bridge",
        )
    require(summarize(s) == s, "wrong growth comparison")
    t = s["growth"]["2026"]
    require(
        t["faster"] == "us"
        and t["determinant"] == 367925174
        and t["follow_up_only"]["first_flip"] == 578
        and t["each_period"]["first_flip"] == 255,
        "cutoffs",
    )
    now = s["locations"]["2026"]
    move = t["follow_up_only"]["first_flip"]
    require(
        [
            round(F(100 * move, n), places)
            for n, places in (
                (now["total"], 3),
                (now["asia"], 1),
                (now["asia"] - s["locations"]["2025"]["asia"], 1),
            )
        ]
        == [F(61, 1000), F(26, 10), F(135, 10)],
        "scale of reassignment",
    )
    j = s["jihu"]["2026"]
    require(j["net"] - j["outside"] == -3063 and j["net"] == -5671, "net split")
    print("Five fiscal years, two prior corrections and four exact growth comparisons")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    s = read(HERE / "ownership.json")
    verify(s)
    if args.check:
        require(summarize(filings(args.check)) == s, "filings changed")
        print("Five new records and eleven additional anchors in two reused reports matched")


if __name__ == "__main__":
    main()
