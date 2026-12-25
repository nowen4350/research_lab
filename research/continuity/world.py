"""Account for the state and nonstate universes without assigning preferences."""

import csv
import re
from collections import defaultdict

from annual_mines import crosswalk, numbers, records

# See each side's code in the dyadic file itself. GWNOLoc can contain multiple
# conflict locations and is not the identity of a government's own state.
ANCHORS = {
    "VNM": ("Government of Vietnam (North Vietnam)", 816),
    "YEM": ("Government of Yemen (North Yemen)", 678),
    "SRB": ("Government of Serbia (Yugoslavia)", 345),
}

# Reviewed against the Gleditsch-Ward microstate table bundled with
# states (gwstates.rda). These are only the UN members outside the panel.
MICRO = {
    "DMA": 54,
    "GRD": 55,
    "LCA": 56,
    "VCT": 57,
    "ATG": 58,
    "KNA": 60,
    "MCO": 221,
    "LIE": 223,
    "SMR": 331,
    "AND": 232,
    "STP": 403,
    "SYC": 591,
    "VUT": 935,
    "KIR": 970,
    "NRU": 971,
    "TON": 972,
    "TUV": 973,
    "MHL": 983,
    "PLW": 986,
    "FSM": 987,
    "WSM": 990,
}


def internal(dyads):
    """Count identities across all internal conflicts in each location-year."""
    local = defaultdict(set)
    for r in dyads:
        if r["type_of_conflict"] not in ("3", "4"):
            continue
        if not r["side_b_id"].isdecimal() or not r["gwno_loc"]:
            raise ValueError("Review opposition and location IDs")
        for loc in numbers(r["gwno_loc"]):
            local[int(r["year"]), loc].add(int(r["side_b_id"]))
    return dict(local)


def roster(root):
    with (root / "unroll.csv").open(newline="") as f:
        members = list(csv.DictReader(f))
    fixes = [r for r in members if r["iso3"] == "NA"]
    if len(fixes) != 1 or fixes[0]["member"] != "Namibia" or fixes[0]["iso2"] != "NA":
        raise ValueError("Recheck membership coding")
    fixes[0]["iso3"] = "NAM"
    un = {r["iso3"] for r in members}
    m49 = (root / "m49.html").read_text()
    known = set(re.findall(r"<td>([A-Z]{3})</td>", m49))
    if (
        len(un) != len(members)
        or len(un) != 193
        or un - known
        or "193 UN Member States" not in (root / "unmembers.js").read_text()
        or not re.search(r"<td>Namibia</td>\s*<td>516</td>\s*<td>NA</td>\s*<td>NAM</td>", m49)
    ):
        raise ValueError("Recheck membership and alpha codes")
    if len({r["iso2"] for r in members}) != len(members):
        raise ValueError("Duplicate two-digit code")
    return members


def now(root, dyads):
    un = {r["iso3"] for r in roster(root)}
    bridge = {iso: gw for (yr, iso), gw in crosswalk(root).items() if yr == 2020 and iso in un}
    p = len(bridge)
    for iso, (alias, code) in ANCHORS.items():
        linked = {r["gwno_" + s] for r in dyads for s in "ab" if r["side_" + s] == alias}
        if linked != {str(code)}:
            raise ValueError("UCDP code does not match its label")
        bridge[iso] = code
    linked = len(bridge)
    if set(MICRO) != un - bridge.keys():
        raise ValueError("Check microstate supplement")
    if not any(
        "Tonga" in r["side_a_2nd"] and MICRO["TON"] in numbers(r["gwno_a_2nd"]) for r in dyads
    ):
        raise ValueError("Check supplementary code with example from UCDP manual")
    for r in dyads:
        if (
            r["year"] == "2025"
            and r["gwno_a_2nd"]
            and (
                ("Serbia" in r["side_a_2nd"]) != (345 in numbers(r["gwno_a_2nd"]))
                or 340 in numbers(r["gwno_a_2nd"])
            )
        ):
            raise ValueError("Review year-specific Serbian code")
    bridge.update(MICRO)
    if len(set(bridge.values())) != len(bridge):
        raise ValueError("Repeated state mapping")
    return set(bridge.values()), {
        "members": len(un),
        "original": p,
        "aligned": linked,
        "microstates": len(MICRO),
        "total": len(bridge),
        "without_code": len(un - bridge.keys()),
    }


def roles(root):
    dyads = records(root, "dyadic")[0]
    covered, meta = now(root, dyads)
    states = defaultdict(set)
    for key, rows, sides, second in [
        ("state-based", dyads, ["gwno_a", "gwno_b"], ["gwno_a_2nd", "gwno_b_2nd"]),
        ("non-state", records(root, "nonstate")[0], [], ["gwno_a_2nd", "gwno_b_2nd"]),
        ("one-sided", records(root, "onesided")[0], ["gwnoa"], []),
    ]:
        for r in rows:
            if r["year"] != "2025":
                continue
            for role, fields in (("primary", sides), ("secondary", second)):
                for field in fields:
                    if r[field]:
                        states[f"{key} {role}"] |= numbers(r[field])
                        states[role] |= numbers(r[field])
    union = states["primary"] | states["secondary"]
    meta.update(
        roles={k: len(v) for k, v in states.items()},
        union=len(union),
        unmapped=len(union - covered),
        matched=len(union & covered),
        no_record=len(covered - union),
        secondary_only=len(states["secondary"] - states["primary"]),
    )
    local = internal(dyads)
    multi = {k for k, ids in local.items() if len(ids) >= 2}
    meta.update(
        internal_location_years=len(local),
        multiple=len(multi),
        locations_2025=sum(y == 2025 for y, _ in local),
        multiple_2025=sum(y == 2025 for y, _ in multi),
    )
    return meta, multi
