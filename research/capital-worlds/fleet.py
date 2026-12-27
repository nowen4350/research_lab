"""Build the physical US–China comparison from reviewed series and published totals."""

import hashlib
import re
from pathlib import Path

from pypdf import PdfReader

from data.evidence import anchors, archived

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "fleet-evidence.json"
COUNTRIES = ("CN", "US")


def check_evidence(root, documents):
    """An exact digest fixes the picture. The transcriptions remain human judgments."""
    passages = panels = 0
    for filename, rec in documents.items():
        path = archived(root / "robot-worlds/work", Path(filename).stem, rec)
        if path.name != filename:
            raise ValueError(f"Different file type for {filename}")
        anchors(path, rec, compact=True)
        passages += len(rec["checks"])
        if "panels" in rec:
            pages = PdfReader(path).pages
            for plot in rec["panels"]:
                obj = pages[plot["page"] - 1]["/Resources"]["/XObject"][plot["image"]]
                if obj["/Subtype"] != "/Image" or (
                    hashlib.sha256(obj.get_data()).hexdigest() != plot["sha256"]
                ):
                    raise ValueError(f"Changed chart in {filename}")
                panels += 1
    if (len(documents), passages, panels) != (37, 122, 7):
        raise ValueError("Recheck evidence coverage")
    print(f"Matched {len(documents)} documents, {passages} passages and {panels} chart images.")


def observed(docs):
    """Keep units and denominators explicit. Use the same fields on both replay routes."""

    def extract(filename, pattern):
        text = " ".join(c["text"] for c in docs[filename]["checks"])
        found = list(re.finditer(pattern, text, flags=re.I))
        if len(found) != 1:
            raise ValueError(f"Expected one match for {pattern} in {filename}")
        return [int(v.replace(",", "").replace(".", "")) for v in found[0].groups()]

    annual = [p for f in ("slides25.pdf", "slides.pdf") for p in docs[f]["panels"]]
    years, sectors = {}, {c: {} for c in COUNTRIES}
    for panel in annual:
        country = panel["country"]
        for key, row in panel["series"].items():
            if any(type(x) is not int or x <= 0 for x in row):
                raise ValueError("Expected positive integer counts")
            if panel["units"] == "2023–25 units":
                if len(row) != 3 or key in sectors[country]:
                    raise ValueError("Check sector labels")
                sectors[country][key] = row
            elif panel["units"] == "2014–24 thousands":
                if len(row) != 11 or key in years:
                    raise ValueError("Check earlier chart")
                years[key] = list(row)
            elif panel["units"] == "2015–25 thousands":
                if len(row) != 11 or years[key][1:] != row[:-1]:
                    raise ValueError("Years in common do not match")
                years[key].append(row[-1])
            else:
                raise ValueError("Unrecognized chart units")
    if sorted(years) != ["CN", "CN_domestic", "CN_foreign", "US"]:
        raise ValueError("Expected both countries and the Chinese supply split")
    recent = {}
    for c in COUNTRIES:
        keys = ("general", "electrical", "auto") if c == "CN" else tuple(sectors[c])
        recent[c] = [sum(sectors[c][key][j] for key in keys) for j in range(3)]
        if any(abs(a - 1000 * k) > 500 for a, k in zip(recent[c], years[c][-3:], strict=True)):
            raise ValueError("Exact industry counts disagree with the rounded country series")
    if [recent[c][-1] for c in COUNTRIES] != [
        *extract("wr26.pdf", r"(354,\d+) units"),
        *extract("wr26.pdf", r"(38,\d+) units"),
    ] or recent["CN"][0] != extract("wr24cn.pdf", r"([\d,]+) units in 2023")[0]:
        raise ValueError("Reconcile national installation counts")
    # A second source for the same statistic must agree under its printed rounding.
    for country, doc, patterns in [
        (
            "CN",
            "cn26.pdf",
            {
                "auto": r"(78,9\d+) units",
                "metal": r"(78,7\d+) units",
                "electrical": r"(96,\d+) units",
            },
        ),
        (
            "US",
            "us26.pdf",
            {"auto": r"(13,\d+) industrial", "metal": r"with (3,\d+)", "food": r"(2,\d+) units"},
        ),
    ]:
        for k, pat in patterns.items():
            if abs(extract(doc, pat)[0] - sectors[country][k][-1]) > 50:
                raise ValueError("Sector total inconsistent with country release")
    if [round(sectors["CN"][k][-1] / 100) for k in ["electrical", "auto", "metal"]] != extract(
        "cn26zh.pdf", r"(\d\.\d\d)万台 (\d\.\d\d)万台 (\d\.\d\d)万台"
    ):
        raise ValueError("Check conversion of ten thousands in translation")
    # IFR stock estimates republished by JARA on 16 October 2026.
    series = r" ".join([r"([0-9,]+)"] * 4).replace(") (", r") [0-9.]+% (")
    stock = {
        k: extract("jara25.pdf", prefix + " " + series)
        for k, prefix in (("CN", "中国"), ("US", "アメリカ"))
    }
    if (
        stock["CN"][1] != extract("wr24cn.pdf", r"([\d,]+) industrial robots")[0]
        or (stock["CN"][2] != extract("wr25.pdf", r"([\d,]+) units represented")[0])
        or abs(stock["US"][2] - extract("ifr-aa24.pdf", r"(393,\d+) industrial")[0]) > 50
    ):
        raise ValueError("Earlier stock totals changed")
    people = extract("census2.html", r"manufacturing (\d+\.\d) \d+\.\d (\d+\.\d)")
    if people != extract("census2zh.html", r"制造业 (\d+\.\d) (\d+\.\d)"):
        raise ValueError("Chinese census translations differ")
    if people[0] != extract("census3.html", r"(\d+\.\d+) million")[0] + 1:
        raise ValueError("Review the separate enterprise and legal-entity population")
    density = {}
    for label, doc, pat in [
        ("2023_original", "ifr-dens23.html", r"(\d+) robots per .*?reached (\d+) units"),
        ("2024_revised", "ifrdensity24.html", r"(\d+) robots for every .*? (\d+) units per"),
        ("2025", "dens26.html", r"(\d+) units per .*? (\d+) units per"),
    ]:
        rates = extract(doc, pat)
        density[label] = dict(
            zip(COUNTRIES, rates[::-1] if label == "2025" else rates, strict=True)
        )
    if list(density["2025"].values())[::-1] != extract(
        "ifr-dens25-de.pdf", r"(\d+) Einheiten (\d+) Einheiten"
    ):
        raise ValueError("Check the November press release")
    output = extract("cnprod25pre.html", r"90116 14.7 (\d+) 28.0")[0]
    if output // 1000 != extract("cnprod25.html", r"sets (\d+\.\d) 28.0")[0]:
        raise ValueError("Review national production release")
    vehicles = {
        "CN": extract("vehicle25.pdf", r"(30,[\d,]+) (31,[\d,]+) (34,[\d,]+)"),
        "US": extract("vehicle25.pdf", r"(10,[\d,]+) (10,[\d,]+) (10,[\d,]+)"),
    }
    return {
        "annual_thousands": years,
        "stock_2022_25": stock,
        "sectors_2023_25": sectors,
        "installs_2023_25": recent,
        "vehicles_2023_25": vehicles,
        "vehicle_checks": {
            "CN": extract("cnprod25pre.html", r"-2.8 (\d+\.\d) 9.8")[0] * 1000,
            "US": extract("g17-25.pdf", r"total (\d+\.\d+) 9.97")[0] * 10_000,
        },
        "density": density,
        "china_density_growth_2024": extract("ifrdensity24.html", r"increase of (\d+)%")[0],
        "china_produced_sets": output,
        "china_workers_thousands": people,
    }


def describe(inputs):
    s, r, v, o = (
        inputs[key]
        for key in ("stock_2022_25", "installs_2023_25", "vehicles_2023_25", "sectors_2023_25")
    )
    # Rates per 10,000. The census reports employees in thousands here.
    workers = inputs["china_workers_thousands"]
    rates = inputs["density"]
    den = rates["2024_revised"]["CN"]
    growth = inputs["china_density_growth_2024"]
    retro = [100 * (den + off) / (100 + growth - off) for off in (-0.5, 0.5)]
    motor = []
    for j in range(3):
        share = {c: o[c]["auto"][j] * 1e6 / v[c][j] for c in COUNTRIES}
        bound = (o["US"]["auto"][j] + o["US"]["unknown"][j]) * 1e6 / v["US"][j]
        motor.append(
            {
                "year": 2023 + j,
                "per_million": {k: round(z, 2) for k, z in share.items()},
                "ratio": round(share["CN"] / share["US"], 5),
                "ratio_if_all_unknown_us_auto": round(share["CN"] / bound, 5),
            }
        )

    def ratio(a, b):
        return round(a / b, 5)

    change = r["US"][-1] - r["US"][-2]
    residual = o["US"]["unknown"][-1] - o["US"]["unknown"][-2]
    return {
        "stock_ratio": ratio(s["CN"][-1], s["US"][-1]),
        "addition_ratio": ratio(r["CN"][-1], r["US"][-1]),
        "net_additions": {c: s[c][-1] - s[c][-2] for c in COUNTRIES},
        "implied_exits": {c: s[c][-2] + r[c][-1] - s[c][-1] for c in COUNTRIES},
        "density_ratio": ratio(rates["2025"]["CN"], rates["2025"]["US"]),
        "implied_old_denominator_millions": ratio(s["CN"][1], rates["2023_original"]["CN"] * 100),
        "census_legal_entities": ratio(s["CN"][1] * 10, workers[0]),
        "census_both": ratio(s["CN"][1] * 10, sum(workers)),
        "implied_prior_rate_interval": [round(x, 5) for x in retro],
        "china_2023_implied": ratio(den * 100, 100 + growth),
        "sector_ratios": {
            key: ratio(o["CN"][key][-1], o["US"][key][-1])
            for key in ("metal", "electrical", "auto", "food", "plastic")
        },
        "unassigned_us_change": [residual, change],
        "auto": motor,
        "auto_checks_ratio": ratio(
            o["CN"]["auto"][-1] * inputs["vehicle_checks"]["US"],
            o["US"]["auto"][-1] * inputs["vehicle_checks"]["CN"],
        ),
    }
