"""Check frozen predictions and public calculations, optionally rebuild from archived inputs."""

import argparse
import hashlib
import json
import logging
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

import accounting
import actor_roster
import coding
import declines
import euro
import forms
import germanium
import hosts
import mineral_review
import mirror_checks
import outlook
import reserve
import science
import sectors
import trade_mass

from data.evidence import anchors, read

HERE = Path(__file__).resolve().parent
PROTOCOLS = set(
    [
        "offers",
        "pairs",
        "transfer",
        "firms",
        "channel",
        "renewal",
        "declines",
        "sectors",
        "roster",
        "coding",
        "sources",
        "mirror",
        "corroboration",
        "reserve",
        "rounding",
        "euro",
    ]
)


def saved(name):
    return read(HERE / (name + ".json"))


def same(name, actual):
    # Compare the serialized structure, including numerical types, independently of key order.
    def encode(v):
        return json.dumps(v, allow_nan=False, sort_keys=True)

    if encode(actual) != encode(saved(name)):
        raise ValueError(f"Recomputed {name}.json differs")
    print(f"  matched {name}.json", flush=True)
    return actual


def locked(folder=HERE):
    stems = {p.name.removesuffix("-protocol.md") for p in folder.glob("*-protocol.md")}
    locks = {p.name.removesuffix("-lock.json") for p in folder.glob("*-lock.json")}
    if not stems == locks == PROTOCOLS:
        raise ValueError("Check comparison inventory")
    for key in sorted(stems):
        record = read(folder / f"{key}-lock.json")
        protocol = (folder / f"{key}-protocol.md").read_bytes()
        prediction = record["prediction"].encode()
        if (
            not prediction
            or prediction not in protocol
            or hashlib.sha256(prediction).hexdigest() != record["prediction_sha256"]
            or hashlib.sha256(protocol).hexdigest() != record["protocol_sha256"]
        ):
            raise ValueError(f"Changed prediction or protocol for {key}")
    return len(stems)


def files():
    docs = saved("files")["documents"]
    if len(docs) != 467 or sum(len(r.get("checks", [])) for r in docs.values()) != 168:
        raise ValueError("Check input and passage counts")
    for name, r in docs.items():
        url = urlsplit(r["url"])
        if (
            not re.fullmatch(r"[\w-]+\.(?:pdf|js|html|zip|json|csv|txt|rda|xml|xlsx)", name)
            or url.scheme != "https"
            or not url.hostname
            or url.username
            or url.password
            or not r["study"]
            or not (r["retrieved"] or name == "minerals.zip")
            or r["bytes"] <= 0
            or not re.fullmatch("[a-f0-9]{64}", r["sha256"])
            or (name.endswith((".pdf", ".html")) and not r.get("checks"))
        ):
            raise ValueError(f"Invalid input record for {name}")
    source = read(HERE.parents[1] / "data/collections/minerals-v1.json")["sources"]["minerals"]
    if docs["minerals.zip"]["sha256"] != source["sha256"]:
        raise ValueError("Mineral release changed")
    for name, record in saved("earlier").items():
        if any(docs[record["name"]][k] != record[k] for k in ("url", "sha256", "bytes")):
            raise ValueError(f"Treasury archive changed for {name}")
    for h in forms.NAMES:
        for y in trade_mass.YEARS:
            if docs[f"u{y}-{h}.json"]["url"] != trade_mass.URL.format(y, h):
                raise ValueError("Wrong annual import series")
    return docs


def archive(root, docs):
    checked = 0
    for name, record in docs.items():
        path = root / name
        with path.open("rb") as f:
            if (
                path.stat().st_size != record["bytes"]
                or hashlib.file_digest(f, "sha256").hexdigest() != record["sha256"]
            ):
                raise ValueError(f"Changed archive entry {name}")
        if not record.get("checks"):
            continue
        if "encoding" in record:
            with TemporaryDirectory() as tmp:
                decoded = Path(tmp) / name
                decoded.write_text(path.read_text(encoding=record["encoding"]), encoding="utf-8")
                anchors(decoded, record, compact=True)
        else:
            anchors(path, record, compact=True)
        checked += len(record["checks"])
    print(f"Verified {len(docs)} archived files and {checked} passages", flush=True)


def data(root):
    import contracts

    print("Rebuilding the government, trade, conflict and productivity results", flush=True)
    same("materials", mineral_review.build(root))
    same("hosts", hosts.build(root, saved("series")))
    imports = same("imports", trade_mass.build(root))
    same("corroboration", mirror_checks.build(root, imports))
    same("euro", euro.build(root, imports))
    same("recycling", germanium.build(root))
    same("programs", accounting.build(root))
    capacity = same("outlook", outlook.build(root, imports))
    same("reserve", reserve.build(root, capacity))
    same("declines", declines.build(root))
    same("sectors", sectors.build(root))
    same("roster", actor_roster.build(root))
    same("coding", coding.build(root))
    same("science", science.build(root))
    print("Rebuilding both pairs of Treasury archives", flush=True)
    for earlier in (False, True):
        out = contracts.build(root, earlier=earlier)
        same("transfer" if earlier else "pairs", out.pop("finer"))
        if not earlier:
            same("offers", out.pop("broad"))
        for key in ("firms", "channel", "renewal"):
            name = key
            if earlier:
                name = "earlier-firms" if key == "firms" else key + "-earlier"
            same(name, out.pop(key))
        if out:
            raise ValueError("Unchecked comparisons")


def pages():
    series = saved("series")
    expected = {
        "forms": forms.render(saved("imports"), saved("corroboration")),
        "ledger": mineral_review.ledger(saved("materials"), series),
        "stages": mineral_review.chapters(series),
    }
    for name, text in expected.items():
        if (HERE / (name + ".md")).read_text() != text:
            raise ValueError(f"Stale {name}.md")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate_score(report, model):
    by_cell = report["counts"]["test"]
    require(
        set(by_cell) == set(declines.CELLS)
        and all(
            len(row) == 3 and all(type(x) is int and x >= 0 for x in row)
            for row in by_cell.values()
        ),
        "Check score inputs",
    )
    a, b, change, bounds = declines.probability_loss(by_cell, model)
    for key, v in (("baseline", a), ("augmented", b), ("gain", change)):
        require(report[key] == sectors.num(v), f"Changed {key} score")
    require(
        change == Fraction(report["exact_gain"])
        and {k: list(map(str, v)) for k, v in model.items()} == report["models"],
        "Check fitted rates",
    )
    if "missing_bounds" in report:
        require(
            report["missing_bounds"] == list(map(sectors.num, bounds)), "Check missing outcomes"
        )
    require(report["decision"] == ("pass" if change > 0 else "fail"), "Check score decision")
    return sum(a + b for a, b, _ in by_cell.values())


def verify_panels():
    panel = saved("sectors")
    primary = saved("declines")["primary"]
    require(primary == panel["metals"]["primary"], "Check the repeated metal sample")
    model = declines.fit(primary["counts"]["train"])
    sizes = [validate_score(panel[k]["primary"], model) for k in sectors.DOMAINS]
    roles = saved("roster")["primary"]
    n = validate_score(roles, declines.fit(roles["counts"]["train"]))
    require(sizes == [4530, 1847, 1197] and n == roles["rows"] == 374, "Check observed panel sizes")
    require(
        panel["coverage"]["members"] == 193
        and panel["decision"] == sectors.joint([panel[k]["primary"] for k in ("ores", "fuels")]),
        "Check sector transfer or roster",
    )
    print(f"Recomputed losses on {sum(sizes)} resource observations and {n} actor sets")


def verify_procurement():
    actions = 0
    for name, suffix in (("pairs", ""), ("transfer", "-earlier")):
        pairs = saved(name)
        channel = saved("channel" + suffix)
        linked = saved("renewal" + suffix)
        a, b = channel["unknown"], channel["observed"]
        final = pairs["inputs"][max(pairs["inputs"])]
        actions += sum(x["archive"] for x in pairs["inputs"].values())
        require(
            a["records"] + b["records"] == final["awards"] - final["ambiguous"]
            and b["records"] == final["offers"]
            and a["records"] >= 100
            and (a["single"] * 2 > a["records"]) == (channel["majority"] == "pass"),
            "Check offer coverage",
        )
        linked_counts = linked["parent_lookup"]
        exact = linked["weights"]
        require(
            linked_counts["orders"] == a["single"] == linked_counts["linked"]
            and linked_counts["observed"] == linked_counts["one"] + linked_counts["several"]
            and linked_counts["found"]
            == linked_counts["single_offer_parents"] + linked_counts["multi_offer_parents"]
            and linked_counts["found"] + exact["unresolved"] == linked_counts["arrangements"]
            and linked_counts["observed"] + exact["unknown_weight"] == linked_counts["orders"],
            "Check parent and child coverage",
        )
        need = linked_counts["orders"] // 2 + 1 - linked_counts["one"]
        require(
            need == exact["need_orders"]
            and exact["need_ids"]
            == linked_counts["arrangements"] // 2 + 1 - linked_counts["single_offer_parents"]
            and all(
                exact[k][0] < need <= exact[k][1]
                for k in ("upper_at_crossing", "lower_at_crossing")
            ),
            "Check attainable majorities",
        )
        for group in (linked["primary"], linked["sensitivity"]):
            c = group["score"]
            require(
                abs(group["few"]["hits"] / group["few"]["qualified"] - c["few"]) < 1e-8
                and c["retained"] == [group[k]["qualified"] for k in ("few", "many")],
                "Check support after excluding repeat arrangements",
            )
        for score in (
            channel["difference"],
            pairs["persistence"]["result"],
            linked["primary"]["score"],
        ):
            require(
                min(score["retained"]) >= 10
                and abs(score["few"] - score["many"] - score["difference"]) < 1e-8
                and score["decision"] == ("pass" if score["difference"] > 0 else "fail"),
                "Check the adjusted differences",
            )
    require(actions == 15845115, "Archive totals changed")
    print(f"Checked denominators and majority thresholds across {actions:,} purchase actions")


def verify_mass():
    materials = saved("materials")
    products = saved("series")["screens"]
    require(
        len(products) == 62
        and len({p["name"] for p in products}) == 62
        and len(materials["ranks"]) == 84,
        "Check materials and distinct forms",
    )
    table = saved("hosts")
    require(hosts.graph(table["byproduct"]) == table, "Check links to host products")
    imports = saved("imports")
    for kind in ("primary", "alternate"):
        result = imports[kind]
        score = trade_mass.decision([v["match"] for v in result["details"].values()])
        require(all(result[k] == v for k, v in score.items()), "Changed source score")
    mirror = saved("corroboration")["comparison"]
    scored = [v for v in mirror["primary"].values() if v["match"] is not None]
    hits = sum(
        10 * abs(Fraction(v["us_kg"]) - Fraction(v["other_kg"])) <= Fraction(v["us_kg"])
        for v in scored
    )
    require(
        mirror["hits"] == hits
        and mirror["tested"] == len(scored) >= 10
        and (mirror["decision"] == "pass") == (2 * hits > len(scored)),
        "Check matching masses",
    )
    cap = saved("outlook")["commodities"]
    require(
        len(cap) == 8
        and all(
            t["outside"] == t["capacity"] - t["capacity_leader"]
            and t["uncovered"] == max(0, t["output"] - t["outside"])
            for t in cap.values()
        ),
        "Check remaining capacity",
    )
    print(f"Rechecked {len(products)} commodity rows and {len(imports['pairs'])} traded forms")


def verify_work():
    result = saved("coding")["late"]
    (w0, t0), (w1, t1) = [list(map(Fraction, v)) for v in result["influence"]["after"]]
    n0, n1 = result["primary"]["issues"]
    require(
        result["reviewable"] == [365, 459]
        and result["paired_before"]["issues"]
        == result["paired_after"]["issues"]
        == [n0, n1]
        == [348, 425]
        and [v["n"] for v in result["influence"]["charges"]] == [n0, n1]
        and (w1 * t0 / w0 - t1) / n1
        == Fraction(result["influence"]["extra_per_allowed_task_at_tie"])
        and w1 * n0 / (w0 * n1) == Fraction(result["influence"]["per_minute_without_access"]),
        "Review time budget changed",
    )
    work = saved("science")
    for row in work["trial"]["limits"].values():
        require(science.slot(*work["trial"]["sample"], *row["uses"]) == row, "Check staffing limit")
    orders = saved("programs")["orders"]
    require(
        sum(orders["issued_lb"]) == orders["total_lb"]
        and sum(orders["accepted_lb_by_order"]) + orders["remaining_lb"] == orders["total_lb"],
        "Check order status",
    )
    print(f"Rechecked {n0 + n1} paired-work tasks, three service limits and four stockpile orders")


def verify_recovery():
    data = saved("recycling")
    published = data["program"]
    vintages = data["dated_consumption_kg"]
    require(
        published == germanium.PROGRAM and data["arithmetic"] == germanium.reconcile(published),
        "Changed quantities or rounding comparison",
    )
    require(
        set(vintages) == set(germanium.SOURCES)
        and vintages["ge2023.pdf"]["2022"] == data["article"]["kg"]
        and all(table["2022"] is None for k, table in vintages.items() if k != "ge2023.pdf"),
        "Recheck source vintages",
    )
    print(f"Checked three DLA observations and {len(vintages)} USGS tables")


def decisions():
    """One reading per locked design. The transfer registered two distinct predictions."""
    channel = []
    renewal = []
    for suffix in ("", "-earlier"):
        v = saved("channel" + suffix)
        channel.extend([v["difference"], {"decision": v["majority"]}])
        renewal.append(saved("renewal" + suffix)["primary"]["score"])
    trade = saved("imports")
    reserve_test = saved("reserve")["2025"]
    old = saved("transfer")
    labels = {old["persistence"]["result"]["decision"], old["primary"]["decision"]}
    if "open" in labels:
        transfer = "open"
    elif len(labels) > 1:
        transfer = "split"
    else:
        transfer = labels.pop()
    return {
        "offers": saved("offers")["primary"]["decision"],
        "pairs": saved("pairs")["primary"]["decision"],
        "transfer": transfer,
        "firms": saved("firms")["decision"],
        "channel": sectors.joint(channel),
        "renewal": sectors.joint(renewal),
        "sources": trade["primary"]["decision"],
        "mirror": trade["mirror"]["2025"]["decision"],
        "corroboration": saved("corroboration")["comparison"]["decision"],
        "euro": saved("euro")["comparison"]["2025"]["decision"],
        "reserve": reserve_test["strict"],
        "rounding": reserve_test["converted"],
        "declines": saved("declines")["primary"]["decision"],
        "sectors": saved("sectors")["decision"],
        "roster": saved("roster")["primary"]["decision"],
        "coding": saved("coding")["decision"],
    }


def verify_decisions(document):
    expected = decisions()
    listed = re.findall(r"^\| \[[^]]+\]\((\w+)-protocol\.md\) \| (\w+) \|", document, re.M)
    require(
        len(listed) == len(expected)
        and expected.keys() == PROTOCOLS
        and expected == {k: v.lower() for k, v in listed},
        "Changed result in protocol table",
    )
    tallies = Counter(expected.values())
    print("Registered decisions " + ", ".join(f"{n} {k}" for k, n in sorted(tallies.items())))


def public():
    verify_decisions((HERE / "README.md").read_text())
    verify_recovery()
    verify_panels()
    verify_procurement()
    verify_mass()
    verify_work()


def main():
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, help="directory of archived continuity/v1 inputs")
    options = parser.parse_args()
    docs = files()
    pages()
    print(f"{locked()} protocol and prediction locks, {len(docs)} source records, 3 ledgers")
    public()
    if options.data:
        archive(options.data, docs)
        data(options.data)


if __name__ == "__main__":
    main()
