"""Extract reproducible facts from versioned files. Never open private notebooks or raw inputs."""

import ast
import csv
import hashlib
import json
import os
import posixpath
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit

from check_docs import scan
from graph import unique_object

URL = re.compile(r"""https?://[^\s<>"'\x60\[\]{}]+""")
ID = re.compile(
    r"\b(?:pmid[: ]+\d{1,13}|arxiv[: ]+\d{4}\.\d{4,5}(?:v\d+)?|NCT\d{8}|PMC\d+)\b", re.I
)
DOI = re.compile(r"(?<![/\w])10\.\d{4,9}/[-._;()/:a-z0-9]+", re.I)
DIGEST = re.compile(r"[0-9a-f]{64}")


def indexed(root, commit=None):
    commit = commit or os.environ.get("RESEARCH_LAB_REPLAY_COMMIT")
    command = ["git", "ls-files", "-z"]
    if commit:
        if not re.fullmatch(r"[a-f0-9]{40}", commit):
            raise ValueError("Expected a full replay commit")
        command = ["git", "ls-tree", "--full-tree", "-rz", "--name-only", commit]
    names = subprocess.check_output(command, cwd=root).decode().split("\0")[:-1]
    if not names:
        raise ValueError("No files in the Git index")
    files = set(names)
    for name in files:
        path = root / name
        if name.startswith(".local/") or path.resolve() != path or not path.is_file():
            raise ValueError(f"Expected regular repository file {name}")
    return files


def category(path):
    if path.suffix == ".md":
        if path.stem.endswith("protocol") or path.stem in {"reader-guide", "policy-form"}:
            return "protocol"
        if path.parts[0] == "research" and len(path.parts) >= 3:
            return "paper"
        return "guide"
    if path.suffix == ".lean":
        return "lean-file"
    if path.suffix in {".csv", ".sha256"}:
        return "record"
    if path.suffix == ".json":
        return {"releases": "release", "research": "record", "data": "manifest"}.get(
            path.parts[0], "index"
        )
    if path.name.startswith("test_"):
        return "test"
    if path.suffix in {".py", ".pl", ".sql", ".js", ".plan"} and path.parts[0] == "research":
        return "program"
    return "file"


def reference(db, ref):
    if ref.startswith("repo:"):
        return ref[5:]
    if ref.startswith("data:"):
        return db.node(ref, "dataset")
    if ref.startswith(("pmid:", "arxiv:", "pmc:", "doi:")):
        return db.node(ref, "article")
    if ref.startswith("nct:"):
        return db.node(ref, "registry")
    url = urlsplit(ref)
    path = unquote(url.path.strip("/"))
    host = url.hostname
    if host == "pubmed.ncbi.nlm.nih.gov" and path.isdigit():
        return db.node(f"pmid:{path}", "article")
    if host == "pmc.ncbi.nlm.nih.gov" and re.fullmatch(r"articles/PMC\d+", path):
        return db.node("pmc:" + path[12:], "article")
    if host in {"doi.org", "dx.doi.org"}:
        return db.node(f"doi:{path.lower()}", "article")
    if host in {"arxiv.org", "www.arxiv.org"} and path.startswith(("abs/", "pdf/", "html/")):
        code = path.partition("/")[2].removesuffix(".pdf")
        if re.fullmatch(r"(?:\d{4}\.\d{4,5}|[\w.-]+/\d{7})(?:v\d+)?", code):
            return db.node("arxiv:" + code, "article")
    if host == "clinicaltrials.gov" and re.fullmatch(r"study/NCT\d+", path):
        return db.node("nct:" + path[6:], "registry")
    source = db.node(ref, "source")
    if path.lower().endswith(".pdf") and url.fragment.startswith("page="):
        base = db.node(ref.partition("#")[0], "source")
        db.link(source, "page_of", base, ref)
    return source


def mentions(db, file, text, locator):
    for match in ID.finditer(text):
        value = match.group().lower()
        if value.startswith("nct"):
            ref = "nct:" + value.upper()
        elif value.startswith("pmc"):
            ref = "pmc:" + value[3:]
        else:
            ref = re.sub(r"[: ]+", ":", value)
        db.link(file, "mentions", reference(db, ref), locator)
    for match in DOI.finditer(text):
        value = match.group().rstrip(".,;:").lower()
        while value.count(")") > value.count("(") and value.endswith(")"):
            value = value[:-1]
        db.link(file, "mentions", reference(db, "doi:" + value), locator)


def markdown(db, file, text, files):
    headings = []
    links, anchors = scan(text, headings=headings)
    db.anchors[file] = anchors
    # A correction to a calibration can affect one section of a longer paper.
    lines = text.splitlines(keepends=True)
    db.locations[file] = hashlib.sha256(text.encode()).hexdigest()
    for i, (name, level, start) in enumerate(headings):
        end = next((n for _, h, n in headings[i + 1 :] if h <= level), len(lines))
        section = "".join(lines[start:end])
        db.locations[f"{file}#{name}"] = hashlib.sha256(section.encode()).hexdigest()
    hrefs = set(links)
    for href in hrefs:
        parts = urlsplit(href)
        if parts.scheme in {"http", "https"}:
            target = reference(db, href)
        elif parts.scheme or parts.netloc or not parts.path:
            continue
        else:
            target = posixpath.normpath(
                posixpath.join(posixpath.dirname(file), unquote(parts.path))
            )
            if target not in files:
                target = posixpath.normpath(f"{target}/README.md")
            if target not in files:
                continue  # directory without a README, checked by check_docs
        if target != file:
            db.link(file, "references", target, f"{file} · {href}")
    for i, line in enumerate(text.splitlines(), 1):
        mentions(db, file, line, f"{file}:{i}")
        for match in URL.finditer(line):
            if any(line.startswith(h, match.start()) for h in hrefs):
                continue
            ref = match.group().rstrip(".,);")
            db.link(file, "mentions", reference(db, ref), f"{file}:{i}")


def program(db, file, text, files):
    # Static references are leads. Conditional imports and fixtures are common.
    here = Path(file).parent
    tree = ast.parse(text, file)
    # A single literal SOURCE plus a single SHA256 constant is the archive
    # convention used by the lab's selection, transit and replication scripts.
    constants = [
        (stmt.targets[0].id, stmt.value.value, f"{file}:{stmt.lineno}")
        for stmt in tree.body
        if isinstance(stmt, ast.Assign)
        and len(stmt.targets) == 1
        and isinstance(stmt.targets[0], ast.Name)
        and isinstance(stmt.value, ast.Constant)
        and isinstance(stmt.value.value, str)
    ]
    urls = [
        (v, at)
        for k, v, at in constants
        if k in {"SOURCE", "URL"} and v.startswith(("http://", "https://"))
    ]
    pins = [
        (v, at)
        for k, v, at in constants
        if k in {"SHA", "SHA256", "DIGEST"} and DIGEST.fullmatch(v)
    ]
    if len(urls) == len(pins) == 1:
        (url, url_at), (digest, at) = urls[0], pins[0]
        key = db.node("sha256:" + digest, "input")
        db.link(file, "pins", key, at)
        db.link(key, "origin", reference(db, url), url_at)
    for expr in ast.walk(tree):
        at = f"{file}:{getattr(expr, 'lineno', 0)}"
        if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
            value = expr.value
            if DIGEST.fullmatch(value):
                db.link(file, "mentions", db.node("sha256:" + value, "input"), at)
            if URL.fullmatch(value):
                db.link(file, "references", reference(db, value), at)
            if len(value) < 220 and (here / value).as_posix() in files:
                target = (here / value).as_posix()
                if target != file:
                    db.link(file, "mentions", target, at)
        elif isinstance(expr, ast.Import | ast.ImportFrom):
            if isinstance(expr, ast.Import):
                names = [a.name for a in expr.names]
            else:
                names = [expr.module] if expr.module else [a.name for a in expr.names]
            for name in names:
                path = name.replace(".", "/")
                for target in [
                    f"{here}/{path}.py",
                    f"{path}.py",
                    f"{path}/__init__.py",
                    f"{here.parent}/{path}.py",
                ]:
                    if target in files and target != file:
                        db.link(file, "imports", target, at)
                        break


def archive_entry(db, file, at, title, key, suffix=""):
    """A whole manifest depends on every entry. A selected entry pins just its own bytes."""
    item = db.node(at, "entry", title=title)
    db.link(item, "pins", key, at + suffix)
    db.link(file, "contains", item, at)
    db.link(item, "listed_in", file, at)


def manifest(db, file, value, pointer=""):
    """Index URLs and byte identities at their exact location, including nested locks."""
    at = file + "#" + pointer
    # Reuse the manifest traversal so a reviewed field must match an actual
    # JSON Pointer. Include the value in comparisons across releases.
    field = "field:" + at
    if field in db.incoming:
        if not pointer or isinstance(value, bool) or not isinstance(value, int | float):
            raise ValueError(f"Expected a numeric field at {at}")
        literal = json.dumps(value, allow_nan=False)
        title = f"{pointer.rsplit('/', 1)[-1]} = {literal}"
        db.node(field, "field", title=title, value=value)
        db.link(field, "field_of", file, at)
    if isinstance(value, dict):
        pmid = str(value.get("pmid", ""))
        if pmid.isdigit() and 0 < len(pmid) <= 13:
            db.link(file, "mentions", reference(db, "pmid:" + pmid), at)
        doi = value.get("doi")
        if isinstance(doi, str) and re.fullmatch(r"10\.\d{4,9}/\S+", doi):
            db.link(file, "mentions", reference(db, "https://doi.org/" + doi), at)
        digest = value.get("sha256")
        if isinstance(digest, str) and DIGEST.fullmatch(digest):
            key = db.node("sha256:" + digest, "input")
            if isinstance(value.get("url"), str):
                db.link(key, "origin", reference(db, value["url"]), at)
                # One release may include tables or years absent from an analysis.
                # A reviewed link can select only the entries the analysis read.
                if pointer:
                    archive_entry(db, file, at, pointer.rsplit("/", 1)[-1], key, "/sha256")
        items = value.items()
    elif isinstance(value, list):
        if (
            len(value) == 2
            and all(isinstance(v, str) for v in value)
            and URL.fullmatch(value[0])
            and DIGEST.fullmatch(value[1])
        ):
            key = db.node("sha256:" + value[1], "input")
            db.link(key, "origin", reference(db, value[0]), at)
            if pointer:
                archive_entry(db, file, at, pointer.rsplit("/", 1)[-1], key, "/1")
        items = enumerate(value)
    elif isinstance(value, str):
        if DIGEST.fullmatch(value):
            key = db.node("sha256:" + value, "input")
            db.link(file, "pins", key, at)
            if file.startswith("releases/") and pointer.startswith("/files/"):
                name = pointer.removeprefix("/files/").replace("~1", "/").replace("~0", "~")
                archive_entry(db, file, at, name, key)
        elif value.startswith(("https://", "http://")) and not re.search(r"\s", value):
            db.link(file, "references", reference(db, value), at)
        else:
            mentions(db, file, value, at)
            for ref in URL.findall(value):
                db.link(file, "mentions", reference(db, ref.rstrip(".,);")), at)
        return
    else:
        return
    for label, part in items:
        name = str(label).replace("~", "~0").replace("/", "~1")
        manifest(db, file, part, f"{pointer}/{name}")


def readings(db, file, text):
    """The reviewed public effect and cohort tables name their source publications."""
    papers = {"effects.csv": ("pmid",), "cohort_review.csv": ("earlier", "later")}
    fields = (
        papers.get(Path(file).name, ()) if file.startswith("research/evidence-frontier/") else ()
    )
    for i, row in enumerate(csv.DictReader(text.splitlines()), 2):
        for field in fields:
            if not re.fullmatch(r"\d{1,13}", row[field]):
                raise ValueError(f"Invalid source PMID at {file}:{i}")
            db.link(file, "uses_data", reference(db, "pmid:" + row[field]), f"{file}:{i} · {field}")
        for value in row.values():
            mentions(db, file, value, f"{file}:{i}")


def notebook(db, docs):
    findings = {r["id"]: r for r in docs["frontier/findings.json"]}
    for row in docs["frontier/agenda.json"]:
        ref = row["id"]
        q = db.node("q:" + ref, "question", title=row["question"])
        for relation in ("needs", "related"):
            for target in row.get(relation, []):
                db.link(q, relation, "q:" + target, "frontier/agenda.json#" + ref)
        for source in row.get("sources", []):
            db.link(
                q,
                source["kind"],
                reference(db, source["ref"]),
                "frontier/agenda.json#" + ref,
                source["body"],
            )
        result = findings.get(ref, row.get("answer"))
        if result:
            at = "frontier/" + ("findings" if ref in findings else "agenda") + ".json#" + ref
            precise = any(e.dependency and e.review for e in db.outgoing.get(q, ()))
            relation = "answer_location" if precise else "answer"
            db.link(q, relation, reference(db, result["ref"]), at, result["body"])
    for row in docs["frontier/progress.json"]:
        db.link(
            "q:" + row["id"],
            "progress",
            reference(db, row["ref"]),
            "frontier/progress.json#" + row["id"],
        )
    for file, data in docs.items():
        if not file.startswith("frontier/graphs/"):
            continue
        for i, row in enumerate(data["links"]):
            link = reference(db, row["source"])
            db.link("q:" + data["question"], "lists", link, file)
            db.link(
                link,
                row["relation"],
                reference(db, row["target"]),
                f"{file}#/links/{i} · " + row.get("locator", row.get("snapshot", "")),
                row.get("reason", ""),
            )


def proofs(db, record, files):
    expected = {
        file
        for file in files
        if file.endswith(".lean")
        and file.startswith(("proofs/ResearchLab/", "proofs/Studies/", "research/"))
    }
    if not expected or expected != set(record["sources"]):
        raise ValueError("Missing or extra proof modules. Run just proof-links.")
    for path, digest in record["sources"].items():
        if db.nodes[path]["sha256"] != digest:
            raise ValueError(f"Stale declarations for {path}. Run just proof-links.")
        tool = (
            "proofs/lean-toolchain"
            if path.startswith("proofs/")
            else str(Path(path).with_name("lean-toolchain"))
        )
        db.link(path, "toolchain", tool, path)
    for name, item in record["declarations"].items():
        kind = "theorem" if item["kind"] in {"theorem", "lemma"} else "definition"
        key = db.node("lean:" + name, kind)
        at = f"{item['path']}:{item['line']}"
        db.link(key, "defined_in", item["path"], at)
        for used in item["uses"]:
            if ":" in used:
                module, _, decl = used.partition(":")
                vendor = module.split(".")[0]
                source = f"proofs/vendor/{vendor}/" + module.replace(".", "/") + ".lean"
                target = db.node("vendor:" + decl, "vendor")
                db.link(target, "defined_in", source, source)
            else:
                target = "lean:" + used
            db.link(key, "lean_uses", target, at)


def build(db, root, commit=None):
    commit = commit or os.environ.get("RESEARCH_LAB_REPLAY_COMMIT")
    files = indexed(root, commit) - {"frontier/knowledge-index.md"}  # exclude derived reading copy
    db.base = (
        commit or subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    )
    docs = {}
    for file in sorted(files):
        raw = (root / file).read_bytes()
        kind = category(Path(file))
        metadata = {"sha256": hashlib.sha256(raw).hexdigest()}
        if file.endswith(".md"):
            text = raw.decode()
            title = next((s[2:] for s in text.splitlines() if s.startswith("# ")), file)
            metadata["title"] = title
            markdown(db, file, text, files)
        elif file.endswith(".json"):
            data = docs[file] = json.loads(raw, object_pairs_hook=unique_object)
            if kind == "release":
                db.link(file, "revision", db.node("git:" + data["commit"], "revision"), file)
            if file == "proofs/lake-manifest.json":
                for dep in data["packages"]:
                    revision = db.node("git:" + dep["rev"], "revision")
                    db.link(file, "revision", revision, file)
                    db.link(revision, "origin", reference(db, dep["url"]), file)
        elif file.endswith(".csv"):
            readings(db, file, raw.decode())
        elif file.endswith(".sha256"):
            digest = raw.decode().strip()
            if not DIGEST.fullmatch(digest):
                raise ValueError(f"Invalid recorded digest in {file}")
            db.link(file, "pins", db.node("sha256:" + digest, "input"), file)
        elif file.endswith(".lean"):
            for line, text in enumerate(raw.decode().splitlines(), 1):
                site = f"{file}:{line}"
                if text.startswith("example "):
                    example = db.node("example:" + site, "example", title=text)
                    db.link(example, "defined_in", file, site)
                if "import Mathlib." in text:
                    db.link(file, "imports", "proofs/lake-manifest.json", site, text.strip())
        elif kind == "program":
            text = raw.decode()
            if file.endswith(".py"):
                program(db, file, text, files)
            for i, line in enumerate(text.splitlines(), 1):
                mentions(db, file, line, f"{file}:{i}")
        db.node(file, kind, **metadata)
    proofs(db, docs["proofs/declarations.json"], files)
    for file, data in docs.items():
        if file.startswith("frontier/lineage/"):
            db.add_reviews(file, data)
    for file, data in docs.items():
        if not file.startswith("frontier/") and file != "proofs/declarations.json":
            manifest(db, file, data)
    db.register_papers(docs.get("frontier/full-papers.json", {}))
    notebook(db, docs)
    for file in sorted(files):
        digest = "sha256:" + db.nodes[file]["sha256"]
        if digest in db.nodes:
            db.link(file, "same_bytes", digest, file)
