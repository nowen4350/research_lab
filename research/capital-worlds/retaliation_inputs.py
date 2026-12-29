"""Pre-announcement classifications, earlier decisions, and input identity checks."""

import json
import re
from collections import Counter, defaultdict
from zipfile import ZipFile

import xlrd
from pypdf import PdfReader
from retaliation_data import CA, CN, EARLY, HERE, SOURCES, TRADE, sha
from tariff_inputs import TRAIN, bridge, china, geography

TARIFF = "tariff-test/v1"
LOCAL = "retaliation-transfer/v1/inputs"
PAST = {**TRAIN, "sept19": 1717, "dec19": 3361}
OLD = ("co.zip", "exp.xls", "county.zip", "state.txt", "fec.xlsx") + tuple(f"{k}.pdf" for k in PAST)


def check(root, names, ledger):
    if not names:
        raise ValueError("Empty source group")
    for k in names:
        f = root / k
        if f.name != k or f.stat().st_size != ledger[k]["bytes"] or sha(f) != ledger[k]["sha256"]:
            raise ValueError(f"Bad input {k}")


def verify(root, scope):
    old = json.loads((HERE / "target-inputs.json").read_bytes())["documents"]
    if scope == "revision":
        check(root / TARIFF, ["baci.zip"], old)
        return
    docs = json.loads(SOURCES.read_bytes())["documents"]
    check(root / LOCAL, [k for k, d in docs.items() if d["scope"] == scope], docs)
    if scope == "predictor":
        check(root / TARIFF, OLD, old)


def changed(path):
    """Remove explicit changes in either direction, including partial transfers.
    WCO Table I numeric columns end before column 46. Table II is a cross-check.
    Some changes also name broad headings in prose. They need their own sensitivity.
    """
    a, b = set(), set()
    for name, width, codes in (("i", 45, a), ("ii", 60, b)):
        for page in PdfReader(path / f"wco-{name}.pdf").pages:
            for line in page.extract_text(extraction_mode="layout").splitlines():
                for k in re.findall(r"\d{4}\.\d{2}", line[:width]):
                    codes.add(k.replace(".", ""))
    if (len(a), len(b)) != (685, 313) or not b <= a:
        raise ValueError("WCO column drift")
    return a


def stable(path):
    def catalog(name, version):
        with ZipFile(path / name) as z:
            data = z.read(f"product_codes_HS17_V{version}.csv").decode("utf-8-sig")
        return set(re.findall(r"(?m)^(\d{6}),", data))

    hs17 = catalog(EARLY, "202401b")
    if hs17 != catalog(TRADE, "202501"):
        raise ValueError("Mismatched BACI product classifications")
    # BACI pools 2710, 854150 does not survive in HS22, 999999 is not an HS product.
    keep = hs17 - changed(path) - {"271000", "854150", "999999"}
    if (len(hs17), len(keep)) != (5384, 5066):
        raise ValueError("Unrecognized HS17 catalog")
    return keep


def canada_table(file):
    """Use the first cell, never free-form tariff references in descriptions."""
    html = file.read_text(encoding="utf-8")
    keys = []
    for row in re.findall(r"<tr\b.*?>(.*?)</tr>", html, re.S):
        first = re.split(r"</t[hd]>", row)[0]
        hits = re.findall(r"\d{4}\.\d\d\.\d\d", first)
        if not hits and "Tariff" in first:
            continue
        if len(hits) != 1:
            raise ValueError("Expected one tariff item")
        keys.append(hits[0].replace(".", ""))
    if len(keys) != len(set(keys)) or not keys:
        raise ValueError("Empty or repeated tariff row")
    return set(keys)


def history(root):
    """Count listing appearances, irrespective of whether later implemented."""
    canada = canada_table(root / LOCAL / "canada-2018.html")
    if len(canada) != 225:
        raise ValueError("Prior Canadian list")
    cn = [china(root / TARIFF / f"{n}.pdf", size) for n, size in PAST.items()]

    def count(groups):
        return Counter(k[:6] for group in groups for k in group)

    return {CN: (count(cn[:6]), count(cn[6:])), CA: (count([canada]), Counter())}


def classify(root, first):
    """Single-industry manufacturing and unambiguous primary production stay separate."""
    folder = root / TARIFF
    mapping, (geo, _) = bridge(folder), geography(folder)
    sheet = xlrd.open_workbook(folder / "exp.xls").sheet_by_name("expconcord17")
    if sheet.row_values(0)[6:8] != ["end_use", "naics"]:
        raise ValueError("Concordance columns changed")
    end, broad = defaultdict(set), defaultdict(set)
    for line in range(1, sheet.nrows):
        code, use, sector = (sheet.cell_value(line, i) for i in (0, 6, 7))
        if re.fullmatch(r"\d{10}", code):
            end[code[:6]].add(use[:1])
            broad[code[:6]].add(sector[:2])
    menu = {k for k, m in first.items() if m.us.usd and mapping.get(k) in geo}
    kinds = {
        k: "farm" if ind == {"11"} else "mine"
        for k, ind in broad.items()
        if ind == {"11"} or ind == {"21"}
    }
    kinds.update({k: "made" for k in mapping})
    uses = {k: next(iter(v)) if len(v) == 1 else "mixed" for k, v in end.items()}
    return menu, kinds, mapping, uses, geo
