"""Check links among indexed Markdown files and make every study discoverable."""

import posixpath
import re
import subprocess
from collections import defaultdict
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
MARKDOWN = MarkdownIt().enable("table")


def scan(text, *, headings=None):
    links, anchors = [], set()
    heading = False
    for block in MARKDOWN.parse(text):
        if block.type == "heading_open":
            heading = True
            level = int(block.tag[1:])
        if block.type == "inline":
            if heading:
                title = "".join(
                    t.content for t in block.children if t.type in ("text", "code_inline")
                )
                slug = re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
                key, index = slug, 0
                while key in anchors:
                    index += 1
                    key = f"{slug}-{index}"
                anchors.add(key)
                if headings is not None and block.map:
                    headings.append((key, level, block.map[0]))
                heading = False
            for t in block.children:
                if t.type in ("link_open", "image"):
                    links.append(t.attrGet("href" if t.type == "link_open" else "src"))
        if block.type in ("html_block", "inline"):
            anchors.update(re.findall(r'<a\s+id=["\']([^"\']+)["\']', block.content))
    return links, anchors


def check(root, files):
    docs = {path: scan((root / path).read_text()) for path in files if path.endswith(".md")}
    directories = {str(folder) for name in files for folder in PurePosixPath(name).parents}
    targets = defaultdict(set)
    errors = []
    count = 0
    for source, (links, _) in docs.items():
        for href in links:
            parts = urlsplit(href)
            if parts.scheme or parts.netloc:
                continue
            count += 1
            path = unquote(parts.path)
            target = (
                posixpath.normpath(posixpath.join(posixpath.dirname(source), path))
                if path
                else source
            )
            if target not in files and posixpath.normpath(f"{target}/README.md") in files:
                target = posixpath.normpath(f"{target}/README.md")
            if target not in files and (target not in directories or parts.fragment):
                errors.append(f"{source} links outside the published files via {href}")
            elif (
                target in docs and parts.fragment and unquote(parts.fragment) not in docs[target][1]
            ):
                errors.append(f"{source} links to a missing section via {href}")
            targets[source].add(target)
    studies = {
        PurePosixPath(p).parts[1]
        for p in files
        if p.startswith("research/") and len(PurePosixPath(p).parts) >= 3
    }
    for name in sorted(studies):
        entry = f"research/{name}/README.md"
        if entry not in docs or entry not in targets["research/README.md"]:
            errors.append(f"Missing study entry or index link for {name}")
    if not docs or not count or not studies:
        errors.append("Expected study folders and local documentation links")
    if errors:
        raise ValueError("\n".join(errors))
    return len(docs), count, len(studies)


def main():
    paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    files = set(paths[:-1])
    docs, links, studies = check(ROOT, files)
    print(f"Checked {links} local links in {docs} documents and {studies} study entries.")


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        raise SystemExit(str(error)) from None
