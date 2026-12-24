"""Match Chinese data-center siting rules to a public register of energy-review decisions."""

import argparse
import hashlib
import json
import re
import sys
import zipfile
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from html import unescape
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
try:
    from data.evidence import anchors, archived, read
finally:
    del sys.path[0]

UNIT = Decimal("2.5")  # Kilowatts per standard rack in the 2021 notice and 2022 opinions.
LARGE = 3000  # The 2022 opinions call this size or more large.
ZONES = {"Guangzhou", "Shenzhen"}  # Named beside Shaoguan in the March 2024 plan.
SMALL = 1000  # The 2021 notice exempts edge projects of at most this size.
SITES = "数据中心|智算|算力|云计算|机房|超算"
FRESH = timedelta(days=366)
KINDS = {"new", "expansion", "upgrade", "relocation", "revision", "amendment"}
BEIJING = timezone(timedelta(hours=8))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def power(cabinets):
    return sum(n * Decimal(kw) for n, kw in cabinets)


def day(text):
    return date.fromisoformat(text)


def plain(text):
    text = re.sub(r"(?s)<(script|style).*?</\1>", "", text)
    return re.sub(r"\s+", "", unescape(re.sub(r"(?s)<[^>]+>", "", text)))


def same(title):
    return re.sub(r'[\s（）()“”"]', "", title)


def validate(doc):
    rows = doc["decisions"]
    require(len({r["id"] for r in rows}) == len(rows), "Duplicate decision")
    require(rows == sorted(rows, key=lambda r: r["date"]), "Decisions out of order")
    for row in rows:
        require(row["kind"] in KINDS, f"Unknown kind {row['id']}")
        require(day(row["date"]) <= day(doc["captured"]), f"Future decision {row['id']}")
        if "cabinets" in row:
            standard = power(row["cabinets"]) / UNIT
            # Shantou prints 18,160 for 18,159.2.
            require(abs(standard - Decimal(str(row["racks"]))) < 1, f"Power {row['id']}")
        require((row["racks"] is None) == (row["racks_text"] is None), f"Racks {row['id']}")
    cities = {r["city"] for r in doc["cities_2019"]}
    require(len(cities) == len(doc["cities_2019"]) == 21, "Expected 21 cities")
    require({r["city"] for r in rows} <= cities, "Decision outside the city table")
    ids = {r["id"] for r in rows}
    for case in doc["enforcement"]:
        require(case["source"] in doc["sources"], f"Missing source for {case['project']}")
        require(case.get("later_decision") in ids | {None}, f"Broken link {case['project']}")
        if "cabinets" in case:
            standard = power(case["cabinets"]) / UNIT
            require(int(standard) == case["observed"], f"Racks {case['project']}")
    require({w["decision"] for w in doc["watch"]} <= ids, "Watch entry without a decision")


def between(rows, start, end):
    return [r for r in rows if start <= day(r["date"]) <= end]


def is_large(row):
    return row["racks"] is not None and row["racks"] >= LARGE


def matched(decision, observed):
    """An occupancy reading counts only if it predates the decision by at most a year."""
    return timedelta(0) <= day(decision) - day(observed) <= FRESH


def gap(rows, observed):
    return min((day(r["date"]) - day(observed)).days for r in rows)


def weighted(rows):
    racks = sum(r["racks"] for r in rows)
    return sum(r["racks"] * Decimal(r["occupancy_percent"]) for r in rows) / racks


def extra_racks(row, threshold):
    """Fewest more occupied racks needed to reach a threshold with the total held fixed."""
    need = Decimal(threshold) * row["racks"] / 100
    used = round(row["racks"] * Decimal(row["occupancy_percent"]) / 100)
    return max(0, int(need.to_integral_value("ROUND_CEILING")) - used)


def results(doc):
    validate(doc)
    rows = doc["decisions"]
    pause = between(rows, day("2021-04-25"), day("2022-12-31"))
    late = between(rows, day("2023-01-06"), day(doc["captured"]))
    window = [r for r in late if r["date"] < "2026"]
    recent = [r for r in late if r["date"] >= "2026"]
    national = [r for r in between(rows, day("2024-07-23"), day(doc["captured"])) if is_large(r)]
    city = {r["city"]: r for r in doc["cities_2019"]}
    low = [r for r in national if Decimal(city[r["city"]]["occupancy_percent"]) < 50]
    delta = "Guangzhou Shenzhen Zhuhai Foshan Huizhou Dongguan Zhongshan Jiangmen Zhaoqing"
    core = [r for r in city.values() if r["city"] in delta.split()]
    rest = [r for r in city.values() if r["city"] not in delta.split()]
    cases = doc["enforcement"]
    (shenyu,) = (c for c in cases if c["source"] == "case-shenzhen")
    require(
        shenyu["electricity_year"] == 2022 and shenyu["inspection_date"] == "2023-12-11",
        "Check dates for Shenyu before comparing",
    )
    shenyu_kwh = shenyu["electricity_10000_kwh"] * 10_000
    near = next(r for r in rows if r["racks"] == 2990)
    return {
        "decisions": len(rows),
        "by_year": dict(Counter(r["date"][:4] for r in rows)),
        "pause": {
            "all": len(pause),
            "over_1000_racks": sum(r["racks"] > SMALL for r in pause),
            "kinds": dict(Counter(r["kind"] for r in pause)),
            "first": pause[0]["date"],
            "days_to_first": (day(pause[0]["date"]) - day("2021-04-25")).days,
            "in_shaoguan": sum(r["city"] == "Shaoguan" for r in pause),
        },
        "province_70_percent": {
            "decisions_2023_2025": len(window),
            "matched": sum(matched(r["date"], "2020-12-31") for r in window),
            "youngest_reading_days": gap(window, "2020-12-31"),
        },
        "cluster_rule": {
            period: {
                "all": len(group),
                "in_shaoguan": sum(r["city"] == "Shaoguan" for r in group),
                "large_elsewhere": dict(
                    Counter(r["kind"] for r in group if is_large(r) and r["city"] != "Shaoguan")
                ),
                "small_elsewhere": sum(not is_large(r) and r["city"] != "Shaoguan" for r in group),
            }
            for period, group in (("2023-2025", window), ("2026", recent))
        },
        "projects_2026": {
            "amendments": sum(r["kind"] == "amendment" for r in recent),
            "buildings": dict(Counter(r["building"] for r in recent)),
            "in_2024_zones": sum(r["city"] in ZONES for r in recent),
            "outside_zones": [r["name"] for r in recent if r["city"] not in ZONES],
            "named_in_november_plan": sum("plan_2030_text" in r for r in recent),
            "under_3000_physical_cabinets": sorted(
                sum(n for n, _ in r["cabinets"])
                for r in recent
                if sum(n for n, _ in r["cabinets"]) < LARGE
            ),
            "smallest_standard_racks": min(r["racks"] for r in recent),
        },
        "size_limit": {
            "limit_kw": int(LARGE * UNIT),
            "guangzhou_kw": int(power(near["cabinets"])),
            "guangzhou_cabinets": sum(n for n, _ in near["cabinets"]),
            "short_kw": int(LARGE * UNIT - power(near["cabinets"])),
        },
        "city_50_percent": {
            "large_decisions": len(national),
            "matched": sum(matched(r["date"], "2019-12-31") for r in national),
            "youngest_reading_days": gap(national, "2019-12-31"),
            "below_50_in_2019": [r["name"] for r in low],
            "racks_to_reach_50": {r["city"]: extra_racks(city[r["city"]], 50) for r in low},
        },
        "city_table": {
            "racks": sum(r["racks"] for r in city.values()),
            "province": str(round(weighted(city.values()), 2)),
            "delta": str(round(weighted(core), 2)),
            "elsewhere": str(round(weighted(rest), 2)),
            "below_60": sum(Decimal(r["occupancy_percent"]) < 60 for r in city.values()),
        },
        "enforcement": {
            "shenyu_2022_kwh": shenyu_kwh,
            "shenyu_2022_mean_kw": round(shenyu_kwh / 8760),
            "shenyu_2023_rated_kw": int(power(shenyu["cabinets"])),
            "projects": len(cases),
            "violations": sum(c["finding"] == "violation" for c in cases),
            "operating": sum(c["observed_kind"] == "operating" for c in cases),
            "later_approved": sum("later_decision" in c for c in cases),
            "operating_to_approved": {
                c["project"]: round(c["observed"] / c["approved"], 1)
                for c in cases
                if c["observed_kind"] == "operating" and c["approved"]
            },
        },
    }


def pack(root, name, record):
    path = root / name
    blob = path.read_bytes()
    require(
        len(blob) == record["bytes"] and hashlib.sha256(blob).hexdigest() == record["sha256"],
        f"Changed input {name}",
    )
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n).decode("utf-8", "replace") for n in z.namelist()}


def screen(pages, pattern):
    return {int(n.split(".")[0]) for n, text in pages.items() if re.search(pattern, plain(text))}


def register(root, doc):
    """Rebuild both populations and check each selected row against its page."""
    packs = {n: pack(root, n, record) for n, record in doc["archives"].items()}
    pages = [json.loads(t) for t in packs["gd-register.zip"].values()]
    listed = {a["id"]: a for page in pages for a in page["articles"]}
    totals = {page["total"] for page in pages}
    require(totals == {len(listed)}, "Guangdong listing is incomplete")
    shown = {page["classify"]["post_count"] for page in pages}
    texts = packs["gd-pages.zip"]
    require({int(n.split(".")[0]) for n in texts} == set(listed), "Missing Guangdong page")
    hits = screen(texts, doc["screen"])
    chosen = {r["id"] for r in doc["decisions"]}
    require(hits == chosen | {int(i) for i in doc["excluded"]}, "The full-text screen changed")
    wide = screen(texts, doc["wide_screen"])
    require(wide - chosen == {int(i) for i in doc["wide_excluded"]}, "The wide screen changed")
    chinese = {r["city"]: r["chinese"] for r in doc["cities_2019"]}
    counters = [json.loads(t) for t in packs["gd-counters.zip"].values()]
    require({c["total"] for c in counters} == {len(listed)}, "Category totals differ")
    refused = 0
    for text in texts.values():
        body = plain(text)
        require("同意" in body or "审查意见" in body, "Page without a decision")
        refused += bool(re.search("不同意|不予通过|不予批准|不予同意", body))
    advice = latency = inferred = 0
    later = plain((root / "plan-2030.html").read_text(encoding="utf-8"))
    for row in doc["decisions"]:
        item, body = listed[row["id"]], plain(texts[f"{row['id']}.html"])
        when = datetime.fromtimestamp(item["date"], BEIJING).date().isoformat()
        number = item["document_number"].replace(" ", "")
        require(
            (when, number, item["title"]) == (row["date"], row["document"], row["title"]),
            f"Changed listing {row['id']}",
        )
        require("原则同意" in body, f"No approval text {row['id']}")
        require(row["racks_text"] is None or row["racks_text"] in body, f"Racks {row['id']}")
        if row["racks_text"]:
            number, wan = re.search(r"([\d.]+)(万?)", row["racks_text"]).groups()
            value = Decimal(number) * (10000 if wan else 1)
            require(value == Decimal(str(row["racks"])), f"Rack count {row['id']}")
        advice += "上架率" in body
        latency += row["date"] >= "2026" and "时延" in body
        inferred += chinese[row["city"]] not in body
        require(row.get("building_text", "") in body, f"Building {row['id']}")
        require(row.get("plan_2030_text", "") in later, f"Plan {row['id']}")
        require(("变更" in row["title"]) == (row["kind"] == "amendment"), f"Kind {row['id']}")
    for item in doc["watch"]:
        require(item["text"] in plain(texts[f"{item['decision']}.html"]), "Changed due date")

    # The bureau's notice board is a second listing with its own pages and post numbers.
    notices = {}
    for text in packs["gd-notices.zip"].values():
        links = re.findall(r'title="([^"]*)"\s+href="([^"]*post_\d+\.html)"', text)
        notices |= {url: title for title, url in links}
    posted = {same(t) for t in notices.values() if "审查意见" in t and "办法" not in t}
    titles = {same(a["title"]) for a in listed.values()}

    quiet = [
        a
        for a in listed.values()
        if "2021-04-25"
        <= datetime.fromtimestamp(a["date"], BEIJING).date().isoformat()
        < "2022-05-24"
    ]
    fujian = {}
    for text in packs["fj-register.zip"].values():
        page = json.loads(text, strict=False)
        fujian |= {a["docid"]: a for a in page["docs"] if a.get("docid")}
        require(int(page["count"]) == 1827, "Fujian count changed")
    require(len(fujian) == 1827, "Fujian listing is incomplete")
    energy = [a for a in fujian.values() if "节能" in a["title"]]
    recent = {int(a["docid"]) for a in energy if a["pubdate"] >= "2019"}
    sites = packs["fj-pages.zip"]
    require({int(n.split(".")[0]) for n in sites} == recent, "Missing Fujian page")
    found = screen(sites, doc["screen"])
    require(found == {r["id"] for r in doc["fujian_decisions"]}, "Fujian screen changed")
    site = {}
    for text in packs["fj-all.zip"].values():
        page = json.loads(text, strict=False)
        site |= {a["docid"]: a for a in page["docs"] if a.get("docid")}
    require(min(a["pubdate"] for a in site.values()) < "2025-11-21", "Site listing too short")
    wide = [a["title"] for a in site.values() if a["pubdate"][:10] >= "2025-11-21"]
    after = [a for a in fujian.values() if a["pubdate"][:10] >= "2025-11-21"]
    return {
        "guangdong_entries": len(listed),
        "guangdong_counter": max(shown),
        "guangdong_subcategory_counter": min(c["classify"]["post_count"] for c in counters),
        "wide_screen_rejected": len(doc["wide_excluded"]),
        "cities_inferred": inferred,
        "latency_in_2026_decisions": latency,
        "guangdong_energy_titles": sum("节能" in a["title"] for a in listed.values()),
        "guangdong_refusals": refused,
        "guangdong_reviews_before_first_pause_approval": len(quiet),
        "notice_board_entries": len(notices),
        "notice_board_decisions": len(posted),
        "notice_board_only": len(posted - titles),
        "occupancy_in_decisions": advice,
        "fujian_entries": len(fujian),
        "fujian_energy_since_2019": len(recent),
        "fujian_last_energy_review": max(a["pubdate"][:10] for a in energy),
        "fujian_all_columns_after_rule": len(wide),
        "fujian_all_columns_data_centers": sum(bool(re.search(SITES, t)) for t in wide),
        "fujian_all_columns_energy_reviews": sum(
            bool(re.search("节能审查|节能报告", t)) for t in wide
        ),
        "fujian_after_rule": len(after),
        "fujian_energy_after_rule": sum("节能" in a["title"] for a in after),
    }


def check(root, doc):
    for key, record in doc["sources"].items():
        anchors(archived(root, key, record), record, compact=True)
    return register(root, doc)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, help="verify the private archive")
    args = parser.parse_args()
    doc = read(HERE / "china.json")
    saved = read(HERE / "china-results.json")
    value = results(doc)
    require(value == saved["results"], "Recomputed results differ from china-results.json")
    print(json.dumps(value, ensure_ascii=False, indent=1))
    if args.check:
        found = check(args.check, doc)
        require(found == saved["registers"], f"Register results differ {found}")
        print(json.dumps(found, indent=1))
        print(f"Checked {len(doc['sources'])} documents and {len(doc['archives'])} archives")


if __name__ == "__main__":
    main()
