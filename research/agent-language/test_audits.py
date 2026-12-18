"""Replay a small extract end to end. No network requests or external data."""

import gzip
import hashlib
import json
import subprocess
import sys
from math import comb

import duckdb
import pytest
from allocation import prepare, score
from direct import collect, compare, inputs
from pair_study import HERE, STATUS, read_cache, study, write
from wider import audit, scan, selected


def cli(*args, ok=True):
    proc = subprocess.run([sys.executable, HERE, *args], capture_output=True, text=True)
    assert proc.returncode == (0 if ok else 2), proc.stderr
    return proc.stdout if ok else proc.stderr


def test_demo_and_compiler():
    claim = "In biliary, paper 201 cited both 11 and 12 in 2022."
    assert json.loads(cli("demo", "--claim", claim))["verified"] == claim
    assert "Witness" in cli("demo", "--claim", claim.replace("2022", "2023"), ok=False)
    assert "scoped" in cli("demo", "--claim", "", ok=False)
    assert cli("compile", HERE / "biliary.plan") == (HERE / "biliary.plan").read_text()


@pytest.fixture
def tiny(tmp_path):
    records = [
        (1, 2006, []),
        (2, 2007, []),
        (3, 2008, [1]),
        (4, 2009, []),
        *((200 + 3 * i + j, 2010, [i]) for i in range(1, 5) for j in range(3)),
        (11, 2011, []),
        (12, 2012, []),
        (13, 2013, [11]),
        (14, 2013, []),
        (100, 2014, [11, 11]),
        (101, 2014, [12]),
        (102, 2014, [13]),
        (103, 2014, [14]),
        (104, 2014, [11]),
        (105, 2014, [12]),
        (106, 2014, [13]),
        (107, 2014, [14]),
        (108, 2015, [11]),
        (109, 2015, [12]),
        (110, 2015, [13]),
        (111, 2015, [14]),
        (112, 2018, [11, 14]),
        (113, 2022, [11, 12]),
        (114, 2025, [12, 13]),
        (115, 2015, [11, 12]),
        (116, 2022, [11, 14]),
        (117, 2019, [13, 14]),  # Outside the title screens.
        (118, 2011, [12, 14]),  # Before the endpoints existed.
        (119, 2026, [12, 14]),  # After the study window.
    ]
    cache, database = tmp_path / "sample.jsonl.gz", tmp_path / "warehouse.duckdb"
    header = {"snapshot": "unit-test", "years": [[year, 1, 1] for year in range(1980, 2026)]}
    with duckdb.connect(str(database)) as db, gzip.open(cache, "wt") as out:
        db.execute("""
            CREATE TABLE snapshot AS SELECT 'unit-test' AS id;
            CREATE TABLE articles(pmid BIGINT, year INTEGER, publication_types VARCHAR[],
                                  reference_pmids BIGINT[]);
        """)
        print(json.dumps(header), file=out)
        for i, yr, refs in records:
            flags = ["Published Erratum"] if i in (115, 116) else []
            db.execute("INSERT INTO articles VALUES (?, ?, ?, ?)", [i, yr, flags, refs])
            if i not in (117, 118, 119):
                record = [i, yr, True, True, True, False, "", "", f"10.0000/{i}", flags, refs]
                print(json.dumps(record), file=out)
    return cache, database


def test_custom_cache_and_coverage(tiny, tmp_path):
    cache, _ = tiny
    _, screens = read_cache(cache, 2025)
    assert {p.pmid for p in screens["breast"]}.isdisjoint({115, 116})
    assert not screens["voi"]
    with pytest.raises(ValueError, match="covering"):
        read_cache(cache, 2026)
    program = HERE / "biliary.plan"
    claim = "In biliary, paper 113 cited both 11 and 12 in 2022."
    result = json.loads(cli("run", program, cache, "--claim", claim))
    assert result["verified"] == claim
    assert result["counts"]["hits"] == 2
    assert result["counts"]["pairs"] == result["eligible_pairs"] == 4
    candidate = tmp_path / "forecast.plan"
    candidate.write_text(program.read_text().split("Check joint")[0] + "Report candidate pairs.")
    forecast = json.loads(cli("run", candidate, cache))
    assert [p["pair"] for p in forecast["selected"]] == [p["pair"] for p in result["selected"]]
    assert "counts" not in forecast
    assert "candidate search" in cli("run", candidate, cache, "--claim", claim, ok=False)


def test_study_and_wider_scan(tiny, tmp_path):
    cache, database = tiny
    folder = tmp_path / "experiment"
    before = set(tmp_path.iterdir())
    assert "Provide a destination" in cli("study", cache, ok=False)
    assert "differs from reference" in cli("study", cache, "--check", ok=False)
    assert set(tmp_path.iterdir()) == before
    study(cache, folder, check=False)
    with pytest.raises(FileExistsError):
        study(cache, folder, check=False)
    key, rows = selected(folder)
    assert key == "unit-test"
    ids = sorted({i for _, _, pair, _ in rows for i in pair})
    assert ids == [11, 12, 13, 14]
    source = scan(database, ids, sorted(STATUS))
    assert {i for i, _, _ in source["records"]}.isdisjoint({115, 116, 119})
    summary, details = audit(key, rows, source)
    assert summary["distinct_pairs"] == 4
    assert summary["with_prior"] == 1
    assert summary["later_without_prior"] == 2
    assert summary["neither_period"] == 1
    assert [r for r in details if r["wider_prior"]][0]["wider_prior"] == (2019, 117)
    with pytest.raises(ValueError, match="Missing endpoints"):
        scan(database, [10, *ids], sorted(STATUS))
    with pytest.raises(ValueError, match="different PubMed"):
        audit("another snapshot", rows, source)
    with pytest.raises(ValueError, match="missing from the wider"):
        audit(key, rows, {**source, "records": []})
    (folder / "forecasts.json").write_text("{}")
    with pytest.raises(ValueError, match="do not match"):
        selected(folder)


def test_direct_citations_are_distinct_from_joint_citations(tiny, tmp_path):
    cache, database = tiny
    folder = tmp_path / "comparison"
    study(cache, folder, check=False)
    key, rows, papers, dois = inputs(folder, cache)
    summary, details = audit(key, rows, scan(database, sorted(dois), sorted(STATUS)))
    write(folder / "scope-pairs.json", details)
    write(folder / "scope.json", summary)

    def provider(batch):
        # 13 already cites 11 in PubMed. The other three are visible only here.
        refs = {12: [11, 11, 14], 13: [11, 12], 14: [13]}
        return [
            {"DOI": dois[i], "reference": [{"DOI": dois[j]} for j in js] + [{"year": "2010"}]}
            for i, js in refs.items()
            if dois[i] in batch
        ]

    crossref = collect(dois.values(), provider)
    result, matches = compare(key, rows, papers, dois, crossref, details)
    assert result["returned"] == 3
    assert result["control_links"] == result["control_recovered"] == 1
    assert result["direct"] == 3
    assert result["direct_with_prior"] == 1
    assert result["direct_without_prior_with_later"] == 2
    assert result["direct_without_prior_or_later"] == 0
    assert {(m["citing"], m["cited"]) for m in matches} == {(12, 11), (13, 12), (14, 13)}
    # The future paper (14, year 2013) cannot have been cited by paper 12 in 2012.
    write(folder / "crossref.json", crossref)
    command = [sys.executable, HERE / "direct.py", folder, cache]
    proc = subprocess.run(command, capture_output=True, text=True, check=True)
    assert json.loads(proc.stdout)["summary"] == result
    brief = subprocess.check_output([*command, "--brief"], text=True)
    assert (
        brief.strip()
        == f"Found {result['direct']} direct links across {result['distinct_pairs']} pairs."
    )
    with pytest.raises(ValueError, match="different endpoints"):
        compare(key, rows, papers, dois, {**crossref, "requested": []}, details)
    with pytest.raises(ValueError, match="unexpected"):
        collect(["10.0000/1"], lambda batch: [{"DOI": "10.0000/2"}])
    with pytest.raises(ValueError, match="No Crossref"):
        collect(["10.0000/1"], lambda batch: [])


def test_holdout_and_cost_include_unavailable_records(tiny, tmp_path):
    cache, _ = tiny
    folder = tmp_path / "held-out"
    study(cache, folder, check=False)
    plan = prepare(folder, cache)
    one, two, three, four = [f"10.0000/{i}" for i in range(1, 5)]
    assert plan["targets"] == {two: [one], three: [two], four: [one, two, three]}
    assert plan["orders"]["missing_first"] == [four, two, three]
    assert plan["missing_lists"] == 2

    def fetch(batch):
        # The most connected paper (four) has no entry. It still costs a check.
        return [
            {"DOI": two, "reference": [{"DOI": one}, {"DOI": one}]},
            {"DOI": three, "reference": [{"DOI": one}]},
        ]

    response = collect(plan["targets"], fetch, targets={one, two, three})
    table = score(plan, response, (1, 2))["matches_by_budget"]
    assert table["1"]["missing_first"] == 0
    assert table["2"]["missing_first"] == 1
    assert table["2"]["uniform_expected"] == 0.667
    assert table["3"]["most_targets"] == 1
    with pytest.raises(ValueError, match="exceeds"):
        score(plan, response)
    with pytest.raises(ValueError, match="different list"):
        score(plan, {**response, "targets": [one]})


def test_resume_after_interruption(tmp_path):
    requested = [f"10.0000/{i:02}" for i in range(15)]
    seen = []

    def interruption(batch):
        seen.extend(batch)
        if len(batch) < 12:
            raise TimeoutError
        return [{"DOI": doi} for doi in batch]

    with pytest.raises(TimeoutError):
        collect(requested, interruption, tmp_path)
    assert seen == requested
    seen.clear()

    def finish(batch):
        seen.extend(batch)
        return [{"DOI": doi} for doi in batch]

    results = collect(requested, finish, tmp_path)
    assert seen == requested[12:]
    assert sorted(results["matched"]) == requested


def test_published_counts_agree_across_checks():
    result, scope, direct, policy = [
        json.loads((HERE / f"{name}.json").read_bytes())
        for name in ("results", "scope", "direct", "allocation")
    ]
    assert len({r["snapshot"] for r in (result, scope, direct, policy)}) == 1
    assert (
        result["protocol_sha256"] == hashlib.sha256((HERE / "protocol.md").read_bytes()).hexdigest()
    )
    assert len(result["results"]) == 6
    primary = [v for k, v in result["results"].items() if k.endswith("-2020")]
    assert sum(r["eligible_pairs"] for r in primary) == 6_477_533
    assert sum(20 * r["later_pairs"] / r["eligible_pairs"] for r in primary) == pytest.approx(
        1.97854, abs=0.00001
    )
    for name, counts in scope["by_method"].items():
        selected = [v["rankings"][name] for v in primary]
        assert sum(v["pairs"] for v in selected) == counts["pairs"] == 60
        assert (
            sum(v["hits"] for v in selected) - counts["prior_and_topic_hit"]
            <= counts["later_without_prior"]
        )
    assert scope["distinct_pairs"] == direct["distinct_pairs"] == 352
    assert (
        scope["with_prior"] + scope["later_without_prior"] + scope["neither_period"]
        == scope["distinct_pairs"]
    )
    assert (
        scope["with_prior"] + direct["direct"] - direct["direct_with_prior"]
        == direct["direct_or_prior"]
        == 66
    )
    total = policy["possible_sources"]
    table = policy["matches_by_budget"]
    hits = table[str(total)]["missing_first"]
    assert hits == table[str(total)]["most_targets"] == policy["sources_with_matches"]
    assert table["50"]["uniform_expected"] == round(50 * hits / total, 3)
    # One match per successful source here. The comparison conditions on the actual subset.
    chance = sum(
        comb(hits, i) * comb(total - hits, 50 - i)
        for i in range(table["50"]["missing_first"], hits + 1)
    ) / comb(total, 50)
    assert round(chance, 3) == 0.474
