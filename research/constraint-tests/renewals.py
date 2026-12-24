"""Two successive fiscal years of GAAP results and distinct subscription metrics."""

import argparse
import re
from decimal import Decimal as D
from pathlib import Path

from ct_sources import HERE, documents, read, require
from pypdf import PdfReader

PAGES = {"gitlab": 71, "box": 168, "dbx": 57, "chegg": 123}
FIELDS = {
    "sales": r"(?:Total revenue|Net revenues|Revenue)",
    "cost": r"Cost of revenues?",
    "gross": r"Gross profit",
    "rd": r"Research and development",
    "operating": r"(?:Loss|Income) from operations",
}


def table(text, label, *, shares=False, multiplier=1):
    """Read the first row under a heading. Return the older year first, amounts in thousands."""
    for line in text.splitlines():
        line = " ".join(line.split())
        m = re.match(label + r"(?:\s*\(1\))?(?=[.\s]+\$?\s*\(?\d)", line)
        if not m:
            continue
        tokens = re.findall(r"\(?[0-9][\d,]*(?:\.\d+)?\)?", line[m.end() :])
        require(len(tokens) >= (3 if shares else 2), f"unexpected columns {label}")
        result = []
        for t in tokens[: (4 if shares else 2) : (2 if shares else 1)]:
            v = D(t.replace(",", "").replace("(", "-").replace(")", "")) * multiplier
            require(int(v) == v, f"rounding in {label}")
            result.append(int(v))
        return result[::-1]
    raise ValueError(f"missing {label}")


def extract(root):
    paths = documents("renewals", root)
    sources = {k: PdfReader(f) for k, f in paths.items() if f.suffix == ".pdf"}

    def page(k, n):
        return sources[k].pages[n - 1].extract_text()

    rows = {}
    for name, p in PAGES.items():
        text = page(name, p)
        rows[name] = {
            k: table(
                text,
                ("Total cost of revenue" if name == "gitlab" and k == "cost" else h),
                shares=name == "chegg",
                multiplier=1000 if name == "dbx" else 1,
            )
            for k, h in FIELDS.items()
        }
    rows["chegg"]["impairment"] = table(page("chegg", 123), "Impairment expense", shares=True)
    rows["chegg"]["academic"] = table(page("chegg", 124), "Academic Services")
    rows["chegg"]["skilling"] = table(page("chegg", 124), "Chegg Skilling")
    a, b = page("dbx-prev", 54), page("dbx", 53)
    users = [table(t, "Paying users", multiplier=1000) for t in (a, b)]
    require(users[0][-1] == users[1][0], "inconsistent common endpoint")
    rows["dbx"]["paying_thousands"] = users[0][:1] + users[1]
    rows["dbx"]["arpu_cents"] = table(b, "ARPU", multiplier=100)
    rows["gitlab"]["accounts_at_least_100k"] = table(page("gitlab", 68), r"\$100,000 ARR customers")
    rows["gitlab"]["nrr_pct"] = table(page("gitlab", 68), "Dollar-Based Net Retention Rate")
    match = re.search(
        r"net retention rate was (\d+)%, (\d+)%, and (\d+)%", " ".join(page("box", 165).split())
    )
    require(match is not None, "Box series")
    rows["box"]["nrr_pct"] = [int(match[2]), int(match[1])]
    return rows


def delta(pair):
    return pair[1] - pair[0]


def split_dbx(row):
    """Printed endpoints and outer ranges under nearest-unit rounding."""
    a, b, c = (D(x) / 1000 for x in row["paying_thousands"])
    r, s = (D(x) / 100 for x in row["arpu_cents"])
    half = D("0.005")
    avg = [(a + b) / 2, (b + c) / 2]
    for sales, u, price in zip(row["sales"], avg, [r, s], strict=True):
        require(
            (u - half) * (price - half) <= D(sales) / 1000 <= (u + half) * (price + half),
            "inconsistent rounded averages",
        )
    volume = (c - a) / 2
    require(volume < -half and s - r < -2 * half, "this bound assumes declining users and ARPU")
    by_volume = volume * r
    by_rate = avg[1] * (s - r)
    require(by_volume + by_rate == avg[1] * s - avg[0] * r, "bridge")
    return dict(
        volume=by_volume,
        rate=by_rate,
        residual=D(delta(row["sales"])) / 1000 - by_volume - by_rate,
        volume_bounds=((volume - half) * (r + half), (volume + half) * (r - half)),
        rate_bounds=((avg[1] + half) * (s - r - 2 * half), (avg[1] - half) * (s - r + 2 * half)),
    )


def verify(rows):
    require(rows.keys() == PAGES.keys() and len(documents("renewals")) == 9, "coverage")
    for name, data in rows.items():
        require(all(len(data[k]) == 2 for k in FIELDS), "years")
        for sales, cost, gross in zip(data["sales"], data["cost"], data["gross"], strict=True):
            require(sales - cost == gross > 0, "gross bridge")

        def ratio(key, series=data):
            return "/".join(
                f"{v / s:.2%}" for v, s in zip(series[key], series["sales"], strict=True)
            )

        print(
            name,
            f"sales {delta(data['sales']) / data['sales'][0]:+.2%} gross {ratio('gross')} "
            f"R&D {ratio('rd')} operating {ratio('operating')}",
        )
    c = rows["chegg"]
    require(
        [a + b for a, b in zip(c["academic"], c["skilling"], strict=True)] == c["sales"],
        "segment reconciliation",
    )
    require(delta(c["operating"]) + delta(c["impairment"]) == -54987, "impairment")
    require(
        rows["box"]["nrr_pct"] == [102, 104] and rows["gitlab"]["nrr_pct"] == [123, 118],
        "retention",
    )
    require(rows["gitlab"]["accounts_at_least_100k"] == [1229, 1456], "account threshold")
    require(rows["dbx"]["paying_thousands"] == [18120, 18220, 18080], "Lean rounding inputs")
    d = split_dbx(rows["dbx"])
    require(d["rate_bounds"][1] < d["volume_bounds"][0], "contribution ordering")
    print("Dropbox, millions", d)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    saved = read(HERE / "renewals.json")
    verify(saved)
    if args.check:
        require(extract(args.check) == saved, "financial series differ")
