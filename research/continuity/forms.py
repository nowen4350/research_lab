"""Generate the coverage ledger for physical customs forms."""

from decimal import Decimal

from trade_mass import URL

NAMES = {
    "250410": "Natural graphite in powder or flakes",
    "251110": "Natural barium sulfate",
    "252921": "Fluorspar up to 97% calcium fluoride",
    "252922": "Fluorspar over 97% calcium fluoride",
    "260200": "Manganese ores and concentrates",
    "261100": "Tungsten ores and concentrates",
    "261510": "Zirconium ores and concentrates",
    "261590": "Niobium, tantalum or vanadium ores and concentrates",
    "261710": "Antimony ores and concentrates",
    "280530": "Rare-earth metals, scandium or yttrium",
    "282580": "Antimony oxides",
    "284690": "Rare-earth, scandium or yttrium compounds except cerium",
    "710691": "Unwrought silver",
    "710812": "Other unwrought nonmonetary gold",
    "711011": "Platinum unwrought or powder",
    "711019": "Other platinum",
    "711021": "Palladium unwrought or powder",
    "711029": "Other palladium",
    "711031": "Rhodium unwrought or powder",
    "711039": "Other rhodium",
    "711041": "Iridium, osmium or ruthenium unwrought or powder",
    "711049": "Other iridium, osmium or ruthenium",
    "720293": "Ferroniobium",
    "810110": "Tungsten powder",
    "810820": "Unwrought titanium or powder",
    "811010": "Unwrought antimony or powder",
}


def origin(obj):
    if "leaders" not in obj:
        return "—"
    return f"{'/'.join(obj['leaders'])} {obj['share_pct']:.2f}%"


def tonnes(n):
    return f"{Decimal(n) / 1000:,.3f}" if n else "—"


def render(m, x):
    if m["pairs"].keys() != NAMES.keys():
        raise ValueError("Review customs coverage")
    panel = x["comparison"]
    mirror = {k.split("-")[0]: (k.split("-")[1], v) for k, v in panel["primary"].items()}
    if len(mirror) != len(panel["primary"]):
        raise ValueError("Extend table for ties")
    mirror["282580"] = ("56", panel["oxide"]["56"])
    out = [
        "# What each side weighed",
        "",
        "US annual goods imports by net product mass. Click a code for the live US series "
        "and a gap for the exporting side. [How the checks work](weights.md) explains the "
        "versioned records and exclusions. The antimony oxide comparison was selected first "
        "and is scored separately.",
        "",
        "Earlier shares pool 2021–24. Tonnes below are 2025 product weight, including other "
        "elements in a compound. Small flows round to the nearest kilogram. Partner codes "
        "follow the UN series. A dash means the strict weight check was unavailable. A "
        "signed gap is exports to the US minus imports assigned to that partner, divided by "
        "the latter. Starred comparisons lie within 10%. ‘World flag’ indicates an "
        "estimated world total even though the bilateral partner row passed. No conclusion "
        "about ultimate origin follows.",
        "",
        "| HS6 | Form | Earlier | 2025 | World t | Top partner t | Exports to US, t | Gap "
        "or issue |",
        "| --- | --- | --- | --- | ---: | ---: | ---: | --- |",
    ]
    for h, label in sorted(NAMES.items()):
        r = m["pairs"][h]
        u = URL.format(2025, h)
        last = r["last"]
        if h in mirror:
            p, b = mirror[h]
            url = u.replace("reporterCode=842", "reporterCode=" + p).replace(
                "flowCode=M", "flowCode=X"
            )
            if b["match"] is not None:
                tag = f"{b['gap_pct']:+.2f}%" + (" ★" if b["match"] else "")
            elif "estimated" in b:
                tag = "Bilateral flag" if b["estimated"][0] else "World flag"
            else:
                tag = "No US row" if b["missing"] == "country" else "Empty"
            gap = f"[{tag}]({url})"
            quantity = tonnes(b.get("other_kg")) if b["match"] is not None else "—"
        else:
            gap = "US estimated" if "estimated" in r["audit"] else "US missing"
            quantity = "—"
        out.append(
            f"| [{h}]({u}) | {label} | {origin(r['before'])} | {origin(last)} | "
            f"{tonnes(last.get('kg'))} | {tonnes(last.get('first_kg'))} | {quantity} | {gap} |"
        )
    out += ["", "## Exceptions", ""]
    for h, r in sorted(m["pairs"].items()):
        exclusions = r["before"].get("excluded", []) + r["last"].get("excluded", [])
        if exclusions:
            years = ", ".join(map(str, exclusions))
            out.append(f"- {h} lacked a complete unestimated net-mass comparison in {years}.")
    out += [
        "",
        "The separate supplementary kilogram field gives these three additional 2025 leads. "
        "None replaces a missing primary result.",
        "",
    ]
    for h, r in sorted(m["pairs"].items()):
        if "other_kg" in r:
            out.append(f"- {h} gives {origin(r['other_kg'])} using supplementary kg.")
    return "\n".join(out) + "\n"
