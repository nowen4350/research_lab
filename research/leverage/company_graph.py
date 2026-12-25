"""Dated evidence edges. Never compute a transitive ownership or delivery relationship."""

from copy import deepcopy

MARKS = {
    "JINANJINGZHENGELECTRONICSCOLTD": "jn",
    "CHINAENERGYLITHIUMCOLTD": "li",
}
PERIOD = "October–March of FY"


def query(graph, term):
    term = term.strip().casefold()
    if not term:
        raise ValueError("Specify a firm or brand")
    match = {
        key
        for key, name in graph["entities"].items()
        if term == key.casefold() or term in name.casefold()
    }
    if not match:
        raise ValueError("No matching entity")
    for edge in graph["edges"]:
        if edge["from"] in match or edge["to"] in match:
            a, b = [graph["entities"][edge[k]] for k in ("from", "to")]
            yield (
                f"{a} → {edge['relation']} → {b} ({edge['as_of']}, {edge['source']}). "
                f"{edge['note']}"
            )


def build(base, profiles, purchases, files):
    result = deepcopy(base)
    labels = result["entities"]
    links = result["edges"]

    def add(a, r, b, when, note, file="companies.json"):
        links.append(
            {"from": a, "to": b, "relation": r, "as_of": when, "source": file, "note": note}
        )

    names = result["registry_names"]
    consolidators = {
        (r["child"], r["consolidator"])
        for r in profiles["registry"]
        if r["relation"] and r["state"] == "ISSUED"
    }
    cited = {
        (names[r["from"]], names[r["to"]]) for r in links if r["relation"] == "consolidated_by"
    }
    if not cited or cited != consolidators:
        raise ValueError("Resolve the registry relationships before using them")

    for row in profiles["reports"]:
        role = row["role"]
        key = result["report_nodes"][role]
        when = f"FY{row['start_year']}–{row['end_year']}"
        note = (
            f"{row['n']} reports on {row['prime_awards']} prime award(s). "
            f"{row['funded_positive']} positive and Defense funded."
        )
        add("sub", "reported_name", key, when, note)
    if set(result["report_nodes"]) != {row["role"] for row in profiles["reports"]}:
        raise ValueError("Unknown recipient key")

    for key, item in result["prime_nodes"].items():
        for year, values in purchases["exploratory"].items():
            if key == "dill":
                (row,) = [r for r in values["names"] if r["name_key"] == item]
            else:
                (row,) = [r for r in values["carrier"] if r["label"] == item]
            kind = "prime_parent_name" if item == "group" else "prime_recipient_name"
            add(
                "prime",
                kind,
                key,
                PERIOD + year,
                f"{row['awards']} distinct award keys.",
                "purchases.json",
            )

    for m in profiles["marks"]:
        key = m["serial_no"]
        labels[key] = m["mark_id_char"] + " " + key
        (breadth,) = [x for x in profiles["counsel"] if x["seed"] == key]
        add(
            MARKS[m["clean"]],
            "applicant_name",
            key,
            m["filed"],
            f"Same recorded counsel string across {breadth['exact']} applicant keys.",
        )
        if m["canceled"]:
            labels["cancel"] = "Cancellation"
            add(key, "status", "cancel", m["canceled"], "No current exclusivity inferred.")

    for row in profiles["title_history"]:
        serial = row["serial_no"]
        labels[serial] = row["mark"] + " " + serial
        # Keep a trademark's owner string separate from a different legal person.
        for role in ["30 " + row["registrant"], *row["later_roles"]]:
            code, company = role.split(" ", 1)
            party = {
                "DILL AIR CONTROLS PRODUCTS, LLC": "dill",
                "MIDEA GROUP CO., LTD.": "midea",
            }.get(company, company)
            labels.setdefault(party, company)
            add(
                serial,
                "mark_role_" + code,
                party,
                "filing " + row["filed"],
                "The filing date does not date a change of owner.",
            )

    for year, period in purchases["exploratory"].items():
        filings = period["hudson"]
        details = period["hudson_diagnostic"]
        if details["n"] != filings["actions"]:
            raise ValueError("Hudson population drift")
        when = PERIOD + year
        add(
            "prime",
            "prime_recipient_name",
            "hsub",
            when,
            f"{filings['awards']} awards. {filings['paired']} paired with the parent's legal name. "
            f"{details['same_uei']} actions repeat the recipient ID as parent.",
            "purchases.json",
        )
    for shared in profiles["hudson"]["overlap"]:
        key = shared["serial_no"]
        labels[key] = shared["mark"] + " " + key
        for field, target in (("inc_roles", "hinc"), ("company_roles", "hsub")):
            for role in shared[field].split(","):
                add(
                    key,
                    "mark_role_" + role,
                    target,
                    "filing " + shared["filed"],
                    "Owner history on one registration. The filing date does not date each role.",
                )

    seen = set()
    for e in links:
        source = e["source"]
        if (
            source not in {"companies.json", "purchases.json", "origin.json"}
            and source not in files
        ):
            raise ValueError("Missing documentary source")
        if e["from"] == e["to"] or not all(e.values()) or not {e["from"], e["to"]} <= labels.keys():
            raise ValueError("Malformed relationship")
        if "hlabel" in (e["from"], e["to"]) and (e["from"], e["relation"], e["to"]) not in {
            ("order16", "names", "hlabel"),
            ("hlabel", "unresolved_name", "hsub"),
        }:
            raise ValueError("Unconfirmed foreign label")
        if e["from"] in {"sub", "prime"} and e["relation"] not in {
            "reported_name",
            "prime_recipient_name",
            "prime_parent_name",
            "coded_origin",
        }:
            raise ValueError("A report is not a delivery or corporate control record")
        seen.update([e["from"], e["to"]])
    if seen != set(labels):
        raise ValueError("Unconnected entity")
    return result


# A label correspondence in the existing product graph is narrower than
# deduplicating the two companies, or combining two observations of one award.
PRIOR = {
    "company:KUKA Robotics Corporation": "km",
    "company:Midea Group": "midea",
    "company:Dill Air Controls Products": "dill",
    "company:Shanghai Baolong": "baolong",
    "company:Jinan Jingzheng Electronics": "jn",
    "company:Lenovo US": "len",
}


def previous(graph, product, periods, windows):
    """Retain old labels, source order and dates. Link only the reviewed supplier slice."""
    result = deepcopy(graph)
    links = result["edges"]
    labels = result["entities"]
    producers = {f"company:{x['company']}" for x in periods}
    names = set(PRIOR) | producers | {"company:KUKA group"}
    used = set()
    for i, (a, r, b, key, *_) in enumerate(product["edges"]):
        if a not in names and b not in names:
            continue
        if not product["sources"].get(key):
            raise ValueError("Missing prior source")
        used.update([a, b])
        labels[a] = a
        labels[b] = b
        links.append(
            {
                "from": a,
                "relation": r,
                "to": b,
                "as_of": "prior study",
                "source": f"../production-graph/graph.json#/edges/{i}",
                "note": f"Earlier {key} record. May reuse the same observations.",
            }
        )
    if not names <= used:
        raise ValueError("Changed product graph labels")
    for title, entity in PRIOR.items():
        if entity not in labels:
            raise ValueError("Unresolved label")
        links.append(
            {
                "from": title,
                "relation": "label_correspondence",
                "to": entity,
                "as_of": "reviewed in 2026",
                "source": "company_graph.py",
                "note": "Earlier study label. No automatic entity union.",
            }
        )
    for i, row in enumerate(periods):
        name = row["company"]
        group = "group:" + row["group"]
        labels[group] = group
        (p,) = [x for x in windows["periods"] if x["firm"] == name and x["era"] == "between"]
        (q,) = [x for x in windows["persistence"] if x["firm"] == name]
        if q["buyers"] != p["buyers"] or not row["opening"] < row["closing"]:
            raise ValueError("Review ownership period")
        interval = f"after {row['opening']} and before {row['closing']}"
        company = "company:" + name
        links.append(
            {
                "from": company,
                "relation": row["relation"],
                "to": group,
                "as_of": interval,
                "source": f"../production-graph/periods.json#/{i}",
                "note": "Open interval, no evidence here of operational access.",
            }
        )
        links.append(
            {
                "from": "sub",
                "relation": "reported_name",
                "to": company,
                "as_of": interval,
                "source": "../production-graph/purchasing-results.json#/owner_windows",
                "note": f"{p['reports']} reports, {p['buyers']} primes, {q['repeat_buyers']} recur."
                f" {q['also_before']} primes preceded the transaction.",
            }
        )
    return result
