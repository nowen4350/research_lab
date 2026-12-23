"""Rebuild the lab's declaration index from the pinned Lean environment."""

import argparse
import json
import os
import re
import subprocess
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUTPUT = HERE / "declarations.json"
DECL = re.compile(
    r"^\s*(?:@\[[^]]+\]\s*)?(?:(?:noncomputable|private|protected)\s+)*"
    r"(theorem|lemma|def|abbrev|structure|inductive)\s+([^\s:({]+)"
)


def modules():
    paths = {}
    for library in ("Studies", "ResearchLab"):
        for path in (HERE / library).rglob("*.lean"):
            paths[".".join(path.relative_to(HERE).with_suffix("").parts)] = path
    for path in ROOT.glob("research/*/*.lean"):
        if path.stem in paths:
            raise ValueError(f"Duplicate standalone module {path.stem}")
        paths[path.stem] = path
    return dict(sorted(paths.items()))


def trace(paths):
    with TemporaryDirectory() as tmp:
        imports = []
        for name, path in paths.items():
            if HERE in path.parents:
                continue
            imports.append(f"import {name}\n")
            compiled = subprocess.run(
                ["lean", "-o", f"{tmp}/{name}.olean", path.name],
                cwd=path.parent,
                text=True,
                stdout=subprocess.PIPE,
            )
            if compiled.returncode:
                raise SystemExit(f"Could not compile {path}:\n{compiled.stdout}")
        script = Path(tmp) / "Trace.lean"
        script.write_text("".join(imports) + (HERE / "Trace.lean").read_text())
        env = os.environ.copy()
        env["LEAN_PATH"] = os.pathsep.join([tmp, env.get("LEAN_PATH", "")])
        env["LAB_MODULES"] = " ".join(paths)
        raw = subprocess.run(
            ["lake", "env", "lean", script], cwd=HERE, env=env, text=True, stdout=subprocess.PIPE
        )
        if raw.returncode:
            raise SystemExit(raw.stdout)
        return [json.loads(line[4:]) for line in raw.stdout.splitlines() if line.startswith("LAB ")]


def index(paths, rows):
    # Structure projections and compiler-generated names share source ranges.
    # Match each named source declaration to its own compiler entry.
    declarations = defaultdict(list)
    uses = {}
    for module, name, line, refs in rows:
        declarations[module, line].append(name)
        uses[name] = refs
    named, files = {}, {}
    for module, path in paths.items():
        file = path.relative_to(ROOT).as_posix()
        files[file] = sha256(path.read_bytes()).hexdigest()
        for line, text in enumerate(path.read_text().splitlines(), 1):
            if match := DECL.match(text):
                kind, short = match.groups()
                hits = [
                    name
                    for name in declarations[module, line]
                    if name == short or name.endswith("." + short)
                ]
                if len(hits) != 1 or hits[0] in named:
                    raise ValueError(f"Unmatched Lean declaration {file}:{line} {short}: {hits}")
                named[hits[0]] = {"kind": kind, "path": file, "line": line}
    if not named:
        raise ValueError("No declarations found")

    def dependencies(name):
        # Stop at the next named declaration. Follow hidden proof helpers, and
        # attribute projections and constructors to their owning type.
        todo, seen, found = list(uses[name]), {name}, set()
        while todo:
            dep = todo.pop()
            if dep in seen:
                continue
            seen.add(dep)
            if dep in named or dep not in uses:
                found.add(dep)
            else:
                todo.extend(uses[dep])
                owner = dep.rpartition(".")[0]
                if owner in named and owner != name:
                    found.add(owner)
        return sorted(found)

    for name, info in named.items():
        info["uses"] = dependencies(name)
    return {"sources": files, "declarations": named}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    paths = modules()
    result = index(paths, trace(paths))
    text = json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text() != text:
            raise SystemExit("Stale proof links. Run just proof-links and review the diff.")
    else:
        OUTPUT.write_text(text)
    items = result["declarations"]
    print(f"{len(items)} named declarations, {sum(len(d['uses']) for d in items.values())} uses")


if __name__ == "__main__":
    main()
