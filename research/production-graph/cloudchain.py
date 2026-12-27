"""Replay a reviewed Claude Code supply graph and a separate HumanEval GPU comparison."""

import argparse
import re
from pathlib import Path

from parts_model import requirements
from product_graph import Edge, records, walk
from pypdf import PdfReader

from data.evidence import anchors, archived, html_text, read

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "cloudchain-files.json"
RECORD = HERE / "cloudchain.json"
MODELS = ("Qwen2.5-Coder-3B", "Qwen2.5-Coder-7B")
PROMPTS = ("0-shot", "2-shot", "0-shot CoT")
ORDER = "0-shot 2-shot 0-shot CoT CU CU-long"
DESIGN = "design:Trainium2 UltraServer"
CHIP = "chip:Trainium2"
POWER = "flow:delivered electricity"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def extract(total, inputs):
    """Table 1 has three five-column blocks. Table 3 has a separate input token row."""
    header = "Model Accuracy (%) Output Total Energy (J) " + " ".join([ORDER] * 3)
    require(header in total and "Model " + ORDER in inputs, "Unexpected units or workload order")
    rows = []
    for model in MODELS:
        pattern = "^" + re.escape(model) + " "
        (line,) = re.findall(pattern + r"(.+)$", total, re.M)
        # Table 2, also on page 6, contains decimal percentages instead of token counts.
        (tokens,) = re.findall(pattern + r"(\d+(?: \d+){4})$", inputs, re.M)
        cells = line.split()
        require(len(cells) == 15, "Expected all five tasks for each measure")
        for i, prompt in enumerate(PROMPTS):
            out = int(cells[5 + i].split("(")[0])
            energy = re.fullmatch(r"(\d+)\(±(\d+)\)", cells[10 + i])
            require(energy, "Need both mean and SD in joules")
            mean, sd = map(int, energy.groups())
            rows.append([model, prompt, int(tokens.split()[i]), out, int(cells[i]), mean, sd])
    return rows


def verify(root, ledger, data):
    paths = {}
    for name, doc in ledger["documents"].items():
        path = archived(root / ledger["directory"], Path(name).stem, doc)
        require(path.name == name, "Unexpected archive format")
        anchors(path, doc, compact=True)
        paths[name] = path

    profile = data["service"]["example_main_profile"]
    require(f"ANTHROPIC_MODEL='{profile}'" in html_text(paths["code.html"]), "Wrong main model")
    rack = " ".join(html_text(paths["rainier.html"]).split())
    require(re.search(r"four physical Trainium2 servers.{1,16}16 Trainium2 chips", rack), "Design")
    agreement = data["provider_report"]
    # The archived passages distinguish "over" from "up to".
    require(
        agreement["trainium2_chips_strictly_more_than"] == 1_000_000
        and agreement["new_capacity_up_to_gw"] == 5,
        "Fleet scope",
    )
    terms = " ".join(PdfReader(paths["order.pdf"]).pages[30].extract_text().split())
    pairs = {
        (int(a), int(b))
        for a, b in re.findall(r"(\d+) MW at an individual site or (\d+) MW", terms)
    }
    tariff = data["tariff"]
    require(
        pairs == {(tariff["single_site_threshold_mw"], tariff["aggregated_threshold_mw"])},
        "Wrong tariff thresholds",
    )
    pages = PdfReader(paths["coding.pdf"]).pages
    return extract(pages[4].extract_text(), pages[5].extract_text())


def installation(data):
    """Company disclosures are traversable for discovery, never for request accounting."""
    known, sources = records(centers=True)
    extra = [Edge(*row) for row in data["edges"]]
    keys = data["sources"].keys()
    require(not keys & sources.keys(), "Conflicting graph key")
    require(len(set(extra)) == len(extra), "Duplicate link")
    require({e.source for e in extra} | {data["benchmark"]["source"]} == keys, "Source coverage")
    endpoints = {v for e in extra for v in (e.start, e.end)}
    require(all(":" in v and v.split(":", 1)[1] for v in endpoints), "Untyped endpoint")
    require(all(e.kind and e.start != e.end for e in extra), "Invalid link")
    existing = {v for e in known for v in (e.start, e.end)}
    joins = sorted(endpoints & existing)
    require({POWER, "material:concrete", "class:non-crypto data center"} <= set(joins), "Joins")
    require(
        Edge("class:non-crypto data center", "uses", POWER, "dc_lbnl") in known,
        "Missing existing electricity link",
    )
    seen = {e for _, e in walk(extra, "service:Claude Code", len(extra))}
    require(seen == set(extra), "Disconnected provider record")
    gaps = {(g["from"], g["to"]) for g in data["unresolved"]}
    require(
        gaps
        == {
            ("service:Amazon Bedrock", "case:Project Rainier"),
            ("case:AWS St. Joseph County", "case:AWS New Carlisle"),
        }
        and len(data["unresolved"]) == 2,
        "Retain both gaps",
    )
    for gap in data["unresolved"]:
        start, end = gap["from"], gap["to"]
        require({start, end} <= endpoints and set() < set(gap["sources"]) <= keys, "Unlinked gap")
        require(not any(e.start == start and e.end == end for e in extra), "Unresolved link")
    for e in extra:
        if e.start.startswith(("service:", "model:")):
            require(e.end.startswith(("service:", "model:", "company:")), "Invented dispatch")
    require(
        all(
            data["service"][k] is None
            for k in ("gpu_or_accelerator_j_per_request", "meter_kwh_per_request", "site_load_mw")
        ),
        "Unmeasured service quantity",
    )
    counts = {(e.start, e.end): e.count for e in extra if e.count is not None}
    server = "server:Trainium2 server"
    require(counts == {(DESIGN, server): 4, (server, CHIP): 16}, "Only the design is counted")
    return dict(
        links=len(extra), joins=joins, chips_per_ultraserver=requirements(extra, DESIGN)[CHIP]
    )


def compare(rows, before, after):
    require(type(before) is int and type(after) is int and 0 <= before < after, "Call budget")
    means = {}
    for model, prompt, inputs, outputs, passed, joules, sd in rows:
        require(
            min(inputs, outputs, joules) > 0 and sd >= 0 and 0 <= passed <= 100,
            "Invalid benchmark row",
        )
        means[model, prompt] = joules
    expected = {(m, p) for m in MODELS for p in PROMPTS}
    require(len(rows) == len(expected) and means.keys() == expected, "Six distinct comparisons")
    result = {}
    for prompt in PROMPTS:
        small, large = (means[m, prompt] for m in MODELS)
        result[prompt] = {
            "added_gpu_kwh_3b": round(small * (after - before) / 3_600_000, 6),
            "added_gpu_kwh_7b": round(large * (after - before) / 3_600_000, 6),
            "gpu_j_3b_minus_7b_per_call": small - large,
        }
    return result


def replay(data, ledger, root=None):
    docs = ledger["documents"]
    sources = {"cc_" + Path(k).stem: d["url"] for k, d in docs.items()}
    require(len(sources) == 7 and data["sources"] == sources, "Seven dated sources")
    benchmark = data["benchmark"]
    rows = benchmark["rows"]
    require(
        benchmark["tasks_before_exclusions"] == 164
        and benchmark["retained_per_cell"] is None
        and benchmark["max_generated_tokens"] == dict(zip(PROMPTS, (300, 300, 2000), strict=True)),
        "HumanEval scope",
    )
    if root is not None:
        require(verify(root, ledger, data) == rows, "Benchmark differs from archived tables")
    scenario = data["scenario"]
    result = installation(data)
    result["scenario"] = compare(rows, scenario["before_calls"], scenario["after_calls"])
    require(result == data["results"], "Rebuild changed")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="Private root containing cloudchain/v1")
    args = parser.parse_args()
    data, ledger = read(RECORD), read(LEDGER)
    result = replay(data, ledger, args.root)
    print(f"{result['links']} links, 2 unresolved, {result['chips_per_ultraserver']} chips/design")
    print("6 HumanEval means. Added GPU kWh and per-call J difference", result["scenario"])
    if args.root is not None:
        print("Verified 7 archived sources and re-extracted Tables 1 and 3")


if __name__ == "__main__":
    main()
