"""Versioned source definitions. Adding an edition must leave earlier groups intact."""

from dataclasses import dataclass

from . import (
    assembly,
    atlas,
    batpac,
    enduses,
    expansion,
    gleif,
    health,
    imaging,
    indicators,
    inputs,
    inventory_lca,
    markets,
    procurement,
    revisions,
    supply,
    trademarks,
)

CENSUS = "https://www2.census.gov/"
DEFAULT_GROUP = "us-v1"
RECIPE = 2


@dataclass(frozen=True)
class Source:
    url: str
    # Each output table has a SQL validation predicate.
    checks: dict[str, str]
    member: str = ""
    delimiter: str = ","
    projection: str = "*"
    transport: str = "zip"
    reader: str = "csv"
    max_bytes: int = 125_000_000
    allow_partial: tuple[str, ...] = ()

    def __post_init__(self):
        if self.transport not in {
            "plain",
            "zip",
            "ranges",
            "openalex",
            "bundle",
            "stream",
            "treasury",
            "sample",
            "trademark",
            "filers",
            "pmc",
            "csv_stream",
            "uslci",
            "assembly",
            "atlas",
        } or self.reader not in {
            "csv",
            "matrix",
            "logistics",
            "trade",
            "patents",
            "works",
            "inventory",
            *health.READERS,
            "contracts",
            "gleif",
            "codes",
            "benchmark",
            "energy",
            "mine_counts",
            "enduses",
            "yearbook",
            "indicator",
            "imaging",
            "market",
            "uslci",
            "assembly",
            "atlas",
            "revision",
            "batpac",
            "minerals",
            "sample",
            "trademark",
            "filers",
            "subawards",
        }:
            raise ValueError("Unsupported transport or reader")
        if not self.checks or not set(self.allow_partial) <= self.checks.keys():
            raise ValueError("Missing or invalid table checks")
        if self.reader == "csv" and not self.member:
            raise ValueError("CSV input needs an archive member")


BUSINESS = Source(
    CENSUS + "programs-surveys/cbp/datasets/2023/cbp23co.zip",
    {"business": "length(county_fips)=5 AND naics IS NOT NULL AND est::INTEGER >= 0"},
    "cbp23co.txt",
    projection="fipstate || fipscty AS county_fips, *",
)
GEOGRAPHY = {
    "points": Source(
        CENSUS + "geo/docs/maps-data/data/gazetteer/2023_Gazetteer/2023_Gaz_zcta_national.zip",
        {"points": "length(zcta)=5 AND abs(latitude)<=90 AND abs(longitude)<=180"},
        "2023_Gaz_zcta_national.txt",
        "\t",
        "GEOID AS zcta, INTPTLAT::DOUBLE AS latitude, INTPTLONG::DOUBLE AS longitude",
    ),
    "areas": Source(
        CENSUS + "geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_county20_natl.txt",
        {"areas": "length(zcta)=5 AND length(county_fips)=5"},
        "areas.csv",
        "|",
        "GEOID_ZCTA5_20 AS zcta, GEOID_COUNTY_20 AS county_fips, AREALAND_PART::BIGINT AS land_m2",
        transport="plain",
        allow_partial=("areas",),
    ),
}

US = {
    "bea": Source(
        "https://apps.bea.gov/industry/iTables%20Static%20Files/AllTablesSUP.zip",
        {"bea": "amount IS NOT NULL"},
        reader="matrix",
        allow_partial=("bea",),
    ),
    "business": BUSINESS,
    **GEOGRAPHY,
    "health": Source(
        "https://data.cdc.gov/api/v3/views/swc5-untb/export.csv",
        {"health": "(length(county_fips)=5 OR LocationID='59') AND MeasureId IS NOT NULL"},
        "health.csv",
        projection="NULLIF(LocationID, '59') AS county_fips, *",
        transport="plain",
    ),
    "logistics": Source(
        "https://publogstorage.blob.core.windows.net/publog/PublogDVD.zip",
        {"items": "regexp_full_match(niin, '[0-9]{9}')", "changes": "lines>0"},
        transport="ranges",
        reader="logistics",
        allow_partial=("changes",),
    ),
}

GROUPS = {DEFAULT_GROUP: US, "geography-v1": GEOGRAPHY, **expansion.groups(Source)}

GROUPS.update(procurement.groups(Source))

GROUPS.update(health.groups())
GROUPS.update(trademarks.groups(Source))
GROUPS.update(gleif.groups(Source))
GROUPS.update(supply.groups(Source))
GROUPS.update(inputs.groups(Source, US["bea"].url))
GROUPS.update(enduses.groups(Source))
GROUPS.update(inventory_lca.groups(Source))
GROUPS.update(revisions.groups(Source))
GROUPS.update(assembly.groups(Source))
GROUPS.update(batpac.groups(Source))
GROUPS.update(markets.groups(Source))
GROUPS.update(imaging.groups(Source))
GROUPS.update(indicators.groups(Source))
GROUPS.update(atlas.groups(Source))
