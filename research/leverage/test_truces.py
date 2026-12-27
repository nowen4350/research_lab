"""Keep commitments, implementation and trade quantities separate."""

import hashlib
import subprocess

import pytest
import truces


@pytest.fixture
def data():
    return truces.read(truces.HERE / "truces.json")


@pytest.fixture
def docs():
    return truces.read(truces.HERE / "truces-files.json")["documents"]


def test_paired_calendars(data, docs):
    spans, matches, leads = truces.calendar(data, docs)
    assert spans == {
        "ports-US": 27,
        "ports-CN": 27,
        "tariffs-US": 34,
        "tariffs-CN": 32,
        "controls-US": 42,
        "controls-CN": 29,
    }
    assert set(matches) == {"tariffs", "ports"}
    assert leads == [[24, 24], [23, 23]]


def test_real_windows(data, docs):
    totals = truces.check(data, docs)
    assert totals[2025] == [[116169541, 24115361], [125252030, 25570681], [105594717, 22431539]]
    assert totals[2025][0][0] < totals[2025][1][0] < totals[2024][1][0]
    assert totals[2024][1][0] > totals[2023][1][0]
    assert truces.offset(totals[2024][1], totals[2025][1]) == (12463113, 307215, 2.46)
    assert truces.offset(totals[2025][0], totals[2026][0])[2] > 100


@pytest.mark.parametrize(
    ("prior", "current", "expected"),
    [([10, 5], [5, 4], 0), ([10, 5], [10, 6], None), ([10, 5], [8, 8], 150)],
)
def test_offset(prior, current, expected):
    assert truces.offset(prior, current)[2] == expected


def test_empty(data):
    with pytest.raises(ValueError, match="manifest coverage"):
        truces.check(data, {})


def test_same_date_wrong_offset(data, docs):
    data["pairs"]["tariffs"]["US"]["relief"] = "2025-05-14T00:01-05:00"
    with pytest.raises(ValueError, match="simultaneous"):
        truces.calendar(data, docs)


def test_started_instead_of_preempted(data, docs):
    data["pairs"]["controls"]["CN"]["deferred"]["I(2)"] = "2025-10-09"
    with pytest.raises(ValueError, match="preemption"):
        truces.calendar(data, docs)


def test_scope_creep(data, docs):
    data["pairs"]["controls"]["CN"]["suspended_notices_2025"].append(18)
    with pytest.raises(ValueError, match="notice coverage"):
        truces.calendar(data, docs)


def test_generic_renewal_is_not_an_order(data, docs):
    data["extension"]["instrument_specific_implementation"] = True
    with pytest.raises(ValueError, match="future implementation"):
        truces.calendar(data, docs)


def test_no_refund_inference(data, docs):
    data["pairs"]["ports"]["payer"]["refunded_usd"] = 0
    with pytest.raises(ValueError, match="payment"):
        truces.calendar(data, docs)


@pytest.mark.parametrize(
    ("month", "row"),
    [("202607", [0, 0]), ("202512", [None, 1]), ("202512", [12, 11]), ("202512", [0.5, 8])],
)
def test_missing_or_invalid_count(data, month, row):
    data["imports"][month] = row
    with pytest.raises(ValueError):
        truces.windows(data["imports"])


def test_archive_identity(data, docs):
    docs["art202512.json"]["sha256"] = "0" * 64
    with pytest.raises(ValueError, match="art202512"):
        truces.manifest(data, docs)


def test_digest_and_passage(tmp_path):
    p = tmp_path / "x.html"
    p.write_text("<b>zero</b>")
    r = {
        "bytes": p.stat().st_size,
        "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
        "checks": ["zero"],
    }
    truces.check_file(p, p.name, r, {})
    r["checks"] = ["one"]
    with pytest.raises(ValueError, match="one"):
        truces.check_file(p, p.name, r, {})
    p.write_text("<b>ones</b>")
    with pytest.raises(ValueError, match="x.html"):
        truces.check_file(p, p.name, r, {})


def test_raw_stays_private(docs):
    paths = [".local/policy-reversal/v1/" + k for k, v in docs.items() if "archive" not in v]
    ignored = subprocess.check_output(["git", "check-ignore", *paths], cwd=truces.ROOT, text=True)
    assert len(paths) == 33 and ignored.splitlines() == paths


def test_study_lineage_and_links(docs, monkeypatch):
    """Validate this paper in isolation, without rebuilding the shared graph."""
    from pathlib import Path
    from urllib.parse import urlsplit

    root = truces.ROOT
    monkeypatch.syspath_prepend(str(root / "frontier"))
    from check_docs import scan
    from knowledge import Knowledge
    from knowledge_sources import category, manifest, markdown

    paper = "research/leverage/truces.md"
    register = "research/leverage/truces-files.json"
    lineage = "frontier/lineage/truces.json"
    text = (root / paper).read_text()
    links, anchors = scan(text)
    for link in links:
        uri = urlsplit(link)
        if not uri.scheme:
            if uri.path:
                assert (truces.HERE / uri.path).is_file()
            else:
                assert uri.fragment in anchors
    assert all(d["url"] in text for k, d in docs.items() if not k.endswith(".json"))
    review = truces.read(root / lineage)
    db = Knowledge()
    files = {paper, register, lineage}
    for row in review["links"]:
        files.update(
            k for k in row["targets"] if k.startswith(("research/", "releases/")) and "#" not in k
        )
    for path in files:
        assert (root / path).is_file()
        db.node(path, category(Path(path)) if "truces" in path else "file")
    markdown(db, paper, text, files)
    manifest(db, register, truces.read(root / register))
    for q in truces.read(root / "frontier/agenda.json"):
        db.node("q:" + q["id"], "question")
    db.add_reviews(lineage, review)
    db.validate()
    assert not list(db.gaps())
    used = {edge.target for edge in db.edges if edge.review and edge.relation == "uses"}
    assert all(register + "#/documents/" + key in used for key in docs)
    release = "releases/truces-v1.json"
    assert release in used
    assert sorted(truces.read(root / release)["files"].values()) == sorted(
        item["sha256"] for item in docs.values()
    )


def test_published_table(data):
    totals = truces.windows(data["imports"])
    paper = (truces.HERE / "truces.md").read_text()
    for y, i in [(2025, 0), (2025, 1), (2025, 2), (2026, 0)]:
        prior, current = totals[y - 1][i], totals[y][i]
        cells = []
        for a, b in zip(prior, current, strict=True):
            change = f"{100 * (b / a - 1):+.2f}%".replace("-", "−")
            cells.append(f"{a:,} → {b:,} | {change}")
        assert " | ".join(cells) in paper
        if i or y == 2026:
            assert f"{truces.offset(prior, current)[2]:.2f}%" in paper


def test_late_evidence(data, docs):
    docs["cn-notice.html"]["retrieved"] = "2026-12-28"
    with pytest.raises(ValueError, match="cn-notice"):
        truces.manifest(data, docs)
