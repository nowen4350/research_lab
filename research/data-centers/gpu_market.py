"""Count the public fields in one dated GPU Mart snapshot. Never infer private stock."""

import re
from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass
from html import unescape
from pathlib import Path
from urllib.parse import urljoin

from ledger import archive, read, report

SITE = "https://gpumart.com/"
IDENTIFIER = r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}"


def text(fragment):
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", fragment)).split())


def field(fragment, key):
    (value,) = re.findall(rf'data-testid="{key}"[^>]*>(.*?)</(?:span|p)>', fragment, re.S)
    return text(value)


def identity(fragment):
    (paragraph,) = re.findall(r'<p data-testid="row-id".*?</p>', fragment, re.S)
    (uuid,) = re.findall(IDENTIFIER, text(paragraph))
    return uuid


@dataclass(frozen=True)
class Listing:
    title: str
    url: str
    category: str
    private: bool
    sold: bool


def rows(page):
    result = {}
    blocks = re.findall(r'<li data-testid="listing-row"[^>]*>.*?</li>', page, re.S)
    if not blocks or len(blocks) != page.count('data-testid="row-id"'):
        raise ValueError("Empty or incomplete listing page")
    for block in blocks:
        key = identity(block)
        if key in result:
            raise ValueError("Repeated listing ID")
        ((path, title),) = re.findall(r'<h2[^>]*><a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', block)
        private = 'data-testid="listing-private"' in block
        sold = 'data-testid="listing-sold"' in block
        if private != ('data-teaser="true"' in block) or not path.startswith("/listings/"):
            raise ValueError("Unexpected listing visibility or path")
        result[key] = Listing(
            text(title),
            urljoin(SITE, unescape(path)),
            field(block, "listing-category"),
            private,
            sold,
        )
    return result


def load(root, manifest):
    return {
        info["url"]: archive(root, name, manifest).read_text()
        for name, info in read(manifest).items()
    }


def category(pages, label):
    """Follow every public cursor in the archive. IDs identify posts only."""
    result = {}
    url = SITE + "listings?category=" + label
    while url:
        page = pages[url]
        group = rows(page)
        if result.keys() & group.keys() or any(row.category != label for row in group.values()):
            raise ValueError("Repeated ID or wrong category across pages")
        result.update(group)
        links = re.findall(r'href="([^"]+)" rel="next"', page)
        url = urljoin(SITE, unescape(links[0])) if links else None
        if len(links) > 1 or (url and not url.startswith(SITE + "listings?category=" + label)):
            raise ValueError("Ambiguous pagination")
    return result


def facts(page):
    pairs = re.findall(r"<dt[^>]*>(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>", page, re.S)
    if not pairs:
        raise ValueError("No public detail fields")
    # Some pages give availability twice, in specifications and commercial terms.
    fields = {}
    for label, value in pairs:
        name = text(label)
        if name in {"Condition", "Rack density"}:
            if name in fields:
                raise ValueError(f"Repeated {name}")
            fields[name] = text(value)
    return fields


def details(group, pages):
    for key, row in group.items():
        if not row.private and not row.sold:
            page = pages[row.url]
            if identity(page) != key:
                raise ValueError("Detail does not belong to listing")
            yield field(page, "listing-detail-status"), facts(page)


def cancellations(group):
    """Read only explicit multiples. Treat the three posts as distinct in this scenario."""
    lots = []
    for row in group.values():
        if not re.search(r"\bcancell?ed order\b", row.title, re.I):
            continue
        if not row.private or row.sold:
            raise ValueError("Recheck canceled lot status")
        count = int(row.title.split()[0])
        if "GB300 NVL72 Racks" in row.title:
            lots.append((count, 72))
        elif "8x B300" in row.title:
            lots.append((count, 8))
        else:
            raise ValueError("Unrecognized canceled lot")
    return {"posts": len(lots), "gpu_positions_if_distinct": sum(a * b for a, b in lots)}


def hardware(group, pages):
    sold = sum(row.sold for row in group.values())
    private = sum(row.private and not row.sold for row in group.values())
    terms = re.compile(r"\b(used|refurbished|recertified|rebuilt)\b", re.I)
    titles = [row for row in group.values() if terms.search(row.title)]
    conditions = Counter()
    for status, fields in details(group, pages):
        condition = fields.get("Condition", "unspecified")
        if status != "Available" or condition not in {"New", "Used", "unspecified"}:
            raise ValueError("Recheck hardware status")
        conditions[condition] += 1
    missing = private + conditions["unspecified"]
    if not conditions or conditions.total() + private + sold != len(group):
        raise ValueError("Hardware counts do not reconcile")
    return {
        "posts": len(group),
        "sold_badge": sold,
        "private_without_sold_badge": private,
        "public_conditions": dict(conditions),
        "used_if_missing_all_no_or_all_yes": [conditions["Used"], conditions["Used"] + missing],
        "title_mentions_secondhand_terms": len(titles),
        "of_these_marked_sold": sum(row.sold for row in titles),
        "canceled": cancellations(group),
    }


def rack_kw(label):
    """Use the high endpoint of a stated range. Leave unquantified designs unknown."""
    if not re.search(r"\d", label):
        return None
    match = re.fullmatch(
        r"(?:up to |about )?(?:\d+ to )?(\d+(?:\.\d+)?) kW(?: per (?:cabinet|rack).*)?",
        label,
        re.I,
    )
    if not match:
        raise ValueError("Unrecognized rack density")
    return float(match[1])


def space(group, pages):
    (request,) = (s for url, s in pages.items() if url.startswith(SITE + "rfqs/"))
    if field(request, "rfq-detail-status") != "Open":
        raise ValueError("Request status changed")
    # The same description also appears in page metadata and the app's scripts.
    (main,) = re.findall(r"<main\b[^>]*>(.*?)</main>", request, re.S)
    brief = text(main)
    (kw,) = re.findall(r"minimum (\d+) kW per rack", brief)
    for need in ("2.5 MW", "16 NVIDIA GB300 NVL72 racks", "direct-to-chip", "Q1 2027"):
        if need not in brief:
            raise ValueError(f"Recheck request for {need}")
    statuses = Counter()
    ratings = []
    for status, fields in details(group, pages):
        statuses[status] += 1
        value = rack_kw(fields.get("Rack density", ""))
        if value is not None:
            ratings.append(value)
    if not ratings or not statuses.keys() <= {"Available", "Coming soon"}:
        raise ValueError("Recheck facility specifications")
    return {
        "posts": len(group),
        "sold_badge": sum(row.sold for row in group.values()),
        "private_without_sold_badge": sum(row.private and not row.sold for row in group.values()),
        "public_statuses": dict(statuses),
        "request_min_kw_per_rack": int(kw),
        "numeric_rack_density_fields": len(ratings),
        "highest_displayed_kw": max(ratings),
        "at_least_requested_density": sum(r >= int(kw) for r in ratings),
    }


def run(root):
    gpu = load(root, "gpu-offer-files.json")
    colo = load(root, "colo-offer-files.json")
    first = rows(gpu[SITE + "listings"])
    cards = category(gpu, "GPUs")
    halls = category(colo, "Colo")
    all_rows = cards | halls
    if cards.keys() & halls.keys() or any(all_rows.get(k) != v for k, v in first.items()):
        raise ValueError("Front page and category feeds disagree")
    if "72 NVIDIA Blackwell Ultra GPUs" not in text(
        gpu["https://www.nvidia.com/en-us/data-center/gb300-nvl72/"]
    ) or "RFQ demand is not booked sales" not in text(gpu[SITE]):
        raise ValueError("Recheck units and broker scope")
    return {
        "front_page": dict(Counter(row.category for row in first.values())),
        "hardware": hardware(cards, gpu),
        "space": space(halls, colo),
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--show", action="store_true")
    args = parser.parse_args()
    report(run(args.root), "gpu-market-results.json", args.show)
