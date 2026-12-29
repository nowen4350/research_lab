"""Reading copy of the reviewed links. The graph also includes all ordinary references."""

from collections import Counter, defaultdict
from pathlib import Path


def label(text):
    return text.replace("|", r"\|").replace("[", r"\[").replace("]", r"\]")


def render(db):
    def link(key, name=None):
        node = db.nodes[key]
        term = name or Path(key).name
        prefix, _, code = key.partition(":")
        if prefix in {"http", "https"}:
            return f"[{label(name or key.split('/')[2])}]({key})"
        urls = {
            "pmid": "https://pubmed.ncbi.nlm.nih.gov/",
            "pmc": "https://pmc.ncbi.nlm.nih.gov/articles/PMC",
            "arxiv": "https://arxiv.org/abs/",
            "nct": "https://clinicaltrials.gov/study/",
            "doi": "https://doi.org/",
        }
        if prefix in urls:
            return f"[{label(name or key)}]({urls[prefix]}{code})"
        if node["kind"] in {"theorem", "definition"}:
            location = next(e.locator for e in db.outgoing[key] if e.relation == "defined_in")
            file, line = location.rsplit(":", 1)
            return f"[{name or key[5:]}](../{file}#L{line})"
        if node["kind"] == "question":
            return f"[{key[2:]}](questions.md#{key[2:].replace('.', '-')})"
        if node["kind"] == "entry":
            return f"[{label(node['title'])}](../{key.partition('#')[0]})"
        if node["kind"] == "field":
            return f"[{label(node['title'])}](../{code.partition('#')[0]})"
        if node.get("review"):
            return f"[{label(name or key)}](../{node['review']})"
        if "sha256" in node:
            return f"[{label(term)}](../{key})"
        return f"`{label(key)}`"

    def group(keys):
        return " · ".join(link(k) for k in sorted(keys))

    def of_kind(kind):
        return sorted(k for k, v in db.nodes.items() if v["kind"] == kind)

    def affected(key, kind):
        return {k for k in db.affected([key]) if db.nodes[k]["kind"] == kind}

    def location(key):
        for e in sorted(db.incoming[key], key=lambda e: (db.nodes[e.source]["kind"] != "paper", e)):
            if e.review and e.dependency:
                return f"[Study](../{e.locator})"
        if db.nodes[key].get("status") == "withdrawn":
            return link(key, "Retired")
        raise ValueError(f"No reviewed use of {key}")

    papers, theorems = of_kind("paper"), of_kind("theorem")
    premises = Counter(db.nodes[k]["status"] for k in of_kind("assumption"))
    studies = defaultdict(list)
    for key in papers:
        studies[key.split("/")[1]].append(key)
    lines = [
        "# Papers, assumptions and proofs",
        "",
        "[How to follow a dependency](knowledge.md) · [Full papers](#full-papers) · "
        "[Challenges](#challenges) · "
        "[Most reused papers](#most-reused-papers) · [Assumptions](#assumptions) · "
        "[Claims](#claims) · [Models](#models) · [Evidence](#evidence) · "
        "[Papers](#papers) · [Proofs](#proofs)",
        "",
        f"{len(papers)} research documents across {len(studies)} studies, "
        f"{len(of_kind('model'))} model descriptions, "
        f"{len(of_kind('assumption'))} explicit premises, "
        f"{len(theorems)} named theorems and {len(of_kind('definition'))} definitions. "
        "These are connections to review. A link alone does not validate a finding.",
        "",
        "## Full papers",
        "",
        "These reports have a versioned [editorial review](../research/paper-standard.md). "
        "They count twice in `just knowledge priority`. Reuse counts remain unweighted.",
        "",
    ]
    for key in papers:
        paper = db.nodes[key]
        if entry := paper.get("full_paper"):
            title = link(key, paper["title"])
            lines.append(
                f"- {title} · v{label(entry['version'])} · "
                f"[Scope and checks](../{key}#{entry['review']}) · {link(entry['release'])}"
            )
    lines.extend(
        [
            "",
            "## Challenges",
            "",
            "| Item to revisit | Why | Papers to check |",
            "| --- | --- | --- |",
        ]
    )
    for key in sorted(db.nodes):
        item = db.nodes[key]
        challenges = [e for e in db.outgoing.get(key, ()) if e.relation == "challenged_by"]
        if challenges or item.get("status") in {"withdrawn", "contested"}:
            why = " ".join(sorted({e.reason for e in challenges})) or item.get("test", "")
            uses = group(affected(key, "paper"))
            lines.append(
                f"| {link(key)} · {label(item.get('title', ''))} | {label(why)} | {uses or '—'} |"
            )
    lines.extend(
        [
            "",
            "## Most reused papers",
            "",
            "Ranked by the number of other research documents that depend on each report. "
            "This follows recorded uses through claims. A citation alone does not count.",
            "",
            "| Report | Other reports | Where to start checking |",
            "| --- | ---: | --- |",
        ]
    )
    reused = [(count, key) for count, _, key in db.rank() if db.nodes[key]["kind"] == "paper"]
    for count, key in reused[:6]:
        uses = affected(key, "paper") - {key}
        lines.append(f"| {link(key, db.nodes[key]['title'])} | {count} | {group(uses)} |")
    lines.extend(
        [
            "",
            "## Assumptions",
            "",
            " · ".join(f"**{status.capitalize()}** {n}" for status, n in premises.most_common()),
            "",
            "Empirical means there is a recorded calibration. Using it for another decision "
            "still requires checking that the situation matches.",
            "",
            "The Papers column counts every report reachable through recorded dependencies. "
            "A correction may affect only one comparison in a report.",
            "",
            "| Premise and status | What could change the application? | Papers |",
            "| --- | --- | ---: |",
        ]
    )
    order = sorted(of_kind("assumption"), key=lambda k: -len(affected(k, "paper")))
    for key in order:
        meta = db.nodes[key]
        lines.append(
            f"| {location(key)} · **{meta['status']}** · {label(meta['title'])} "
            f"| {label(meta['test'])} {link(key)} | {len(affected(key, 'paper'))} |"
        )
    for kind, title, note in [
        (
            "claim",
            "Claims",
            "Other results are indexed with their papers.",
        ),
        (
            "model",
            "Models",
            "Each entry links to the study and the specification. "
            "Some models describe possible behavior or invented examples.",
        ),
        (
            "evidence",
            "Evidence",
            "These observations have individual records. The graph also indexes "
            "file hashes, release entries and cited publications.",
        ),
    ]:
        lines.extend(
            [
                "",
                f"## {title}",
                "",
                note,
                "",
                "| Entry | Basis | How to check it |",
                "| --- | --- | --- |",
            ]
        )
        for key in of_kind(kind):
            meta = db.nodes[key]
            inputs = {e.target for e in db.outgoing[key] if e.dependency}
            lines.append(
                f"| {location(key)} · {link(key)} · **{meta['status']}** · {label(meta['title'])} "
                f"| {group(inputs)} | {label(meta['test'])} |"
            )
    lines.extend(
        [
            "",
            "## Papers",
            "",
            f"Each row gives main inputs. {len(of_kind('protocol'))} protocols and forms "
            "are listed separately from papers in the graph. The full graph also tracks "
            "citations, individual file versions and question links. "
            "Use the file path with `just knowledge why` for the reasons.",
            "",
        ]
    )
    for topic, paths in sorted(studies.items()):
        lines.extend(
            [
                f"### {topic.replace('-', ' ').capitalize()}",
                "",
                "| Research document | Inputs and claims |",
                "| --- | --- |",
            ]
        )
        for key in paths:
            inputs = {
                e.target
                for e in db.outgoing[key]
                if e.review
                and e.dependency
                and e.relation != "applies"
                and db.nodes[e.target]["kind"] != "example"
            }
            if not inputs:
                inputs = {e.target for e in db.outgoing[key] if e.review and e.dependency}
            lines.append(
                f"| {link(key, db.nodes[key]['title'])} | {group(inputs) or 'Review needed'} |"
            )
        lines.append("")
    lines.extend(
        [
            "## Proofs",
            "",
            "The theorem opens at its source line. Direct uses come from Lean. "
            "The last column follows the dependency through to papers, proof guides "
            "and questions. A question can share a paper with several arguments.",
            "",
            "| Theorem | Direct lab lemmas | Where to recheck |",
            "| --- | --- | --- |",
        ]
    )
    for key in theorems:
        used = {e.target for e in db.outgoing[key] if db.nodes[e.target]["kind"] == "theorem"}
        rows = affected(key, "paper") | affected(key, "question") | affected(key, "guide")
        use = " · ".join(
            link(k, k.split("/")[-2] if k.endswith("/README.md") else None) for k in sorted(rows)
        )
        lines.append(f"| {link(key)} | {group(used) or '—'} | {use} |")
    lines.extend(["", "Regenerate with `just knowledge index > frontier/knowledge-index.md`.", ""])
    return "\n".join(lines)
