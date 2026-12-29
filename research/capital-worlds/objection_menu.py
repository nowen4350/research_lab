"""The complete filing day, including the same buyer's unopposed products.

An exploratory final check, conditional on the already known selected orders.
The counted rank placements assume exchangeability within cells. They are
sensitivity calculations. Feature and case selection were retrospective.
"""

from collections import Counter, defaultdict
from datetime import date
from math import comb, prod

from objection_archive import unpack
from objection_calls import scenarios
from objection_campaign_exercise import audit
from objection_forms import cells, decode_request
from objection_inputs import PREFIX, filename, old_book, sha
from objection_ledger import disposition
from objection_lock import DEV
from objection_release import artifact, exact
from objection_results import canonical, compact
from objection_sources import pdf_pages, require


def ranks(observations):
    """Within each group require the hits to have the smallest diameters.

    Give equal ranks to ties. Count tied choices within a boundary band.
    """
    grouped = defaultdict(list)
    for key, od, hit in observations:
        if not 0 < od[0] <= od[1]:
            raise ValueError("Bad diameter")
        grouped[key].append((od, hit))
    if not grouped:
        raise ValueError("Empty comparison")
    sizes = []
    for rows in grouped.values():
        count = sum(int(y) for _, y in rows)
        if count in (0, len(rows)):
            continue
        boundary = sorted(od for od, y in rows)[count - 1]
        below = sum(od < boundary for od, y in rows)
        ties = sum(od == boundary for od, y in rows)
        smallest = sorted(od for od, y in rows if y) == sorted(od for od, y in rows)[:count]
        sizes.append(
            (
                len(rows),
                count,
                comb(ties, count - below),
                comb(len(rows), count),
                smallest,
            )
        )
    return {
        "groups": len(grouped),
        "active": len(sizes),
        "mixed": sorted((n, k) for n, k, r, m, w in sizes),
        "placements": prod(m for n, k, r, m, w in sizes),
        "smallest_placements": prod(r for n, k, r, m, w in sizes),
        "all_smallest": bool(sizes) and all(w for n, k, r, m, w in sizes),
    }


def article_cases(folder, book):
    """Match the commentary's three illustrations and the corrected request."""
    for key, replies in ((531, {7568, 7639}), (770, {8022}), (804, {7888}), (19, {1920})):
        status = "denied_incomplete" if key == 19 else "denied_production"
        if (
            book.requests[key].unavailable != 1
            or disposition(book.flags[key]) != status
            or {x.doc for x in book.claims[key]} != replies
            or not all(x.current == "YES" for x in book.claims[key])
        ):
            raise ValueError("Different example or disposition")
    for key, anchor in (("0531", "used internally"), ("0804", "failed in our process")):
        need = decode_request(cells((folder / (key + "-attachment_1.xlsx")).read_bytes()))
        if need.unavailable != 1:
            raise ValueError("Changed native shortage report")
        require(need.explanation, [anchor], key)
    pdf_pages(
        folder / "7568-attachment_1.pdf",
        {2: ["several months in advance", "capacity was committed", "later this year"]},
    )
    pdf_pages(
        folder / "7888-attachment_1.pdf",
        {3: ["additional testing", "one of the trials was successful"]},
    )


def day(root, work):
    for name, value in DEV.items():
        if sha(filename(work, name)) != value:
            raise ValueError("Development projection changed")
    book = old_book(work)
    article_cases(root / PREFIX, book)
    first = book.requests[15855]
    docs = sorted(
        r.doc for r in book.requests.values() if (r.day, r.buyer) == (first.day, first.buyer)
    )
    singles = [15868, 15880, 15905]
    suppliers = {c.seller for i in [15855, *singles] for c in book.claims.get(i, ())}
    [seller] = [
        s
        for s in suppliers
        if all(any(c.seller == s for c in book.claims.get(i, ())) for i in [15855, *singles])
    ]
    rows = []
    for i, status, data in unpack(root / PREFIX / "menu.tar.xz", docs):
        if status != "zip":
            raise ValueError("Incomplete daily menu")
        r = book.requests[i]
        n = decode_request(cells(data))
        hit = any(c.seller == seller for c in book.claims.get(i, ()))
        if not (
            r.code == n.code
            and n.kg == r.kg == 1500000
            and set(r.origins) == {"JAPAN"}
            and r.day == date(2018, 7, 2)
            and (n.lead, n.unavailable, n.past) == (150, 0.85, 51000000)
        ):
            raise ValueError("Changed comparison group")
        rows.append((r, n, hit))
    if (
        len({(n.code, n.chem, n.dims, n.other_axes) for r, n, h in rows}) != len(docs)
        or len(docs) != 33
    ):
        raise ValueError("Lost a distinct specification")
    out = {}
    for code in sorted({r.code for r, n, h in rows}):
        selected = [x for x in rows if x[0].code == code]
        spread = [n.other_axes[1] for r, n, h in selected if h]
        others = [n.other_axes[1] for r, n, h in selected if not h]
        counts = Counter((h, disposition(book.flags[r.doc])) for r, n, h in selected)
        if set(counts) != {(False, "approved"), (True, "denied_production")}:
            raise ValueError("Different disposition")
        views = {
            "code": lambda r, n: None,
            "chemistry": lambda r, n: n.chem,
            "sources": lambda r, n: r.origins,
            "combined": lambda r, n: (r.origins, n.chem, n.shipments, n.other_axes[2:]),
        }
        out[code] = {
            "filed": len(selected),
            "named": len(spread),
            "other_opposed": sum(bool(book.claims.get(r.doc, ())) for r, n, h in selected if not h),
            "sole": sum(len(book.claims[r.doc]) == 1 for r, n, h in selected if h),
            "od_separated": max(b for a, b in spread) < min(a for a, b in others),
            "ranks": {
                k: ranks((by(r, n), n.other_axes[1], h) for r, n, h in selected)
                for k, by in views.items()
            },
        }
    # Extend the exchangeability challenge to every repeated market of this name.
    groups = defaultdict(list)
    for r in book.requests.values():
        if r.day.year == 2018 and r.day.month < 11:
            groups[r.buyer, r.day, r.code, r.origins, r.kg].append(
                any(c.seller == seller for c in book.claims.get(r.doc, ()))
            )
    events = Counter(sum(h) > 0 for h in groups.values() if len(h) > 1)
    return {
        "products": out,
        "day": len(rows),
        "profiles": len({n for r, n, h in rows}),
        "total_t": sum(r.tonnes for r, n, h in rows),
        "five_shipments": sum(n.shipments == 5 for r, n, h in rows),
        "repeated_groups": {
            "none": events[False],
            "positive": events[True],
            "mixed": sum(any(h) and not all(h) for h in groups.values()),
        },
    }


def supplement(root, work, compare=True):
    record = {"batch": day(root, work), "campaigns": audit(root, work), "calls": scenarios()}
    path = artifact("menu")
    (work / path.name).write_text(compact(canonical(record)) + "\n")
    if compare:
        exact(work, path)
    return record
