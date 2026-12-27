"""Replay the steel allocation bounds. Network-free, with optional archived source checks."""

import argparse
import hashlib
import html
import io
import json
import math
import re
import zipfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
LEDGER = HERE / "steelgraph-files.json"
RECORD = HERE / "steelgraph.json"
NET_TON = 0.90718474  # metric tonnes
# Reviewed site-to-report crosswalk. A site is counted once, including when owners repeat.
# The US mini mill comparison pools Big River 1 and 2 on the issuer side.
US = {
    "Gary": (1567144, "Gary Works"),
    "Mon Valley": (1567142, "Edgar Thomson"),
    "Granite City": (1567145, "Granite City"),
    "Great Lakes": (1567313, "Great Lakes"),
    "Mini Mill": (1567109, "Big River"),
    "Tubular": (1567143, "Fairfield"),
}
CN = {
    "Baoshan": (32440567, "Baoshan Iron and Steel Co Ltd Headquarters"),
    "Qingshan": (1566560, "Wuhan Iron and Steel Co Ltd"),
    "Dongshan": (1566499, "Baosteel Zhanjiang"),
    "Meishan": (1566601, "Shanghai Meishan"),
}
SITES = {"USA": US, "CHN": CN}
EPA = {
    "Gary": (1000418, "Gary Works"),
    "Mon Valley": (1000233, "Edgar Thomson"),
    "Granite City": (1006041, "GRANITE CITY"),
    "Mini Mill": (1012997, "Big River Steel"),
    "Tubular": (1000159, "Fairfield Works"),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def project(payload):
    """Canonical private API input. No imagery links or lists of owner names."""
    selected = {i for sites in SITES.values() for i, _ in sites.values()}
    rows = []
    for a in payload["assets"]:
        row = {
            k: a[k]
            for k in ("Id", "NativeId", "Country", "Sector", "AssetType", "EmissionsSummary")
        }
        row["point"] = a["Centroid"]["Geometry"]
        row["owners"] = sorted(o["CompanyId"] for o in a["Owners"] or [])
        if row["Id"] in selected:
            row["Name"] = a["Name"]
        rows.append(row)
    return (
        json.dumps(sorted(rows, key=lambda x: x["Id"]), sort_keys=True, separators=(",", ":"))
        + "\n"
    )


def rollup(rows, country, selected):
    """Count the source nodes before following the many-to-many ownership edges."""
    require(0 < len(rows) < 1000, "empty or potentially truncated page")
    wanted = {i: (label, marker) for label, (i, marker) in selected.items()}
    require(len(wanted) == len(selected), "one allocation per asset")
    for key in ("Id", "NativeId"):
        require(len({a[key] for a in rows}) == len(rows), f"duplicate {key}")
    sites, routes, owners = {}, {}, Counter()
    unowned = joint = output = co2 = 0
    for a in rows:
        require(a["Country"] == country and a["Sector"] == "iron-and-steel", "boundary")
        require(len(set(a["owners"])) == len(a["owners"]), "duplicate owner edge")
        (obs,) = a["EmissionsSummary"]
        require(
            obs["Gas"] == "co2"
            and obs["ActivityUnits"] == "t of steel"
            and obs["EmissionsFactorUnits"] == "t of CO2 per t of steel",
            "wrong units",
        )
        q, e, f = obs["Activity"], obs["EmissionsQuantity"], obs["EmissionsFactor"]
        require(
            q >= 0
            and e >= 0
            and math.isfinite(e)
            and (f is not None or q == 0)
            and math.isclose(q * (f or 0), e, rel_tol=1e-10, abs_tol=1e-6),
            "factor identity",
        )
        output += q
        co2 += e
        owners.update(a["owners"])
        if not a["owners"]:
            unowned += q
        if len(a["owners"]) > 1:
            joint += q
        route = ",".join(sorted(a["AssetType"].split(",")))
        totals = routes.setdefault(route, [0, 0, 0, 0])
        totals[0] += 1
        totals[1] += q > 0
        totals[2] += q
        totals[3] += e
        if a["Id"] in wanted:
            label, marker = wanted[a["Id"]]
            require(marker in a["Name"], f"unreviewed site change: {label}")
            sites[label] = dict(
                asset=a["Id"], owners=a["owners"], route=route, steel_t=round(q), co2_t=round(e)
            )
    require(set(sites) == set(selected), "missing site")
    counts = Counter(len(a["owners"]) for a in rows)
    return dict(
        sites=sites,
        routes={k: list(map(round, v)) for k, v in sorted(routes.items())},
        steel_t=round(output),
        co2_t=round(co2),
        points=len({tuple(r["point"]) for r in rows}),
        positive_points=len(
            {tuple(r["point"]) for r in rows if r["EmissionsSummary"][0]["Activity"] > 0}
        ),
        distinct_owner_ids=len(owners),
        repeated_owner_ids=sum(n > 1 for n in owners.values()),
        owner_edges=sum(owners.values()),
        no_owner=counts[0],
        no_owner_t=round(unowned),
        multi_owner=len(rows) - counts[0] - counts[1],
        multi_owner_t=round(joint),
    )


def read_epa(path):
    from openpyxl import load_workbook

    with zipfile.ZipFile(path) as archive:
        book = load_workbook(
            io.BytesIO(archive.read("ghgp_data_2023.xlsx")), read_only=True, data_only=True
        )
    rows = book["Direct Point Emitters"].iter_rows(min_row=4, max_col=15, values_only=True)
    header = next(rows)
    require(
        header[0] == "Facility Id" and header[14].strip() == "CO2 emissions (non-biogenic)",
        "EPA columns",
    )
    by_id = {i: (label, name) for label, (i, name) in EPA.items()}
    found = {}
    for row in rows:
        if row[0] in by_id:
            label, name = by_id[row[0]]
            require(name in row[2] and label not in found and row[14] > 0, "EPA site")
            found[label] = row[14]
    book.close()
    require(found.keys() == EPA.keys(), "incomplete EPA match")
    return found


def page(reader, number, *checks):
    text = " ".join(reader.pages[number - 1].extract_text().split())
    for phrase in checks:
        require(phrase in text, f"page {number} missing {phrase}")
    return text


def values(text, pattern):
    (match,) = re.finditer(pattern, text)
    return [float(x.replace(",", "").replace(" ", "")) if x != "—" else 0 for x in match.groups()]


def reports(folder):
    from pypdf import PdfReader

    method = PdfReader(folder / "method.pdf")
    for n, phrase in [
        (4, "500,000 tonnes"),
        (6, "provincial crude steel output"),
        (10, "historical WSA production"),
        (11, "calibrated to national or provincial"),
        (13, "Gary Works reported"),
        (15, "not the sum of asset-level emissions"),
    ]:
        page(method, n, phrase)
    us = PdfReader(folder / "ussteel.pdf")
    page(us, 14, "25.4 million net tons")
    page(us, 15, "Big River 2", "first coil in October 2024")
    page(
        us,
        24,
        "Edgar Thompson",
        "permanently idled in December",
        "November 2023",
        "indefinitely idled",
    )
    page(us, 25, "Big River Steel 2", "Fairfield Tubular Operations", "Slovakia")
    summary = page(
        us, 126, "(Thousands of tons, unless otherwise noted) 2024 2023", "Raw Steel Production"
    )
    production = {
        name: values(summary, name + r"(?:, [A-Z]{2}| facility) ([\d,]+|—) ([\d,]+|—) ")
        for name in US
    }
    world = values(summary, r"Tubular facility (?:[\d,]+ ){5}Total ([\d,]+) ([\d,]+)")
    sk = values(summary, r"Košice ([\d,]+) ([\d,]+)")
    ghg = PdfReader(folder / "ussghg.pdf")
    total = values(page(ghg, 117), r"Scope 1 — Total Corporation N/A N/A ([\d.]+)")[0]
    seg = page(ghg, 118, "North America Integrated includes", "Fairfield Works EAF").split(
        "2024 Integrated"
    )[1]
    scope1 = values(seg, r"raw steel ([\d.]+).*?raw steel ([\d.]+).*?raw steel ([\d.]+)")
    cn = PdfReader(folder / "baocn.pdf")
    page(cn, 5, "青山基地为武汉钢铁有限公司", "梅山基地为上海梅")
    capacity, quantity = values(page(cn, 21), r"钢 ([\d,]+) ([\d,]+) 97%")
    nox = {}
    for n, labels in [(59, ("Baoshan", "Qingshan")), (60, ("Dongshan", "Meishan"))]:
        rows = re.findall(r"氮氧化物 (?:\d+ )?([\d.]+) [\d.]+(?= |$)", page(cn, n, "2024年许可"))
        nox.update(zip(labels, map(float, rows), strict=True))
    parent = values(
        page(cn, 131), r"中国宝武直接加间接合计持有 [\d,]+ 股，占总股本持股比例为 ([\d.]+)%"
    )[0]
    mei = values(page(cn, 226), r"南京市 制造业 ([\d.]+) 同一控制")[0]
    sub = page(cn, 227)
    stakes = {
        "Baoshan": 100,
        "Qingshan": values(sub, r"武汉市 制造业 (\d+) 同一控制")[0],
        "Dongshan": values(sub, r"湛江市 制造业 (\d+) 同一控制")[0],
        "Meishan": mei,
    }
    sustainability = PdfReader(folder / "baoghg.pdf")
    four = page(sustainability, 80).split("钢铁四基地温室气体排放")[1]
    pattern = (
        r"10,593 10,781 ([\d,]+).*?10,293 10,569 ([\d,]+).*?300 213 (-?\d+)"
        r".*?2\.08 2\.04 ([\d.]+)"
    )
    ghgs = {
        "p40": values(page(sustainability, 40, "四基地温室气体排放量"), pattern),
        "p80": values(four, pattern),
    }
    return dict(
        US_kt_net_2024_2023=production,
        US_Kosice_kt_net_2024_2023=sk,
        US_world_kt_net_2024_2023=world,
        US_scope1_corporate_Mt=total,
        US_scope1_intensities=scope1,
        EPA_CO2_t_2023=read_epa(folder / "epa.zip"),
        CN_capacity_output_10kt=[capacity, quantity],
        CN_four_bases_ghg=ghgs,
        CN_nox_t=nox,
        CN_issuer_pct=stakes,
        Baowu_pct=parent,
    )


def extract(root, docs):
    folder = root / "steelgraph/v1"
    require({f.name for f in folder.iterdir()} == set(docs), "input inventory mismatch")
    for name, spec in docs.items():
        path = folder / name
        with path.open("rb") as f:
            require(
                path.stat().st_size == spec["bytes"]
                and hashlib.file_digest(f, "sha256").hexdigest() == spec["sha256"],
                name,
            )
    facts = reports(folder)
    source = (folder / "worldsteel.html").read_text()
    tables = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", source)).split())
    stats = {}
    for iso, name in [("USA", "United States"), ("CHN", "China")]:
        q, o, e = values(tables, name + r" e ((?:\d )?\d+\.\d) ([\d.]+) ([\d.]+) – 100.0")
        stats[iso] = dict(Mt=q, oxygen_pct=o, electric_pct=e)
    facts["worldsteel"] = stats
    facts["trace"] = {
        iso: rollup(json.loads((folder / f"{iso}.json").read_text()), iso, sites)
        for iso, sites in SITES.items()
    }
    return facts


def allocation_floor(total, model_total, groups):
    """Rounded national total (t), model total (t), and disjoint (modeled, lo, hi) tonnes.

    Scale modeled allocations to the national total. Excess here must be matched
    by shortage elsewhere. Allow 0.05 Mt either way on a total printed to 0.1 Mt.
    Model values define the public integer-tonne allocation.
    """
    require(total > 50000 and model_total > 0 and groups, "no allocation")
    require(
        sum(m for m, _, _ in groups) <= model_total
        and sum(lo for _, lo, _ in groups) <= total + 50000,
        "incompatible groups",
    )
    excess = short = 0
    for model, lo, hi in groups:
        require(model >= 0 and 0 <= lo <= hi, "invalid interval")
        excess += max(0, model * (total - 50000) / model_total - hi)
        short += max(0, lo - model * (total + 50000) / model_total)
    return math.floor(max(excess, short))


def gain(stats, electric_only=False):
    """Uniform 1% gain on each adopting eligible tonne with all complements available."""
    weights = {k: (v["electric_pct"] / 100 if electric_only else 1) for k, v in stats.items()}
    require(set(weights) == set(SITES) and all(0 < w <= 1 for w in weights.values()), "eligibility")
    extra = {k: v["Mt"] * 10000 * weights[k] for k, v in stats.items()}
    require(all(x > 0 for x in extra.values()), "empty output")

    # Only printing precision. Vary rounded shares separately even if the
    # displayed process rows fail to add to exactly 100 percent.
    def endpoint(iso, sign):
        share = weights[iso] + (sign * 0.0005 if electric_only else 0)
        return (stats[iso]["Mt"] + sign * 0.05) * share * 10000

    lower = endpoint("USA", -1) - endpoint("CHN", 1) / 2
    upper = endpoint("USA", 1) - endpoint("CHN", -1) / 2
    return dict(
        extra_t={k: round(x) for k, x in extra.items()},
        growth_pct=weights,
        US_over_CN_for_level_tie=round(extra["CHN"] / extra["USA"], 6),
        CN_over_US_for_growth_tie=round(weights["USA"] / weights["CHN"], 6),
        US_minus_CN_t_full_US_half_CN=round(extra["USA"] - extra["CHN"] / 2),
        full_US_half_CN_rounding_range_t=[math.floor(lower), math.ceil(upper)],
    )


def calculate(facts):
    stats = facts["worldsteel"]
    us = facts["US_kt_net_2024_2023"]
    t = facts["trace"]
    require(set(t) == set(SITES) == set(stats), "both countries required")
    require(set(us) == set(US) and set(facts["EPA_CO2_t_2023"]) == set(EPA), "issuer scope")
    world = facts["US_world_kt_net_2024_2023"]
    sk = facts["US_Kosice_kt_net_2024_2023"]
    for i in (0, 1):
        require(world[i] - sk[i] == sum(row[i] for row in us.values()), "US perimeter")
    us_t = {k: v[0] * 1000 * NET_TON for k, v in us.items()}
    intensities = {
        k: round(e / (us[k][1] * 1000 * NET_TON), 4) for k, e in facts["EPA_CO2_t_2023"].items()
    }
    cap, steel = (x * 10000 for x in facts["CN_capacity_output_10kt"])
    # The two tables disagree. Enclose the printed totals AND both possible
    # component sums, allowing half a reporting unit per printed quantity.
    ghgs = facts["CN_four_bases_ghg"]
    combined, _, _, intensity = ghgs["p80"]
    require(all(x == combined and i == intensity for x, _, _, i in ghgs.values()), "GHG totals")
    components = [d + indirect for _, d, indirect, _ in ghgs.values()]
    numerator = [(combined - 0.5, combined + 0.5), *((v - 1, v + 1) for v in components)]
    low = min(x for x, _ in numerator) * 10000 / (intensity + 0.005)
    high = max(y for _, y in numerator) * 10000 / (intensity - 0.005)
    require(low <= steel <= high and steel <= cap, "check four-base perimeter")
    by_country = {}
    for iso, d in t.items():
        sites = d["sites"]
        require(
            {k: v["asset"] for k, v in sites.items()} == {k: i for k, (i, _) in SITES[iso].items()},
            "crosswalk",
        )
        model = {k: v["steel_t"] for k, v in sites.items()}
        totals = list(d["routes"].values())
        n = sum(x[0] for x in totals)
        require(
            n > d["no_owner"] and 0 < d["points"] <= n and d["owner_edges"] >= n - d["no_owner"],
            "empty graph",
        )
        for i, key in [(2, "steel_t"), (3, "co2_t")]:
            require(abs(sum(x[i] for x in totals) - d[key]) <= (len(totals) + 1) / 2, "route sum")
        total = stats[iso]["Mt"] * 1e6
        mt = d["steel_t"]
        matched = sum(model.values())
        reported = sum(us_t.values()) if iso == "USA" else steel
        if iso == "USA":
            groups = []
            for name, q in us_t.items():
                # Two dashes confirmed idle, other rows rounded to nearest thousand net tons.
                half = 500 * NET_TON if q else 0
                groups.append((model[name], q - half, q + half))
        else:
            groups = [(matched, low, high)]
        floor = allocation_floor(total, mt, groups)
        by_country[iso] = dict(
            sites=n,
            positive=sum(x[1] for x in totals),
            asset_output_over_national_pct=round(100 * mt / total, 4),
            asset_tCO2_per_t=round(d["co2_t"] / mt, 4),
            BF_BOF_tCO2_per_t=round(d["routes"]["BF/BOF"][3] / d["routes"]["BF/BOF"][2], 4),
            EAF_tCO2_per_t=round(d["routes"]["EAF"][3] / d["routes"]["EAF"][2], 4),
            issuer_t=round(reported),
            issuer_share_pct=round(100 * reported / total, 4),
            matched_model_t=matched,
            matched_model_CO2_t=sum(x["co2_t"] for x in sites.values()),
            signed_gap_t=round(matched - reported),
            scaled_matched_t=round(matched * total / mt),
            scaled_min_reassigned_t=floor,
            scaled_min_L1_t=2 * floor,
        )
        if iso == "USA":
            by_country[iso].update(
                foreign_t=round(sk[0] * 1000 * NET_TON),
                foreign_share_of_issuer_pct=round(100 * sk[0] / world[0], 4),
                site_gap_t={k: round(model[k] - q) for k, q in us_t.items()},
                site_L1_t=round(sum(abs(model[k] - q) for k, q in us_t.items())),
                min_reassigned_ex_mini_t=allocation_floor(
                    total, mt, [g for k, g in zip(us_t, groups, strict=True) if k != "Mini Mill"]
                ),
                EPA_CO2_per_t_2023=intensities,
            )
        else:
            # Diagnostic only. This is the rate required to reconcile the two
            # allocations, not a measured production intensity.
            nox = facts["CN_nox_t"]
            rates = {k: 1000 * nox[k] / model[k] for k in CN}
            require(set(nox) == set(CN) and min(rates.values()) > 0, "NOx perimeter")
            by_country[iso].update(
                four_base_output_interval_t=[math.floor(low), math.ceil(high)],
                min_reassigned_printed_total_t=allocation_floor(
                    total, mt, [(matched, (combined - 0.5) * 10000 / (intensity + 0.005), high)]
                ),
                direct_tCO2e_per_issuer_t={
                    p: round(row[1] * 10000 / steel, 4) for p, row in ghgs.items()
                },
                nox_t=round(sum(nox.values()), 1),
                nox_kg_per_model_t={k: round(r, 4) for k, r in rates.items()},
                nox_rate_ratio=round(max(rates.values()) / min(rates.values()), 4),
                nox_share_distance_pct=round(
                    50 * sum(abs(nox[k] / sum(nox.values()) - model[k] / matched) for k in CN), 4
                ),
                stake_weighted_model_t=round(
                    sum(q * facts["CN_issuer_pct"][k] / 100 for k, q in model.items())
                ),
            )
    ratios = {k: round(t["CHN"][k] / t["USA"][k], 4) for k in ("steel_t", "co2_t")}
    return dict(
        all_routes=gain(stats),
        electric_only=gain(stats, True),
        trace_CN_over_US=ratios,
        countries=by_country,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="private .local directory")
    args = parser.parse_args()
    data = json.loads(RECORD.read_text())
    docs = json.loads(LEDGER.read_text())["documents"]
    require(
        docs
        and all(
            len(v["sha256"]) == 64 and v["url"].startswith("https://") and v["bytes"] > 0
            for v in docs.values()
        ),
        "ledger",
    )
    facts = data["inputs"]
    if args.root is not None:
        require(extract(args.root, docs) == facts, "source aggregates changed")
    results = calculate(facts)
    require(results == data["results"], "steel results changed")
    scope = f"{len(docs)} private files" if args.root is not None else "public aggregates"
    print(
        "verified",
        scope + ",",
        len(EPA),
        "EPA matches,",
        len(US) + len(CN),
        "reviewed links",
    )
    for iso, row in results["countries"].items():
        print(
            iso, row["sites"], "assets, at least", row["scaled_min_reassigned_t"], "t reallocated"
        )
    print(
        "extra tonnes",
        results["all_routes"]["extra_t"],
        "electric",
        results["electric_only"]["extra_t"],
    )


if __name__ == "__main__":
    main()
