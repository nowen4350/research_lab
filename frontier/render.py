"""Render or check the public research questions without opening any private notebook."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import graph
import question_ledger as book


def citation(ref, label=None):
    family, key = ref.split(":", 1)
    if family == "repo":
        target = (book.HERE.parent / key).resolve()
        if not target.is_relative_to(book.HERE.parent) or not target.is_file():
            raise ValueError(f"Missing repository source {ref}")
        return f"[{label or key}](../{key})"
    if family == "https":
        return f"[{label or 'Background'}]({ref})"
    roots = {
        "pmid": "https://pubmed.ncbi.nlm.nih.gov/",
        "arxiv": "https://arxiv.org/abs/",
        "nct": "https://clinicaltrials.gov/study/",
    }
    return f"[{label or ref}]({roots[family]}{key})"


def anchor(key):
    return key.replace(".", "-")


def link(key):
    return f"[{key}](#{anchor(key)})"


def render():
    book.current_steps()  # A public build must fail on stale progress, even with no ready work.
    agenda, results = book.catalog()
    entries = {e["id"]: e for e in agenda}
    with TemporaryDirectory() as tmp, book.connect(Path(tmp) / "index", create=True) as db:
        book.seed(db, agenda, results)
        rows = book.queue(db, ready=False)
        goal_steps = book.queue(db, goal="lab.challenge")
        if any(r["status"] != "resolved" and r["id"] in results for r in rows):
            raise ValueError("Published finding still has an unresolved prerequisite")

    if len({anchor(k) for k in entries}) != len(entries):
        raise ValueError("Question anchors must be unique")
    goal = entries["lab.challenge"]
    lines = [
        "# The research frontier",
        "",
        f"**{goal['question']}**",
        "",
        goal["reason"],
        "",
        "This page shows the public questions and checks. "
        "[Create a local notebook](README.md) to follow dependencies and keep your own notes.",
        "",
    ]
    if goal_steps:
        lines.extend(["## What can advance the main question now?", ""])
        for row in goal_steps:
            lines.append(f"- {link(row['id'])} · {row['question']}")
        lines.extend(["", "Run `python3 frontier next --goal lab.challenge` after `init`.", ""])
    for state, title in (
        ("ready", "Ready to investigate"),
        ("blocked", "Waiting for evidence"),
        ("resolved", "Checks with results"),
    ):
        group = [r for r in rows if r["status"] == state]
        lines.extend([f"## {title} ({len(group)})", ""])
        for row in group:
            key = row["id"]
            e = entries[key]
            lines.extend([f'<a id="{anchor(key)}"></a>', "", f"### {e['question']}", ""])
            if result := e.get("answer") or results.get(key):
                lines.append(result["body"] + " " + citation(result["ref"], "Read the check"))
            else:
                step = row["next_step"]
                if "progress_ref" in row:
                    step += " " + citation(row["progress_ref"], "Continue here")
                lines.extend([e["reason"], "", step, "", "**Test**  " + e["test"]])
            lines.append("")
            info = [f"`{key}`"]
            if state != "resolved":
                info.append(f"{e['kind']} · about {e['minutes']} min for the next step")
            if e.get("needs"):
                info.append("Needs " + ", ".join(map(link, e["needs"])))
            refs = [citation(note["ref"]) for note in e.get("sources", [])]
            lines.extend([" · ".join(info + refs), ""])
    return "\n".join(lines)


def check(page, root=book.HERE):
    """Test the reading copy and the JSON → SQLite → JSON round trip in isolation."""
    if page != (root / "questions.md").read_text():
        raise ValueError("Regenerate frontier/questions.md with frontier/render.py")
    paths = sorted((root / "graphs").glob("*.json"))
    if not paths:
        raise ValueError("No public graphs to verify")
    with TemporaryDirectory() as tmp, book.connect(Path(tmp) / "proof", create=True) as db:
        questions, links = graph.load_catalog(db, root)
        if graph.load_catalog(db, root) != (0, 0):
            raise ValueError("A repeated import added records")
        # A question may draw on several reviewed files with some links in common.
        expected = {}
        for path in paths:
            original = graph.parse(path.read_bytes())
            edges = expected.setdefault(original["question"], {})
            for edge in original["links"]:
                edges[edge["source"], edge["relation"], edge["target"]] = edge
        for key, edges in expected.items():
            combined = graph.document(key, [edges[k] for k in sorted(edges)])
            if graph.select(db, key) != combined:
                raise ValueError(f"Graph differs after import and export for {key}")
        return questions, len(paths), links


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    if parser.parse_args().check:
        questions, graphs, edges = check(render())
        print(f"Verified {questions} public questions and {edges} links in {graphs} graph files.")
    else:
        print(render(), end="")
