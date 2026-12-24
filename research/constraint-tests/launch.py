"""Production and scope checks. Units are vehicles, never capacity ratings."""

import argparse
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

from ct_sources import HERE, documents, html_text, normalized, read, require
from pypdf import PdfReader


def quarter(d):
    return d.year * 4 + (d.month - 1) // 3


def verify(r):
    require(len(documents("launch")) == 14, "source count")
    keys = [f"{y // 4}Q{1 + y % 4}" for y in range(2017 * 4 + 2, 2019 * 4 + 3)]
    require(set(keys) == r["series"].keys(), "missing quarter")
    q = [r["series"][key] for key in keys]
    rolling = [sum(q[i : i + 5]) for i in range(5)]
    require(rolling == r["five_quarter_totals"] and min(q) > 0, "moving sums")
    sh = r["shanghai"]
    recall = sh["recall"]
    start, stop = (date.fromisoformat(recall[key]) for key in ("from", "through"))
    end = date.fromisoformat(sh["window_end"])
    require(
        sh["first_quarter"] == "2019Q4"
        and date(2019, 10, 1) <= start <= stop <= end == date(2020, 12, 31)
        and quarter(end) - quarter(start) == 4
        and (stop - start).days + 1 == 441,
        "date coverage",
    )
    low = recall["domestic"]
    high = sum(sh["city_nev_vehicles"].values()) + 2 * sh["rounding_allowance_per_year"]
    require(sh["city_nev_vehicles"].keys() == {"2019", "2020"}, "city years")
    require(
        rolling[0] == 94268 and low == 144208 and high == 321800 and rolling[-1] == 329976,
        "Lean figures",
    )
    require(
        [x < low for x in rolling] == [True, False, False, False, False]
        and [high < x for x in rolling] == [False, False, False, False, True],
        "window sensitivity",
    )
    require(sum(q[-4:]) == 276737, "preceding four quarters")
    print("5 starts, 9 quarters", rolling, "Shanghai range", low, high)
    print("Strict margins in vehicles", low - rolling[0], rolling[-1] - high)


def archived_checks(r, root):
    sources = documents("launch", root)

    def page(name, n=3):
        return normalized(PdfReader(sources[name]).pages[n - 1].extract_text())

    values = [
        int(re.search(pattern, page(name))[1].replace(",", ""))
        for name, pattern in [
            ("us-17q3", r"([\d,]+) of them being model 3"),
            ("us-17q4", r"of which ([\d,]+) were model 3"),
            ("us-18q1", r"and ([\d,]+) were model 3"),
            ("us-18q2", r"model 3 production \(([\d,]+)\)"),
            ("us-18q3", r"([\d,]+) model 3 vehicles, which"),
        ]
    ]
    text = page("us-19q3", 8)
    require("q3-2018 q4-2018 q1-2019 q2-2019 q3-2019" in text, "changed comparison period")
    later = [
        int(x.replace(",", ""))
        for x in re.search(r"model 3 production ((?:[\d,]+ ){5})", text)[1].split()
    ]
    require(
        values[-1] == later[0]
        and values + later[1:] == [v for _, v in sorted(r["series"].items())],
        "quarterly production changed",
    )
    body = normalized(html_text(sources["recall"]), True)
    sh = r["shanghai"]
    recall = sh["recall"]

    def cn(key):
        return date.fromisoformat(recall[key]).strftime("%Y年%-m月%-d日")

    require(
        cn("from")
        + "至"
        + cn("through")
        + "期间的部分国产model3电动汽车,共计"
        + str(recall["domestic"])
        + "辆"
        in body,
        "vehicle dates or counts",
    )
    require(
        "部分进口model3电动汽车,共计" + str(recall["imported_excluded"]) + "辆" in body,
        "import record",
    )
    for y, u in sh["city_nev_vehicles"].items():
        match = re.search(
            r"新能源汽车产量([0-9.]+)万辆", normalized(html_text(sources["sh-" + y]), True)
        )
        require(match and Decimal(match[1]) * 10000 == u, "city output")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    result = read(HERE / "launch.json")
    verify(result)
    if args.check:
        archived_checks(result, args.check)
