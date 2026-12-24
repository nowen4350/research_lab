"""Checks for counts, evidence locators and the inputs to the Lean applications."""

import hashlib
import re
import subprocess
from copy import deepcopy
from itertools import product

import pytest
from project_2025 import (
    HERE,
    STARTS,
    anchors,
    archived,
    evidence,
    read,
    validate_totals,
)
from scorecard import (
    CHAPTERS,
    ROUTES,
    STAGES,
    adverse_flips,
    mandate_tracker,
    matched,
    nightshape,
    route_counts,
)


def test_actual_inputs_and_sensitivity():
    score = read(HERE / "scorecard.json")
    validate_totals(score)
    first, second = score["nightshape"], score["mandate_tracker"]
    assert (first["tracked"], first["identified"]) == (728, 729)
    assert list(first["stages"].values()) == [105, 290, 11, 3, 319]
    assert first["implemented_flags"]["not_yet_effective"] == 2
    assert first["underway_partial"] == 255
    assert (second["tracked"], second["foreword"]) == (627, 21)
    assert [second["stages"][s] for s in STAGES] == [6, 109, 210, 157, 21, 36, 88]
    assert (
        second["matched"]
        == matched(second["chapters"])
        == {
            "chapters": 23,
            "executive_higher": 16,
            "tied": 5,
            "congress_higher": 2,
            "executive_percent": 27.83,
            "congress_percent": 10.15,
        }
    )
    routes = second["routes"]
    assert [(routes[k]["total"], routes[k]["in_effect"]) for k in ROUTES] == [
        (263, 70),
        (262, 40),
        (102, 5),
    ]
    # Bind each instance in the Lean source to the same checked aggregate.
    study = (HERE.parents[1] / "proofs" / "Studies" / "Project2025.lean").read_text()
    for metric, threshold in (("in_effect", 23), ("direct", 14), ("completed", 1)):
        a, b = routes["no"], routes["yes"]
        statement = (
            f"CanErase {a[metric]} {a['total']} {b[metric]} {b['total']} k ↔ {threshold} ≤ k"
        )
        assert statement in study
        assert score["fixed_membership_flips"][metric] == threshold


def test_printed_chapter_table():
    chapters = read(HERE / "scorecard.json")["mandate_tracker"]["chapters"]
    lines = (HERE / "README.md").read_text().splitlines()
    rows = [line.split("|")[1:-1] for line in lines if re.match(r"^\| \d\d ", line)]
    assert [row[0].strip()[:2] for row in rows] == list(CHAPTERS)
    for key, row in zip(CHAPTERS, rows, strict=True):
        c = chapters[key]
        total, operative, *rest = map(int, row[1:])
        assert total == sum(c[k]["total"] for k in ROUTES) == sum(c["stages"].values())
        assert operative == sum(c[k]["in_effect"] for k in ROUTES)
        assert operative == c["stages"]["implemented"] + c["stages"]["completed"]
        assert rest == [c["stages"][s] for s in STAGES[2:]]


def test_reject_changed_chapter_total():
    s = read(HERE / "scorecard.json")
    s["mandate_tracker"]["chapters"]["09"]["yes"]["in_effect"] += 1
    with pytest.raises(ValueError):
        validate_totals(s)


def test_flips_exhaustive():
    checked = 0
    for n, m in product(range(1, 11), repeat=2):
        for a, b in product(range(n + 1), range(m + 1)):
            if a * m <= b * n:
                with pytest.raises(ValueError):
                    adverse_flips(a, n, b, m)
                continue
            # Enumerate every final pair, including edits in the helpful direction.
            distance = min(
                abs(x - a) + abs(y - b)
                for x, y in product(range(n + 1), range(m + 1))
                if x * m <= y * n
            )
            assert adverse_flips(a, n, b, m) == distance
            checked += 1
    assert checked == 1968


def test_stages_and_routes_are_distinct():
    rows = [{"stage": s, "match": "partial"} for s in STAGES]
    rows[0]["match"] = "direct"
    assert route_counts(rows) == {
        "total": 7,
        "in_effect": 2,
        "direct": 1,
        "completed": 1,
        "including_progress": 3,
    }


def synthetic_export():
    # One comparable pair in every chapter. Foreword and restatements stay out.
    rows = [
        {
            "id": ch + k,
            "chapter": ch,
            "stage": "proposed",
            "requires_congress": k,
            "last_checked": "2026-11-11",
            "match": "direct",
            "headline": False,
        }
        for ch, k in product(CHAPTERS, ROUTES)
    ]
    counts = dict.fromkeys(STAGES, 0)
    counts["proposed"] = len(rows)
    meta = {"counts": counts, "total": len(rows), "as_of": "2026-12-22"}
    rows += [
        {"id": "skip", "tracked": False},
        {"id": "foreword", "chapter": "00"},
        {"id": "again", "chapter": "29", "restates_ids": ["01yes"]},
    ]
    return {"items": rows, "meta": meta}


def test_population_uses_live_site_rule_not_legacy_headline_flag():
    s = mandate_tracker(synthetic_export())
    assert s["tracked"] == 90 and s["listed"] == 93
    assert s["matched"]["tied"] == 30


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("id", "01yes"),
        ("chapter", "99"),
        ("requires_congress", "maybe"),
        ("last_checked", "2026-12-23"),
        ("stage", "unknown"),
        ("match", "adjacent"),
    ],
)
def test_reject_drift(field, value):
    sample = synthetic_export()
    sample["items"][0][field] = value
    with pytest.raises(ValueError):
        mandate_tracker(sample)


def test_no_unverified_crosswalk():
    with pytest.raises(ValueError, match="No chapters"):
        matched({})
    with pytest.raises(ValueError):
        nightshape({"objectives": []})


def test_coverage_counts_rows_once_and_flags_overlap():
    data = {
        "generated": "2026-12-22T00:00:00Z",
        "coverage": {"items": [{"tracked": "x"}, {"tracked": ""}]},
        "objectives": [
            {
                "id": "x",
                "status": "implemented",
                "lastVerified": "2026-12-04",
                "qualifiers": ["not_yet_effective", "partial_scope"],
                "statusHistory": [{"status": "implemented"}],
            }
        ],
    }
    ans = nightshape(data)
    assert ans["tracked"] == 1 and ans["identified"] == 2
    assert sum(ans["implemented_flags"].values()) == 2
    assert ans["implemented_unflagged"] == 0
    drift = deepcopy(data)
    drift["coverage"]["items"][1]["tracked"] = "x"
    with pytest.raises(ValueError, match="Coverage"):
        nightshape(drift)
    data["objectives"][0]["status"] = "blocked"
    with pytest.raises(ValueError, match="history"):
        nightshape(data)


def test_reviewed_pages_chapters_sources_and_five_matches():
    records = evidence()
    assert len(records) == 53
    assert {k for k, v in records.items() if v["format"] == "excerpt"} == {"gaop", "cbo"}
    known = {r["url"]: r for r in records.values()}
    assert len(known) == len(records)
    note = (HERE / "audit.md").read_text()
    lines = [s for s in note.splitlines() if re.match(r"^\| \d\d \|", s)]
    assert len(lines) == 39
    assert {s.split("|")[1].strip() for s in lines} == set(CHAPTERS)
    assert sorted(re.findall(r"c\d\d-\d\d", note)) == [
        "c05-05",
        "c08-03",
        "c09-06",
        "c11-08",
        "c14-13",
    ]
    for s in lines:
        _, number, ask, finding, observed, _ = s.split("|")
        ch = int(number)
        pages = re.findall(r"\[(\d+)\]\((https://[^#]+)#page=(\d+)\)", ask)
        assert pages and finding.strip()
        for printed, url, pdf in pages:
            assert STARTS[ch - 1] <= int(printed) < STARTS[ch]
            assert url == records["mandate"]["url"] and int(pdf) == int(printed) + 33
        cites = re.findall(r"\]\((https://[^)]+)\)", observed)
        assert cites
        for link in cites:
            url, _, pos = link.partition("#page=")
            r = known[url]
            assert r["issued"]
            if r["format"] == "pdf":
                assert int(pos) in {marker["page"] for marker in r["checks"]}
    whole = note + (HERE / "README.md").read_text()
    assert all(url in whole for url in known)


def test_fixed_bytes_and_visible_text(tmp_path):
    p = tmp_path / "order.html"
    p.write_text("<script>hidden</script>Loan\n <b>rate</b>")
    r = {
        "format": "html",
        "checks": [{"text": "loan rate"}],
        "bytes": p.stat().st_size,
        "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
    }
    anchors(archived(tmp_path, "order", r), r)
    with pytest.raises(ValueError):
        anchors(p, dict(r, checks=[{"text": "hidden"}]))
    p.write_bytes(p.read_bytes().replace(b"Loan", b"Card"))
    with pytest.raises(ValueError, match="Changed input"):
        archived(tmp_path, "order", r)
    with pytest.raises(FileNotFoundError):
        archived(tmp_path, "missing", r)


def test_reject_duplicate_source_key(tmp_path):
    doc = tmp_path / "test.json"
    doc.write_text('{"url":1,"url":2}')
    with pytest.raises(ValueError, match="Duplicate JSON"):
        read(doc)


def test_private_inputs_stay_out_of_git(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_bytes((HERE.parents[1] / ".gitignore").read_bytes())
    paths = [".local/project-2025/v1/night.json"] + [
        "research/project-2025/" + name
        for name in (
            "mandate.pdf",
            "night.json",
            "snapshot.json",
            "observer.html",
            "cbo.txt",
            "v1/x",
        )
    ]
    found = subprocess.check_output(["git", "check-ignore", "--", *paths], cwd=tmp_path, text=True)
    assert found.splitlines() == paths
