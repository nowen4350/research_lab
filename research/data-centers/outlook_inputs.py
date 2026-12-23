"""Read the 2027 benchmarks from pinned provider disclosures and EIA histories."""

import html
import re
from argparse import ArgumentParser
from pathlib import Path

from build_inputs import numbers, page
from ledger import archive, read, report
from power_inputs import national

MANIFEST = "outlook-files.json"


def visible(path):
    markup = re.sub(r"(?is)<(script|style)\b.*?</\1>|<[^>]+>", " ", path.read_text())
    return " ".join(html.unescape(markup).split())


def annual(section, field):
    """STEO lists twelve quarters first and three annual values last."""
    cell = r"-?[\d,]+(?:\.\d+)?"
    rows = re.findall(
        re.escape(field) + r"\s*\.{2,}\s*((?:" + cell + r"\s+){14}" + cell + r")(?![\d.,])", section
    )
    if len(rows) != 1:
        raise ValueError(f"Expected one STEO series for {field}")
    return [float(v.replace(",", "")) for v in rows[0].split()[-3:]]


def outlook(root):
    energy, generation, capacity = (
        page(root, "steo-archive26.pdf", n, MANIFEST) for n in (46, 49, 51)
    )
    if not all(
        "December 2026" in p and "2025 2026 2027" in p for p in (energy, generation, capacity)
    ):
        raise ValueError("Unexpected STEO vintage")
    us = generation.split("New England (ISO-NE)")[0]
    sector = capacity.split("Industrial and commercial sectors")[0]
    return {
        "years": [2025, 2026, 2027],
        "all_customers_twh": {
            "utility_supply": annual(energy, "Total utility-scale power supply"),
            "losses_and_unaccounted": annual(energy, "Losses and Unaccounted for (b)"),
            "consumption": annual(energy, "Total consumption"),
        },
        "electric_power_sector_twh": {
            label: annual(us, label)
            for label in ("Total generation", "Coal", "Natural gas", "Nuclear", "Wind", "Solar (a)")
        },
        "electric_power_sector_year_end_gw": {
            label: annual(sector, label)
            for label in ("Coal", "Natural gas", "Wind", "Solar photovoltaic", "Battery storage")
        },
    }


def disclosures(root):
    files = {n: archive(root, n, MANIFEST) for n in read(MANIFEST)}

    def pdf(file, folio):
        return page(root, file, folio, MANIFEST)

    benchmark = visible(files["rystad-2027.html"])
    if "two of every three new kilowatt-hours of US power demand in 2027" not in benchmark:
        raise ValueError("Unexpected demand benchmark")
    if "2 years after they ship" not in pdf("ge-dec03.pdf", 7):
        raise ValueError("Missing shipment example")
    if "by the end of 2027" not in visible(files["yates-9.html"]) or "late 2028" not in visible(
        files["meta-entergy.html"]
    ):
        raise ValueError("Missing project dates")
    if "summer of 2027 in the most constrained areas" not in visible(files["pjm-dec.html"]):
        raise ValueError("Missing PJM warning")
    plant_checks = [
        (
            pdf("tva-fy26.pdf", 72),
            [r"constructing the Kingston Gas Plant", r"operational by the end of CY 2028"],
        ),
        (
            pdf("southern-3q26.pdf", 56),
            [
                r"Plant Yates Unit 9.*?Second quarter 2027",
                r"Plant Yates Unit 10.*?Third quarter 2027",
            ],
        ),
        (pdf("ni-q3-26.pdf", 46), [r"400 MW natural gas peaking generation facility is underway"]),
        (
            pdf("ameren-slides.pdf", 17),
            [r"Castle Bluff Simple Cycle Gas.*?Approved Oct. 2024 Q4 2027"],
        ),
        (visible(files["mohave.html"]), [r"Facility Operational . 2028"]),
        (
            visible(files["hallsville.html"]),
            [r"currently under construction", r"serving customers in late 2027"],
        ),
    ]
    if not all(re.search(pattern, body) for body, checks in plant_checks for pattern in checks):
        raise ValueError("Check project dates and scope in the six disclosures")
    whole, tenths = numbers(
        pdf("pjm-29.pdf", 6), r"([\d,]+)\.(\d) MW UCAP below the RTO Reliability Requirement"
    )
    return {
        "semianalysis": {
            "us_2027_net_it_gw_approx": numbers(
                visible(files["semi-dec.html"]),
                r"US critical IT capacity grows from 39 GW at the end of 2025 to 269 GW by 2030, "
                r"with annual additions accelerating to ~(\d+) GW in 2027",
            )[0],
        },
        "rystad": {
            "earlier_us_2026_twh_forecast": numbers(
                visible(files["rystad-26.html"]),
                r"In the US alone, demand from data centers will grow "
                r"from 270 TWh in 2025 to (\d+) TWh in 2026",
            )[0],
            "new_gw_over": numbers(
                benchmark, r"US brings over (\d+) gigawatts of new capacity online in 2027"
            )[0],
            "fleet_twh_approx": numbers(benchmark, r"annual consumption to roughly (\d+) TWh")[0],
            "under_construction_pct_nearly": numbers(
                benchmark, r"nearly (\d+)% already under construction"
            )[0],
            "startups_using_grid_pct": numbers(
                benchmark, r"(\d+)% of 2027 startups rely on the public grid"
            )[0],
            "pjm_gw": numbers(
                benchmark, r"(\d+) gigawatts landing inside the region covered by grid operator PJM"
            )[0],
            "risked_2027_2030_gw": numbers(
                visible(files["rystad-risk.html"]),
                r"risked forecast expects (\d+) GW to be added in 2027-2030",
            )[0],
        },
        "cleanview": {
            "building_and_operating_gw": numbers(
                visible(files["cleanview-q3.html"]),
                r"Today (\d+) GW is under construction, nearly as much as the (\d+) GW",
            ),
            "onsite_end_2027_gw_cases": numbers(
                visible(files["cleanview-btm.html"]),
                r"as low as (\d+) GW by the end of 2027.compared to (\d+) GW if all projects",
            ),
        },
        "iea": {
            "onsite_extra_pct": numbers(
                pdf("iea.pdf", 11),
                r"overbuilding onsite generation infrastructure by (\d+)% to (\d+)%",
            ),
            "leading_makers_gw_per_year": numbers(
                pdf("iea.pdf", 55),
                r"combined manufacturing capacity of around (\d+) GW to (\d+) GW per year",
            ),
        },
        "pjm_initial_auction_gap_mw_ucap": {
            "2027/28": numbers(
                pdf("pjm-27-revision.pdf", 4),
                r"([\d,]+) MW UCAP below the RTO reliability requirement",
            )[0],
            "2029/30": whole + tenths / 10,
        },
    }


def collect(root):
    usage = national(root, "energy.csv", "ELTCPUS", range(1990, 2026))
    return {
        "steo": outlook(root),
        "disclosures": disclosures(root),
        "us_annual_end_use_twh": {str(y): usage[str(y)] for y in range(1990, 2026)},
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--show", action="store_true")
    args = parser.parse_args()
    report(collect(args.root), "outlook-inputs.json", args.show)
