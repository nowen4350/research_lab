"""Build the public 2023 sums offline. Never retain individual CPS responses."""

import json
import sys
from collections import Counter, defaultdict
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
SECTORS = [
    "11",
    "21",
    "22",
    "23",
    "31-33",
    "42",
    "44-45",
    "48-49",
    "51",
    "52",
    "53",
    "54",
    "55",
    "56",
    "61",
    "62",
    "71",
    "72",
    "81",
    "99",
]
# PRDTOCC1 recodes 1–22 follow the same order as the SOC major groups.
CORE = (13, 15, 23, 43)
WIDE = CORE + (11, 17, 19, 25, 27, 41)
ACTIVITY = ("rated", "strict", "any", "loose", "outside", "overlap", "higher")
# Disjoint sectors and two disjoint private slices of sectors with mixed ownership.
BEA = {
    "21": "211 212 213",
    "22": "22",
    "23": "23",
    "31-33": (
        "321 327 331 332 333 334 335 3361MV 3364OT 337 339 311FT 313TT 315AL 322 323 324 325 326"
    ),
    "42": "42",
    "44-45": "441 445 452 4A0",
    "51": "511 512 513 514",
    "52": "521CI 523 524 525",
    "54": "5411 5415 5412OP",
    "55": "55",
    "56": "561 562",
    "611": "61",
    "622": "622",
}
DETAIL = ("334", "524", "5411", "5415")  # Always nested. Exclude from sums.


def inventory():
    """Take only the requested entries from the two existing manifests."""
    files = json.loads((HERE / "desk-files.json").read_bytes())
    bea = json.loads((HERE.parents[1] / "data/collections/production-v1.json").read_bytes())
    cps = json.loads((HERE / "bottleneck-files.json").read_bytes())["documents"]
    old = json.loads((HERE.parents[1] / "releases/bottlenecks-v1.json").read_bytes())["files"]
    docs = files["documents"]
    docs["AllTablesSUP.zip"] = bea["sources"]["bea"]
    for name in ("onet.zip", *(f"{month}23pub.zip" for month in MONTHS)):
        docs[name] = cps[name]
        if cps[name]["sha256"] != old["capacity-180/work/" + name]:
            raise ValueError("Prior release mismatch")
    sha = docs["AllTablesSUP.zip"]["sha256"]
    if old[f"collections/{sha}.zip"] != sha or len(docs) != 19:
        raise ValueError("Unexpected archive")
    return files["directory"], docs


def workbook(folder, name, member, sheet=None):
    from openpyxl import load_workbook

    with ZipFile(folder / name) as archive:
        raw = BytesIO(archive.read(member))
    book = load_workbook(raw, read_only=True, data_only=True)
    try:
        yield from (book[sheet] if sheet else book.active).values
    finally:
        book.close()


def accounts(folder):
    rows = list(
        workbook(
            folder,
            "AllTablesSUP.zip",
            "Use_Tables_Supply-Use_Framework_1997-2023_Summary.xlsx",
            "2023",
        )
    )
    codes = rows[5]
    if rows[3][0] != "2023" or rows[1][0] != "(Millions of dollars)":
        raise ValueError("Wrong BEA year or units")
    labels = {r[0]: r for r in rows[7:]}
    result = {}
    selected = [code for group in BEA.values() for code in group.split()]
    if len(set(selected)) != len(selected):
        raise ValueError("Overlapping industries")
    for key, group in (BEA | {k: k for k in DETAIL} | {"US": "T001"}).items():
        columns = [codes.index(x) for x in group.split()]
        pay, inputs, added, output = (
            sum(labels[tag][i] for i in columns) for tag in ("V001", "T005", "VABAS", "T018")
        )
        if abs(inputs + added - output) > len(columns) or not 0 < pay < output:
            raise ValueError(f"BEA identity failed in {key}")
        result[key] = [pay, inputs, output]
    return result


def occupation_row(data):
    """Keep national/sector totals independent of the sum over published cells."""
    total = data["00-0000"]
    dev = data["15-1252"]
    if not all(isinstance(v, int) and v > 0 for v in total + dev):
        raise ValueError("Missing published total or developer row")
    complete = {
        k: (n, w)
        for k, (n, w) in data.items()
        if k.endswith("-0000") and k != "00-0000" and type(n) is int and type(w) is int
    }
    jobs = total[0] - sum(n for n, w in complete.values())
    pay = total[0] * total[1] - sum(n * w for n, w in complete.values())
    pairs = [complete.get(f"{soc}-0000") for soc in WIDE]
    # Preserve missing cells and a signed rounding/suppression residual for audit.
    return [total, dev, *[list(p) if p else None for p in pairs], [jobs, pay]]


ELEMENTS = ("4.A.3.b.1", "4.A.3.a.2", "4.A.4.a.8")


def ratings(folder):
    """Group O*NET profiles by exact six-digit SOC, without weighting specialties."""
    from bottleneck_data import read_table

    values = defaultdict(dict)
    years = set()
    flagged = set()
    with ZipFile(folder / "onet.zip") as book:
        for row in read_table(book, "work_activities"):
            key = row["Element ID"]
            if row["Scale ID"] != "IM" or key not in ELEMENTS:
                continue
            code = row["O*NET-SOC Code"]
            score = float(row["Data Value"])
            if key in values[code] or not 1 <= score <= 5:
                raise ValueError("Unexpected activity rating")
            values[code][key] = score
            years.add(int(row["Date"][-4:]))
            if row["Recommend Suppress"] == "Y":
                flagged.add(code.split(".")[0])
    profiles = defaultdict(list)
    for code, row in values.items():
        soc = code.split(".")[0]
        if soc not in flagged:
            profiles[soc].append([row[k] for k in ELEMENTS])
    probes = {k: profiles[k] for k in ("15-1252", "23-1011")}
    return profiles, {
        "profiles": len(values),
        "years": [min(years), max(years)],
        "flagged_soc": len(flagged),
        "usable_soc": len(profiles),
        "probes": probes,
    }


def activity_totals(details, profiles):
    """Conserve OEWS detail totals. Never replicate pay across O*NET extensions."""
    totals = {name: [0, 0, 0] for name in ACTIVITY}
    for code, (jobs, wage) in details.items():
        if code not in profiles or not isinstance(jobs, int) or not isinstance(wage, int):
            continue
        scores = profiles[code]
        if not scores:
            raise ValueError("No activity profiles")
        strict = [c >= 4 and h < 3 and p < 3 for c, h, p in scores]
        rules = {
            "rated": True,
            "strict": all(strict),
            "any": any(strict),
            "loose": all(c >= 4 and h < 3 for c, h, p in scores),
            "outside": all(strict) and int(code[:2]) not in WIDE,
            "overlap": all(strict) and int(code[:2]) in CORE,
            "higher": all(c >= 4.25 and h < 3 and p < 3 for c, h, p in scores),
        }
        for key, passes in rules.items():
            if passes:
                totals[key][0] += 1
                totals[key][1] += jobs
                totals[key][2] += jobs * wage
    return totals


def occupations(folder, docs):
    cells = defaultdict(dict)
    details = defaultdict(dict)
    profiles, meta = ratings(folder)
    specs = {
        "national": {"000000": "US"},
        "natsector": {s: s for s in SECTORS},
        "nat3d": {"334000": "334", "524000": "524"},
        "nat3d_owner": {"611000": "611", "622000": "622"},
        "nat4d": {"541100": "5411", "541500": "5415"},
    }
    for table, keys in specs.items():
        stem = "oesm23nat" if table == "national" else "oesm23in4"
        rows = workbook(folder, stem + ".zip", f"{stem}/{table}_M2023_dl.xlsx")
        header = next(rows)
        if [header[i] for i in (4, 7, 8, 10, 11, 18)] != [
            "NAICS",
            "OWN_CODE",
            "OCC_CODE",
            "O_GROUP",
            "TOT_EMP",
            "A_MEAN",
        ]:
            raise ValueError("OEWS schema changed")
        for row in rows:
            k = keys.get(row[4])
            if not k or (table == "nat3d_owner" and row[7] != "5"):
                continue
            if (k in BEA or k in DETAIL) and row[7] != "5":
                raise ValueError(f"Mixed ownership in {k}")
            if row[10] == "detailed":
                if row[8] in details[k]:
                    raise ValueError("Repeated detail")
                details[k][row[8]] = [row[11], row[18]]
            if row[10] not in ("major", "total") and row[8] != "15-1252":
                continue
            if row[8] in cells[k]:
                raise ValueError("Repeated occupation in one industry")
            cells[k][row[8]] = [row[11], row[18]]
    output = {key: occupation_row(data) for key, data in cells.items()}
    for key, name in (("US", "oesm23nat.zip"), ("5415", "oesm23in4.zip")):
        if output[key][0] != docs[name]["probe"]:
            raise ValueError("Wrong OEWS total")
    return {
        "oews": output,
        "ratings": meta,
        "activity": {k: activity_totals(detail, profiles) for k, detail in details.items()},
    }


def responses(raw, month):
    """Census 2023 basic CPS fixed-width layout, 1-based inclusive in the source."""
    for r in raw:
        if len(r.rstrip(b"\r\n")) != 1000 or int(r[15:17]) != month or int(r[17:21]) != 2023:
            raise ValueError("Wrong CPS month or layout")
        if int(r[497:499]) != 1 or int(r[121:123]) < 16:
            continue
        occ, employer = int(r[475:477]), int(r[431:433])
        weight, cents = int(r[602:612]), int(r[526:534])
        hours, allocated, top = int(r[217:219]), int(r[638:640]), int(r[534:535])
        if not (
            int(r[62:64]) in (4, 8)
            and int(r[179:181]) in (1, 2)
            and 1 <= employer <= 5
            and 1 <= occ <= 22
            and weight > 0
            and cents >= 0
            and (hours == -4 or 0 <= hours <= 99)
            and allocated in (0, 1)
            and top in (0, 1)
        ):
            raise ValueError("Invalid outgoing record")
        yield 9 + 2 * occ, int(r[855:859]), weight, cents, hours, allocated, top, employer >= 4


def survey(folder):
    groups = defaultdict(Counter)
    bands = defaultdict(Counter)
    splits = defaultdict(Counter)
    counts = []
    for i, month in enumerate(MONTHS):
        n = 0
        with ZipFile(folder / (month + "23pub.zip")) as archive:
            (name,) = archive.namelist()
            with archive.open(name) as raw:
                for soc, code, weight, cents, hours, allocated, top, private in responses(
                    raw, i + 1
                ):
                    n += 1
                    pay = weight * cents
                    g = groups[soc]
                    g["n"] += 1
                    g["weight"] += weight
                    g["pay"] += pay
                    g["top"] += top
                    g["allocated"] += allocated
                    band = bands[max(k for k in (0, 750, 1500, 2500) if cents >= k * 100)]
                    band["n"] += 1
                    for name, included in (
                        ("all", True),
                        ("core", soc in CORE),
                        ("wide", soc in WIDE),
                    ):
                        if included:
                            band[name] += weight
                            band[name + "_pay"] += pay
                    if hours > 0:
                        g["known"] += 1
                        g["hours"] += weight * hours
                        g["same_pay"] += pay
                    # Main-job industry codes, without an employer reclassification.
                    samples = ["all", "cap", f"Q{i // 3 + 1}"]
                    if not allocated:
                        samples.append("reported")
                    if private:
                        samples.append("private")
                    if not top:
                        samples.append("uncensored")
                    for sector in ("US", {7270: "5411", 7380: "5415"}.get(code)):
                        if not sector:
                            continue
                        for version in samples:
                            value = weight * min(cents, 288461) if version == "cap" else pay
                            s = splits[sector, version]
                            s["n"] += 1
                            s["weight"] += weight
                            s["pay"] += value
                            if soc in CORE:
                                s["core"] += value
                            if soc in WIDE:
                                s["wide"] += value
        if not n:
            raise ValueError("Empty earnings sample")
        counts.append(n)
    # Round after summing. PWORWGT has four implied decimals, PTERNWA two.
    by_occ = {
        str(k): [
            s["n"],
            round(s["weight"] / 120000),
            round(s["pay"] / 12000000),
            s["known"],
            round(s["hours"] / 120000),
            round(s["same_pay"] / 12000000),
            s["allocated"],
            s["top"],
        ]
        for k, s in sorted(groups.items())
    }
    split = {
        f"{k}.{v}": [
            s["n"],
            round(s["weight"] / 10000),
            *[round(s[col] / 1000000) for col in ("pay", "core", "wide")],
        ]
        for (k, v), s in sorted(splits.items())
    }
    earnings = {
        str(k): [
            s["n"],
            *[round(s[name] / 120000) for name in ("all", "core", "wide")],
            *[round(s[name] / 12000000) for name in ("all_pay", "core_pay", "wide_pay")],
        ]
        for k, s in sorted(bands.items())
    }
    return {"months": counts, "occupation": by_occ, "split": split, "bands": earnings}


def extract(root):
    # Direct script invocations do not put the lab's shared data package on sys.path.
    if str(HERE.parents[1]) not in sys.path:
        sys.path.insert(0, str(HERE.parents[1]))
    from bottleneck_data import verify

    directory, docs = inventory()
    folder = root / directory
    verify(folder, docs)
    return {"bea": accounts(folder), "cps": survey(folder), **occupations(folder, docs)}
