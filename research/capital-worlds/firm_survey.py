"""Read scoped US survey marginals and match the separate Chinese monitoring account."""

import re

from firm_plan import DATES, LATER, catalog, ticks
from openpyxl import load_workbook

# Question ID, scope, allowed answer IDs. Only the people in a given scope
# are represented by the associated question.
SCOPE = {
    1: (1, [1]),
    2: (1, [1, 5, 12, 13]),
    3: (2, [1, 2, 3]),
    6: (2, [1, 2, 3]),
    7: (2, [1, 3, 4, 6]),
    9: (1, [1]),
    11: (1, [1, 2, 3]),
    12: (5, [1, 5, 12, 13]),
    13: (6, [1, 3, 4, 6, 10]),
}
FUNCTIONS = {1: "Production of goods", 5: "Sales and marketing", 12: "Sourcing", 13: "Quality"}


def supplement(file):
    book = load_workbook(file, read_only=True, data_only=True)
    try:
        values = {f"{q}.{a}": [] for q, (_, options) in SCOPE.items() for a in options}
        for sheet in ["Sector Response Estimates", "Sector Standard Errors"]:
            for row in book[sheet].values:
                if str(row[0]) != "31":
                    continue
                _, scope, q, _, a, label, *cells = row
                key = f"{q}.{a}"
                if key not in values:
                    continue
                if SCOPE[q][0] != scope:
                    raise ValueError("Changed population")
                multi = q in (2, 12)
                if multi and not label.startswith(FUNCTIONS[a]):
                    raise ValueError("Changed application")
                fields = [cells[1], cells[3]] if multi else [cells[0]]
                values[key].extend(map(ticks, fields))
        for key, v in values.items():
            if len(v) != (4 if key.split(".")[0] in ("2", "12") else 2) or None in v:
                raise ValueError(f"Check survey fields {key}")
        return values
    finally:
        book.close()


def responses(root):
    supplement = load_workbook(root / "aiurr.xlsx", read_only=True, data_only=True)
    history = load_workbook(root / "urr.xlsx", read_only=True, data_only=True)
    try:
        row = next(r for r in supplement["URR - Sector"].values if str(r[0]) == "31")
        count = int(row[2])
        out = {"supplement": [int(row[1].removesuffix("%")), count]}
        tab = history["URR - Empsize By Sector"].values
        h = next(tab)
        for row in tab:
            if str(row[1]) != "31" or row[0] not in ("A", "G"):
                continue
            for label, dates in (("original", DATES), ("revised", LATER)):
                rates = [int(row[h.index(str(d))].removesuffix("%")) for d in dates]
                out[row[0] + "_" + label] = [min(rates), max(rates)]
        if len(out) != 5 or count <= 0:
            raise ValueError("Check response rate coverage")
        return out
    finally:
        supplement.close()
        history.close()


def separate(root, loader=catalog):
    out = {}
    for name, keys in (("nat", [()]), ("sector", [("31",)]), ("size", [("A",), ("G",)])):
        table = loader(root / (name + ".xlsx"))
        for key in keys:
            x = table[key + (7,)]
            out[name + "".join(key)] = [sum(x[:6]), sum(x[18:24]), sum(x[24:])]
    return out


def china(records):
    items = records["cn-early.html"]["checks"]
    m = [re.findall(r"[0-9]+\.[0-9]", item["text"]) for item in items[1:]]
    if len(m) != 3 or not all(len(v) == 1 for v in m):
        raise ValueError("Review Chinese press anchors")
    return [int(v[0].replace(".", "")) * 10 for v in m]


def interval(values, total=10000):
    """Sharp union bounds for arbitrary overlapping subgroups of the same population."""
    if not values or min(values) < 0 or max(values) > total:
        raise ValueError("Invalid marginals")
    return [max(values), min(total, sum(values))]


def shop(s, cn):
    factory = [s[f"2.{i}"][0] for i in (1, 12, 13)]
    missing = [s[f"2.{i}"][1] for i in (1, 12, 13)]
    sales = s["2.5"][0]
    lo, hi = interval(factory)
    uncertain = interval([x + y for x, y in zip(factory, missing, strict=True)])[1]
    future = interval([s[f"12.{i}"][0] for i in (1, 12, 13)])
    plan, no = s["11.1"][0], s["11.2"][0]
    costly = s["13.1"][0]
    return {
        "yes": [*factory, sales, lo, hi, max(0, sales - hi), max(0, sales - hi - 20)],
        "unclear": [*missing, uncertain],
        "plan": [plan, *future, plan * future[0], plan * future[1]],
        "price": [no, costly, no * costly],
        "reports": [*cn, hi, uncertain],
    }
