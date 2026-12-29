"""Independent source checks. Short landmarks locate the basis of the coding.

All pages are one-based PDF positions. The assertions test source layout and
content around hand-read evidence. They cannot certify an interpretation.
"""

import logging
import re
import unicodedata
import warnings
from collections import Counter
from html import unescape

from objection_casters import EPD, LINES
from objection_forms import cells, decode_request, same_amount
from objection_ledger import disposition
from objection_supply import OUTPUT, US_CAP

PDF = {
    "codebook": {
        8: ["annual exclusion quantity requested (kilograms)"],
        12: ["total requested annual exclusion quantity"],
    },
    "rate-codes": {2: ["'69' = Chapter 99 rates apply", "'79' = Chapter 99 rates apply"]},
    "0001-content": {6: ["no later than 30 days", "incomplete submission"]},
    "7679-content": {1: ["separate objection filing"]},
    "0770-attachment_1": {1: ["0019", "only change", "7210.12.0000"]},
    "7568-attachment_1": {1: ["0531"]},
    "7888-attachment_1": {1: ["0804"]},
    "5348-attachment_2": {
        2: ["24 inquiries", "slabs from China", "through the Port of Los Angeles"]
    },
    "13393-attachment_2": {
        1: ["5348", "1.5 million tons", "1.2 million tons"],
        3: ["100% of the volume cited"],
        4: ["33,865,000 nt"],
    },
    "13407-attachment_2": {1: ["30.2 million metric tons"]},
    "31059-attachment_2": {1: ["44.1 million metric tons"]},
    "27299-attachment_2": {1: ["quality issues"]},
    "27303-attachment_2": {1: ["EVRAZ Portland"]},
    "43917-attachment_2": {1: ["27299", "customer order"]},
    "44017-attachment_2": {1: ["27303", "customer order"]},
    "24945-attachment_2": {1: ["10059"]},
    "37302-attachment_2": {1: ["22142"]},
    "37484-attachment_2": {1: ["18426"]},
    "202827-attachment_1": {
        1: ["162900", "Alloy 20 redraw hollows", "7304490060", "05/15/2019"],
        2: ["I approve granting", "for one year"],
    },
    "tube-market": {1: ["Average Annual Consumption", "43,258MT", "7,230MT", "20-30%"]},
    "CSIreview": {
        5: ["170 exclusion requests", "5348"],
        7: ["2.3 million metric tons", "some lesser fraction", "pro rata"],
        9: ["9,000", "14,000", "4th quarter 2018"],
        11: ["Mexico and Japan"],
        13: ["Japanese slab"],
        27: ["1.373 million"],
        30: ["June 14, 2018", "July 5, 2018"],
        31: ["278,800 metric tons"],
        32: ["317,000 metric tons"],
    },
    "slabReview": {
        3: ["26 requests for 250mm"],
        18: ["60% or 100%", "does not sell slab"],
        21: ["111695"],
        22: ["111782"],
    },
    "JSWonIntro": {1: ["twelve requests"]},
    "JSWonFiling": {5: ["30-day"]},
    "X2018": {
        19: ["17.0 million tons"],
        32: ["four slab casters", "two slab casters"],
        50: ["Edgar Thomson Plant Braddock, Pennsylvania Slabs", "Irvin Plant West Mifflin"],
        154: ["11,893", "10,820", "15,911"],
    },
    "X2019": {
        34: ["In June 2019", "Gary Works"],
        36: ["380,000 tons", "10.125 to 26", "9.875"],
        73: ["December 2019"],
        157: ["11,409"],
    },
    "AKS2018": {26: ["shipments of 5,596,200 tons"]},
    "NUE2018": {15: ["22,619,000", "24,753,000", "27,000,000"]},
    "NUE2020": {6: ["averaged 82%"]},
    "CLF2020": {16: ["March 13, 2020", "acquisition of AK Steel"]},
    "Calvert2021": {57: ["5.3 million tonnes", "2 million tonnes of slabs"]},
    "X2020": {34: ["In April 2020", "Lorain", "indefinite period"]},
    "X2021": {24: ["In April 2020", "Lorain", "indefinite period"]},
    "AIST2021": {
        1: ["Stated", "mt/year"],
        14: ["Gary Works", "Granite City", "Great Lakes", "Mon Valley"],
    },
    **{
        "ASTM" + k.title(): {2: ["primary data 2021"], 4: [f"{v / 25.4:g}” thick slabs"]}
        for k, v in EPD.items()
    },
}

DECISIONS = (
    (
        133241,
        6567,
        1,
        "denied_production",
        {1: ["6567", "produced in the United States in a sufficient"], 2: ["should be denied"]},
    ),
    (
        131307,
        43225,
        2,
        "denied_production",
        {1: ["43225", "produced in the United States in a sufficient", "should be denied"]},
    ),
    (
        121242,
        27147,
        1,
        "denied_incomplete",
        {2: ["27147", "inconsistent", "domestic availability", "should be denied"]},
    ),
    (63441, 25131, 0, "approved", {1: ["25131", "no objections", "granted for one year"]}),
)
HTML = {
    "guide-trade.html": [
        "unloaded from the importing vessel",
        "do not necessarily reflect amounts of duty paid",
        "Chapter 99 duties",
        "suppress quantity",
        "Statistics for two or more districts",
    ],
    "aist-gary.html": ["C Line slab caster", "12/12/2019"],
    "aist-restart.html": ["restart occurred last week", "06/21/2018"],
    "ifrSept.htm": [
        "within eight weeks",
        "amount needed",
        "submit a new exclusion request",
        "equivalent as a substitute product",
    ],
    "ifrJune.htm": ["effective June 13, 2019", "232 Exclusions Portal"],
    "ifrDec.htm": [
        "19 million metric tons",
        "may not be able to fulfill 100%",
        "whether an objector must sell",
    ],
    "Brazil.htm": ["Argentina and Brazil", "June 1, 2018"],
    "tariffs.html": ["Tariffs-Section-232_1-0.zip", "Tariff-Section-232_3-0.zip"],
}
FORMS = {
    "0002": {
        "J28": "annual exclusion quantity",
        "C32": "2015-2017",
        "C35": "not available",
        "C36": "take delivery",
        "C37": "manufacture",
        "C38": "foreign port",
        "C39": "distinct shipments",
        "E75": "Inside Diameter",
        "L75": "Hardness",
    },
    "0003": {
        "L17": "annual exclusion quantity requested",
        "C21": "within 8 weeks",
        "P21": "current annual plant production capacity (mt)",
        "R21": "plant utilization",
        "C28": "substitute product",
        "C81": "attempted to sell",
        "C70": "on a timely basis",
        "C71": "to ship",
        "C72": "manufacture",
        "C73": "loading dock",
        "F54": "Inside Diameter",
        "M54": "Hardness",
    },
}


def fold(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def require(text, anchors, source):
    for key in anchors:
        if fold(key) not in fold(text):
            raise ValueError(f"Missing anchor in {source}: {key}")


def pdf_pages(path, pages):
    from pypdf import PdfReader

    with path.open("rb") as stream:
        reader = PdfReader(stream)
        results = {}
        for i, anchors in pages.items():
            text = reader.pages[i - 1].extract_text()
            require(text, anchors, f"{path.name} p.{i}")
            results[i] = text
        return results


def caster_rows(text):
    """Independent parse of the directory's gauge, width bounds and annual rates."""
    part = fold(text).split("gary works", 1)[1].split("vallourec", 1)[0].replace(",", "")
    rows = re.findall(r"(\d{3}) x (\d+)–(\d+) (?:straight|curved) \d+ (\d+)", part)
    found = [tuple(map(int, v)) for v in rows]
    if found != [r for table in LINES.values() for r in table]:
        raise ValueError("Unexpected caster directory")
    return len(found)


def paper_trail(folder, book):
    import openpyxl

    totals = Counter()
    for name, anchors in HTML.items():
        raw = (folder / name).read_text(errors="replace")
        text = raw if name == "tariffs.html" else unescape(re.sub(r"<[^>]*>", " ", raw))
        require(text, anchors, name)
        totals["pages_html"] += 1
        totals["landmarks"] += len(anchors)
    for num, fields in FORMS.items():
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Cannot parse header or footer")
            f = openpyxl.load_workbook(
                folder / f"{num}-content.xlsx", read_only=True, data_only=True, keep_links=False
            )
            try:
                for key, value in fields.items():
                    require(f.worksheets[0][key].value, [value], f"{num} {key}")
                    totals["form_fields"] += 1
            finally:
                f.close()
    for req, reply in ((531, 7568), (804, 7888)):
        original = decode_request(cells((folder / f"{req:04d}-attachment_1.xlsx").read_bytes()))
        r = book.requests[req]
        if (
            original.code != r.code
            or not same_amount(original.kg, r.kg)
            or reply not in {c.doc for c in book.claims[req]}
        ):
            raise ValueError("Unmatched tin product")
        totals["other_buyer_forms"] += 1
    one, two = (book.requests[k] for k in (19, 770))
    if one.code == two.code or one.buyer != two.buyer or one.kg != two.kg or one.day >= two.day:
        raise ValueError("Lost an explicit correction")
    totals["correction_pairs"] += 1

    pdfs = dict(PDF)
    for decision, req, n, status, markers in DECISIONS:
        pdfs[f"{decision}-attachment_1"] = markers
        if len(book.claims.get(req, ())) != n or disposition(book.flags[req]) != status:
            raise ValueError("Wrong decision coding")
        totals["decisions"] += 1
    court = None
    for name, pages in pdfs.items():
        data = pdf_pages(folder / (name + ".pdf"), pages)
        totals["pdfs"] += 1
        totals["pdf_pages"] += len(data)
        totals["landmarks"] += sum(map(len, pages.values()))
        if name == "AIST2021":
            totals["casters"] = caster_rows(data[14])
        if name == "slabReview":
            s = data[21].split("specifically Exclusion Requests AR ")[-1] + " " + data[22]
            court = sorted(set(map(int, re.findall(r"111[678]\d\d", s))))
        for y, page in ((2018, 154), (2019, 157)):
            if name == "X" + str(y):
                require(data[page], [f"{n:,}" for n in OUTPUT[y].values()], name)
                totals["annual_site_outputs"] += len(OUTPUT[y])
        if name == "X2018":
            require(data[32], [f"{v / 1000:g} million tons" for v in US_CAP.values()], name)
            totals["site_capacities"] += len(US_CAP)
    if not court or len(court) != 26:
        raise ValueError("Cannot find court list")
    return dict(totals), court


def validate(folder, book):
    log = logging.getLogger("pypdf")
    prior = log.level
    try:
        log.setLevel(logging.ERROR)
        return paper_trail(folder, book)
    finally:
        log.setLevel(prior)
