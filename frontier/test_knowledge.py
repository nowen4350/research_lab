"""Exercise provenance failures and actual routes from the repository's research."""

import json
import subprocess

import pytest
from knowledge import ROOT, Knowledge, baseline
from knowledge_index import render
from knowledge_sources import build, indexed, manifest, markdown, program, proofs, reference


@pytest.fixture(scope="module")
def lab():
    db = Knowledge()
    build(db, ROOT)
    db.validate()
    return db


def test_companion_coverage_and_reading_copy(lab):
    lab.check()
    assert render(lab) == (ROOT / "frontier/knowledge-index.md").read_text()
    assert sum(v["kind"] == "theorem" for v in lab.nodes.values()) >= 97
    assert sum(v["kind"] == "model" for v in lab.nodes.values()) >= 51
    project = lab.walk("q:worlds.expansion")
    assert {"lean:Studies.Expansion.reversal", "lean:ResearchLab.Flow.optimal"} <= project.keys()
    assert "assumption:optional" in project
    assert "assumption:optional" not in lab.walk("q:worlds.design")
    assert sum(v["kind"] == "example" for v in lab.nodes.values()) >= 6
    assert not any(k.startswith(".local/") for k in lab.nodes)
    assert "q:worlds.design" in lab.walk("lean:ResearchLab.Flow.optimal", reverse=True)
    assert "lean:ResearchLab.Flow.deadline_iff" in lab.walk("q:worlds.design")
    assert "lean:ResearchLab.Incidence.no_best_strict" in lab.walk("q:worlds.ownership")
    checked = lab.walk("q:worlds.validation")
    assert "lean:ResearchLab.free_information" in checked
    assert "lean:ResearchLab.oracle_bound" in checked
    assert "assumption:best-response" not in checked
    assert "lean:ResearchLab.Information.Binary.uniform_iff" in checked


def test_vehicle_filing_cannot_change_the_inventory_proof_or_prior_trade_result(lab):
    recall = "research/domestic-output/assembly-files.json#/recall.txt"
    affected = lab.walk(recall, reverse=True)
    assert {"evidence:cluster-population", "q:capacity.variants"} <= affected.keys()
    assert not {"claim:backup", "q:capacity.reversal", "evidence:shipment-mix"} & affected.keys()
    rule = lab.walk("q:capacity.backup")
    assert {"assumption:shared-stock", "lean:ResearchLab.Reserves.fits_iff"} <= rule.keys()
    assert recall not in rule


def test_hourly_supply_does_not_inherit_the_johnsonville_unit_dispute(lab):
    dispute = lab.walk("assumption:delivery-grid-million-kwh", reverse=True)
    shortfall = "claim:delivery-hours-shortfall"
    capacity = "claim:delivery-hours-store"
    assert "claim:delivery-grid-dates-insufficient" in dispute
    assert not {shortfall, capacity} & dispute.keys()
    assert {shortfall, capacity} <= lab.walk(
        "assumption:delivery-hours-limits", reverse=True
    ).keys()

    sources = "research/delivery-frontier/grid-files.json#/upstream/"
    hours = lab.walk(sources + "emissions-hourly-2025-ky.csv", reverse=True)
    assert {shortfall, capacity} <= hours.keys()
    demand = lab.walk(sources + "EIA930_BALANCE_2025_Jan_Jun.csv", reverse=True)
    assert shortfall in demand and capacity not in demand
    assert "lean:Studies.CurtailedStorage.firm_load_iff" in lab.walk(capacity)


def test_extraction_routes_in_actual_terms(lab):
    assert "lean:ResearchLab.Information.Menu.exact_line" in lab.walk("claim:meter")
    assert "lean:ResearchLab.Economics.buffer_iff" in lab.walk("claim:storage")
    assert "vendor:IsBestResponse.congr_payoff" in lab.walk("lean:ResearchLab.no_preferred_switch")
    assert "research/early-warning/cohorts.md" in lab.walk("pmid:39532185", reverse=True)


def test_contested_application_and_proven_result_are_separable(lab):
    affected = lab.walk("assumption:breadth-transfer", reverse=True)
    assert "claim:proxy" in affected
    assert "research/export-entry/breadth.md" in affected
    assert "claim:unidentified" not in affected
    assert "claim:export-scales" not in affected
    assert "q:worlds.breadth" not in affected
    assert not any(k.startswith("lean:") for k in affected)
    # An input correction affects the reported counts, not a theorem or the interval result.
    source = "https://dataverse.harvard.edu/api/access/datafile/13685115"
    corrected = lab.affected([source])
    assert {"claim:export-scales", "q:worlds.breadth"} <= corrected
    assert "claim:unidentified" not in corrected


def test_counterfactual_withdrawal_of_energy_source(lab):
    key = "research/data-centers/hourly-files.json"
    origin = next(k for k in lab.walk(key) if k.startswith("https://www.eia.gov/"))
    changed = lab.walk(origin, reverse=True)
    assert "claim:hourly-example" in changed
    assert "claim:storage" not in changed
    assert "lean:Studies.DataCenters.hourly_storage_iff" not in changed
    assert "assumption:dispatch-repeat" in lab.walk("claim:annual-loading")
    recent = "research/data-centers/output-files.json#/f923_2022.zip"
    early = "research/data-centers/output-files.json#/f923_2018.zip"
    evidence = lab.walk("assumption:dispatch-repeat")
    assert recent in evidence and early not in evidence
    assert len([k for k in evidence if lab.nodes[k]["kind"] == "entry"]) == 10
    shared = dict(lab.shared(["model:breadth", "model:entry"]))
    assert [k for k in shared if lab.nodes[k]["kind"] == "entry"] == [
        "data/collections/atlas-v1.json#/sources/hs92_country_product_year_4"
    ]


def test_references_do_not_confer_support_and_cycles_terminate():
    db = Knowledge()
    for key in ("upstream", "paper", "comment"):
        db.node(key, "paper")
    db.link("paper", "uses", "upstream", "a")
    db.link("comment", "cites", "paper", "b")
    db.link("paper", "references", "comment", "c")
    db.validate()
    assert not db.walk("comment")
    assert len(db.walk("comment", references=True)) == 2
    assert not db.walk("upstream", reverse=True, depth=0)
    assert set(db.walk("upstream", reverse=True, references=True, depth=1)) == {"paper"}
    assert db.affected(["upstream"]) == {"paper", "upstream"}
    db.link("upstream", "uses", "paper", "d")
    with pytest.raises(ValueError, match="cycle"):
        db.validate()


def test_public_report_to_lean_and_which_result_changes(lab):
    file = "research/data-centers/operator-results.json"
    base = f"field:{file}#/ercot/approved_loads_nov_2026/"
    energy, power = "claim:november-energy", "claim:coincident-limit"
    proof = "lean:Studies.DataCenters.november_peak_bound"
    study = "research/data-centers/texas.md"
    chain = lab.walk(energy)
    assert {power, proof, "proofs/CheckPeak.lean", "assumption:reported-sum"} <= chain.keys()
    reports = [k for k in chain if lab.nodes[k]["kind"] == "entry"]
    assert reports == ["research/data-centers/operator-files.json#/tx-peak.pdf"]
    assert {energy, power} <= lab.affected([file])
    assert {energy, power} <= lab.affected(reports)
    assert proof not in lab.affected(reports)
    assert power not in lab.affected(["assumption:local-month"])

    def correction(field):
        previous = json.loads(json.dumps(lab.export()))
        previous["nodes"][file]["sha256"] = "a" * 64
        previous["nodes"][base + field]["value"] += 1
        return {k for k, _, _ in lab.changes(previous)}

    changed = correction("hours")
    assert {study, energy} <= changed
    assert {proof, power, "assumption:reported-sum"}.isdisjoint(changed)
    changed = correction("sum_of_peaks_mw")
    assert {study, energy, power, "assumption:reported-sum"} <= changed
    assert proof not in changed


def test_numeric_field_fails_closed():
    def select(data):
        db = Knowledge()
        db.node("result", "claim")
        db.node("record", "record")
        field = "field:record#/a~1b~0/0"
        db.link("result", "uses", field, "test")
        manifest(db, "record", data)
        db.validate()
        return db.nodes[field]["value"]

    assert select({"a/b~": [0]}) == 0
    with pytest.raises(ValueError, match="Dangling"):
        select({"a/b~": []})
    for wrong in (None, "721", False, [], {}):
        with pytest.raises(ValueError, match="numeric field"):
            select({"a/b~": [wrong]})


def test_citations_to_pinned_pages_need_a_decision():
    db = Knowledge()
    report, file = "research/topic/README.md", "research/topic/files.json"
    db.node(report, "paper")
    db.node(file, "record")
    db.node("source", "source")
    url = "https://example.org/report.pdf"
    item = f"{file}#/report"
    db.link(report, "uses", "source", report, review="inventory")
    db.link(report, "context", file, report, review="inventory")
    manifest(db, file, {"report": {"url": url, "sha256": "b" * 64}})
    markdown(db, report, f"[Page]({url}#page=9)", set(db.nodes))
    db.validate()
    missing = list(db.gaps())
    assert any("Unassigned study input" in line for line in missing)
    assert any("Unclassified archived citation" in line for line in missing)
    db.link(report, "context", item, report, review="inventory")
    assert not list(db.gaps())
    assert report not in db.affected([url])
    db.link(report, "uses", file, report, review="second use")
    assert report in db.affected([url]) and report in db.affected([item])
    assert not list(db.gaps())


def test_readers_of_a_dated_disclosure(lab):
    prefix = "research/data-centers/"
    shared = dict(lab.shared([prefix + "power-gate.md", prefix + "turbines.md"]))
    sources = {k for k in lab.walk("evidence:yates-9") if lab.nodes[k]["kind"] == "entry"}
    assert sources == {
        prefix + "outlook-files.json#/southern-3q26.pdf",
        prefix + "outlook-files.json#/yates-9.html",
    }
    assert sources <= shared.keys()
    assert "evidence:yates-9" in shared
    # An open lead cannot supply the missing calendar.
    assert "evidence:yates-9" not in lab.walk("q:worlds.slack")
    assert "evidence:yates-9" in lab.walk("q:worlds.slack", references=True)
    entries = {
        k
        for k, v in lab.nodes.items()
        if v["kind"] == "entry" and k.startswith(("research/", "releases/"))
    }
    assert len(entries) >= 100
    assert all(
        any(lab.nodes[x]["kind"] == "paper" for x in lab.affected([k]))
        or any(e.review and e.relation == "context" for e in lab.incoming[k])
        for k in entries
    )


def test_penalty_and_forecast_are_different_claims(lab):
    prices = lab.affected(["assumption:daily-cost"])
    assert {"claim:daily-regret", "claim:daily-explain"} <= prices
    assert {"claim:daily-failure", "claim:daily-limits"}.isdisjoint(prices)
    assert "lean:Studies.DailyQueue.interaction" in lab.walk("claim:daily-limits")
    jobs = lab.affected(["research/constraint-tests/daily-files.json#/workload"])
    assert {"claim:daily-failure", "claim:daily-regret", "claim:daily-limits"} <= jobs
    assert "claim:queue-week" not in jobs
    assert "lean:ResearchLab.JobQueue.average_le" in lab.walk("claim:daily-failure")
    assert "assumption:delivery-hours-limits" in lab.walk("claim:queue-week")


def test_documents_and_conditional_implications(lab):
    root = "research/constraint-tests/"
    pump = root + "pumps-files.json#/documents/"
    amended = lab.affected([pump + "honda-let"])
    assert "claim:pump-delta" in amended
    assert "claim:pump-rights" not in amended
    patent = lab.affected([pump + "aisan-patent"])
    assert "claim:pump-rights" in patent
    assert {"claim:pump-route", "claim:pump-labels", "claim:pump-resilience"}.isdisjoint(patent)
    corrected = lab.affected([root + "ownership-files.json#/documents/fy25"])
    assert "claim:venture-allocation" in corrected
    assert "claim:venture-switch" not in corrected
    alternative = lab.walk("claim:venture-switch")
    assert {
        "lean:ResearchLab.Incidence.difference",
        "lean:ResearchLab.Launch.cheaper",
        "assumption:venture-shares",
    } <= alternative.keys()
    assert {"assumption:queue", "assumption:billing"} <= alternative.keys()
    assert {
        "claim:ramp-window",
        "assumption:optional",
        "assumption:matching",
        "assumption:ramp-calendar",
        "assumption:closed-ledger",
        "assumption:ceiling",
    }.isdisjoint(alternative)
    assert "lean:Studies.JointVenture.margin" not in lab.walk("claim:venture-growth")


def test_remedy_comparisons_separate_windows_and_filing_evidence(lab):
    root = "research/remedy-time/"
    revisit = lab.affected([root + "routes-files.json#/documents/revisit"])
    assert {"claim:remedy-ford", "claim:remedy-rework", "q:capacity.remedies"} <= revisit
    assert {"claim:remedy-trim", "claim:remedy-main", "claim:remedy-growth"}.isdisjoint(revisit)
    camera = lab.affected([root + "reports-files.json#/documents/24v718-q1671"])
    assert {"claim:remedy-main", "claim:remedy-average", "claim:remedy-growth"} <= camera
    assert {"claim:remedy-rework", "claim:remedy-ford"}.isdisjoint(camera)
    narrative = lab.affected(["assumption:remedy-prefiled"])
    assert "claim:remedy-prior-r1" in narrative
    assert {"claim:remedy-main", "claim:remedy-growth", "claim:remedy-prior-ocean"}.isdisjoint(
        narrative
    )
    assert "lean:ResearchLab.Completion.growth_sharp" in lab.walk("claim:remedy-growth")
    assert "lean:ResearchLab.Rework.range" in lab.walk("claim:remedy-rework")


def test_quarterly_coverage_is_separate_from_a_makers_story(lab):
    root = "research/remedy-time/"
    counts = "field:" + root + "agency.json#/tables/"
    kia = lab.affected([counts + "24v962-agency/rows/1/done"])
    assert "claim:remedy-secondary" in kia
    assert {"claim:remedy-main", "claim:remedy-window"}.isdisjoint(kia)
    lamps = lab.affected([counts + "25v085-agency/rows/0/done"])
    assert {"claim:remedy-main", "claim:remedy-window", "claim:remedy-counts"} <= lamps
    assert {"claim:remedy-rework", "claim:remedy-prior-r1"}.isdisjoint(lamps)
    assert "lean:ResearchLab.Completion.during" in lab.walk("claim:remedy-window")
    assert "proofs/CheckRemedy.lean" in lab.walk("claim:remedy-main")
    assert "claim:remedy-main" not in lab.affected([root + "pdf-results.json"])
    challenge = lab.affected([root + "review-files.json#/documents/owners"])
    assert "claim:ocean-reconcile" in challenge
    assert {"claim:ocean-terms", "claim:remedy-main", "claim:remedy-growth"}.isdisjoint(challenge)
    assert "lean:ResearchLab.Rework.absent" in lab.walk("claim:ocean-reconcile")


def test_pressure_payoffs_and_scarcity_payment_are_separate(lab):
    premium = lab.affected(["assumption:stop-premium"])
    assert "claim:adv-menu" in premium
    assert {"claim:adv-cutoffs", "claim:adv-time", "claim:adv-join"}.isdisjoint(premium)
    timing = lab.affected(["assumption:adv-time"])
    assert {"claim:adv-credit", "claim:adv-time", "claim:adv-join"} <= timing
    assert "claim:adv-join" not in lab.affected(["assumption:adv-loan"])


def test_advantage_evidence_does_not_calibrate_the_games(lab):
    source = "research/advantage/files.json#/documents/"
    china = lab.affected([source + "china25.pdf"])
    assert {"claim:adv-route", "claim:adv-volumes"} <= china
    assert {"claim:adv-origin", "claim:adv-scope"}.isdisjoint(china)
    survey = lab.affected([source + "iea26.pdf"])
    assert {"claim:adv-origin", "claim:adv-volumes"} <= survey
    revision = lab.affected([source + "revision.zip"])
    assert "claim:adv-revised" in revision
    assert {"claim:adv-pilot", "claim:adv-weights"}.isdisjoint(revision)
    outcomes = lab.affected([source + "outcome.zip"])
    assert {"claim:adv-pilot", "claim:adv-weights", "claim:adv-revised"} <= outcomes
    games = {"claim:adv-menu", "claim:adv-cutoffs", "claim:adv-join", "claim:adv-coexist"}
    assert games.isdisjoint(china | survey | outcomes | revision)
    assert games <= lab.walk("q:worlds.power").keys()


def test_dated_gas_records_have_distinct_roles(lab):
    origin = "claim:adv-gas-origin"
    refused = "claim:adv-refused"
    calendar = "claim:adv-calendar"
    premise = "claim:adv-gas-game"
    border = "research/advantage/summer-files.json#/documents/"
    regional = lab.affected([border + "conexus-entry.csv"])
    assert origin in regional
    assert {calendar, refused, premise, "claim:adv-entry"}.isdisjoint(regional)
    load = lab.affected([border + "load.xlsx"])
    assert {calendar, premise, "claim:adv-gas-stock", "claim:adv-precut"} <= load
    assert {refused, origin, "claim:adv-entry"}.isdisjoint(load)
    event = lab.affected([border + "imatra.csv"])
    assert {refused, premise} <= event
    assert {calendar, origin, "claim:adv-entry"}.isdisjoint(event)


def test_political_expectations_are_separate_from_physical_feasibility(lab):
    belief = lab.affected(["assumption:adv-known"])
    assert "claim:adv-gas-game" in belief
    assert {"claim:adv-calendar", "claim:adv-gas-stock", "claim:adv-refused"}.isdisjoint(belief)
    assert "lean:ResearchLab.DatedSupply.deterrence" in lab.walk("claim:adv-gas-game")
    assert "lean:ResearchLab.DatedSupply.deterrence" not in lab.walk("claim:adv-gas-stock")
    assert "lean:ResearchLab.DatedSupply.feasible" in lab.walk("claim:adv-gas-stock")


def test_graph_change_includes_removed_support():
    before, after = Knowledge(), Knowledge()
    for db in [before, after]:
        db.node("claim", "claim")
        db.node("result", "paper")
        db.node("citing", "paper")
        db.link("result", "reports", "claim", "paper")
        db.link("citing", "references", "result", "page")
    before.node("old", "input")
    before.link("claim", "uses", "old", "paper")
    previous = json.loads(json.dumps(before.export()))
    assert not list(before.changes(previous))
    explanations = {}
    assert list(after.changes(previous, explanations=explanations)) == [
        ("claim", "changed", "claim"),
        ("old", "removed", "input"),
        ("result", "recheck", "paper"),
    ]
    assert explanations["result"] == "reports → claim · removed uses · old · paper"
    with pytest.raises(ValueError):
        list(after.changes({}))


def test_changed_challenge_calls_for_review_without_becoming_support():
    db = Knowledge()
    db.node("paper", "paper")
    db.node("premise", "assumption", status="hypothesis")
    db.node("objection", "record", sha256="b" * 64)
    db.link("paper", "assumes", "premise", "p")
    db.link("premise", "challenged_by", "objection", "q")
    assert db.affected(["objection"]) == {"objection"}
    old = json.loads(json.dumps(db.export()))
    old["nodes"]["objection"]["sha256"] = "a" * 64
    explanations = {}
    assert ("paper", "recheck", "paper") in list(db.changes(old, explanations=explanations))
    assert "challenged_by → objection · file contents changed" in explanations["paper"]
    db.nodes["premise"]["status"] = "withdrawn"
    list(db.changes(old, explanations=explanations))
    assert "status hypothesis → withdrawn" in explanations["paper"]


def test_revised_section_triggers_only_the_relevant_application(tmp_path):
    def example(cost):
        db = Knowledge()
        db.node("paper.md", "paper")
        db.node("input", "input")
        text = f"# Forecast\n## Costs\n### Setup\n{cost}\n## Timing\nTwo days\n"
        markdown(db, "paper.md", text, {"paper.md"})
        for claim in ("costs", "timing"):
            db.node(claim, "claim")
            db.link("paper.md", "reports", claim, "paper.md", review="notes")
            db.link(claim, "uses", "input", f"paper.md#{claim}", review="notes")
        return db

    path = tmp_path / "before.json"
    path.write_text(json.dumps(example(60).export()))
    saved = baseline(str(path), tmp_path)
    assert list(example(60).changes(saved)) == []
    assert list(example(0).changes(saved)) == [
        ("costs", "recheck", "claim"),
        ("paper.md", "recheck", "paper"),
    ]


def test_links_across_archived_samples(lab):
    joint = lab.shared(["model:claims", "model:literature"])
    entries = [key for key, _ in joint if lab.nodes[key]["kind"] == "entry"]
    assert entries == ["releases/lab-v1.json#/files/evidence-frontier~1cohort.jsonl.gz"]
    assert "assumption:exchangeable" in lab.walk("model:replication")
    assert "evidence:effects" in lab.affected(["pmid:39079993"])
    assert "evidence:effects" not in lab.affected(["pmid:14722144"])


def test_review_validation():
    db = Knowledge()
    db.node("paper.md", "paper")
    db.anchors["paper.md"] = {"results"}
    row = {
        "source": "paper.md",
        "relation": "applies",
        "targets": ["lean:T"],
        "locator": "paper.md#missing",
        "reason": "Uses T for its upper bound.",
    }

    def add(**changes):
        db.add_reviews("review", {"nodes": [], "links": [{**row, **changes}]})

    with pytest.raises(ValueError, match="Missing review location"):
        add()
    row["locator"] = "paper.md#results"
    with pytest.raises(ValueError, match="Invalid review"):
        add(reason="")
    with pytest.raises(ValueError, match="Invalid review"):
        add(relation="unregistered")
    add()
    with pytest.raises(ValueError, match="Duplicate"):
        add()
    with pytest.raises(ValueError, match="Dangling"):
        db.validate()
    db.node("lean:T", "theorem")
    db.validate()
    add(source="lean:T", relation="uses", targets=["paper.md"])
    with pytest.raises(ValueError, match="application"):
        db.validate()


def test_empirical_assumption_needs_evidence():
    db = Knowledge()
    db.node("claim", "claim")
    db.node("input", "assumption", status="empirical")
    db.link("claim", "assumes", "input", "results", review="manual")
    with pytest.raises(ValueError, match="without calibration"):
        db.validate()
    db.node("series", "evidence", status="synthetic")
    db.link("input", "calibrated_by", "series", "table", review="manual")
    with pytest.raises(ValueError, match="without calibration"):
        db.validate()
    db.nodes["series"]["status"] = "observed"
    with pytest.raises(ValueError, match="No recorded source for series"):
        db.validate()
    db.node("data", "input")
    db.link("series", "uses", "data", "table")
    db.validate()
    db.node("fit", "model", status="calibrated")
    with pytest.raises(ValueError, match="No recorded source"):
        db.validate()
    db.link("fit", "uses", "series", "table")
    db.validate()


def test_private_files_and_symlinks_are_excluded(tmp_path, monkeypatch):
    monkeypatch.delenv("RESEARCH_LAB_REPLAY_COMMIT", raising=False)

    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init")
    with pytest.raises(ValueError, match="No files"):
        indexed(tmp_path)
    (tmp_path / "article.md").touch()
    (tmp_path / "private.md").touch()
    git("add", "article.md")
    assert indexed(tmp_path) == {"article.md"}
    git("-c", "user.name=Lab", "-c", "user.email=test@example.org", "commit", "-qm", "first")
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tmp_path, text=True).strip()
    archive = tmp_path / ".local/tmp/replay-demo"
    archive.mkdir(parents=True)
    (archive / "article.md").touch()
    (archive / "private.md").touch()
    with monkeypatch.context() as context:
        context.setenv("RESEARCH_LAB_REPLAY_COMMIT", rev)
        assert indexed(archive) == {"article.md"}
        context.setenv("RESEARCH_LAB_REPLAY_COMMIT", "HEAD")
        with pytest.raises(ValueError, match="full replay commit"):
            indexed(archive)
    (tmp_path / "public").symlink_to(tmp_path / "private.md")
    git("add", "public")
    with pytest.raises(ValueError, match="regular"):
        indexed(tmp_path)


def test_sources_and_location():
    db = Knowledge()
    db.node("paper.md", "paper")
    db.node("next/README.md", "paper")
    markdown(db, "paper.md", "[Observation](next/) · PMID 12345", set(db.nodes))
    assert set(db.walk("paper.md", references=True)) == {"next/README.md", "pmid:12345"}
    assert reference(db, "https://pubmed.ncbi.nlm.nih.gov/12345/") == "pmid:12345"
    assert reference(db, "https://arxiv.org/pdf/2302.06590.pdf#page=2") == "arxiv:2302.06590"
    assert reference(db, "https://arxiv.org/abs/2302.06590v2") == "arxiv:2302.06590v2"
    assert (
        reference(db, "https://pmc.ncbi.nlm.nih.gov/articles/PMC11723488/#sec16") == "pmc:11723488"
    )
    markdown(db, "paper.md", "(10.1000/Topic.11). arXiv:2302.06590v2", set(db.nodes))
    assert {"doi:10.1000/topic.11", "arxiv:2302.06590v2"} <= set(
        db.walk("paper.md", references=True)
    )
    db.node("lock", "manifest")
    manifest(db, "lock", {"a/b": [{"sha256": "a" * 64, "url": "https://example.org/raw"}]})
    assert len(db.walk("lock")["https://example.org/raw"]) == 2
    assert db.walk("lock")["sha256:" + "a" * 64][0].locator == "lock#/a~1b/0/sha256"


def test_code_embedded_input_and_shared_sources():
    db = Knowledge()
    for name in ["a", "b", "c"]:
        db.node(name, "program")
    digest, url = "a" * 64, "https://example.org/data"
    text = f'SOURCE = ("https://example.org/" "data")\nSHA256 = "{digest}"'
    program(db, "a", text, set())
    manifest(db, "b", {"sha256": digest, "url": url})
    program(db, "c", text + '\nSHA = "' + "b" * 64 + '"', set())
    db.validate()
    assert set(dict(db.shared(["a", "b"]))) == {"sha256:" + digest, url}
    assert not list(db.shared(["a", "b", "c"]))
    assert url in dict(db.shared(["a", "b", "c"], references=True))
    with pytest.raises(ValueError, match="distinct"):
        list(db.shared(["a", "a"]))


def test_calibration_is_separate_from_qualification(lab):
    key = next(k for k in lab.nodes if k.endswith("Case7-trafo-100-25.pdf#page=2"))
    hit = lab.affected([key])
    assert {"evidence:transformer-designs", "assumption:cc-copper", "q:worlds.copper"} <= hit
    assert "assumption:qualified" not in hit
    assert "model:elasticity" not in hit
    assert "model:screening" in lab.affected(["pmid:38466390"])
    assert "lean:Studies.SecondRead.displaced_review" not in lab.affected(["pmid:38466390"])


def test_stale_proof_inventory_cannot_pass():
    db = Knowledge()
    path = "proofs/ResearchLab/Example.lean"
    db.node(path, "lean-file", sha256="a" * 64)
    record = {"sources": {path: "b" * 64}, "declarations": {}}
    with pytest.raises(ValueError, match="Stale"):
        proofs(db, record, {path})
    with pytest.raises(ValueError, match="modules"):
        proofs(db, record, set())


def test_source_tables_and_withdrawal(lab):
    effects = lab.walk("research/evidence-frontier/effects.csv")
    assert len({k for k in effects if k.startswith("pmid:")}) == 6
    assert "pmid:35364066" in effects
    assert "pmid:14722144" not in effects  # related follow-up, no separate estimate
    assert "pmid:14722144" in lab.walk("research/evidence-frontier/effects.csv", references=True)
    assert "https://www.st.com/resource/en/data_brief/b-g431b-esc1.pdf" in lab.walk(
        "research/production-graph/robot-parts-lock.json"
    )
    db = Knowledge()
    db.node("a", "assumption", review="ledger", status="scenario")
    with pytest.raises(ValueError, match="Unused"):
        db.validate()
    db.nodes["a"]["status"] = "withdrawn"
    db.validate()


def test_monitor_path_keeps_background_and_pool_assumptions_separate(lab):
    cutoff = lab.walk("claim:monitor-cutoff")
    trade = lab.walk("claim:monitor-classes")
    ruling = "research/reallocation/monitor.json#/documents/mirror.html"
    context = "research/production-graph/components.md"
    assert {
        "lean:ResearchLab.DependencyPath.path_bound",
        "lean:ResearchLab.Exposure.interval",
        "assumption:monitor-bypass",
        "evidence:monitor-assembly",
        ruling,
    } <= cutoff.keys()
    assert context in lab.walk("evidence:monitor-assembly", references=True)
    assert (
        not {
            context,
            "lean:Studies.RobotParts.assembly_limit",
            "assumption:monitor-unit",
            "evidence:monitor-pool",
            "research/reallocation/monitor.json#/documents/2025.json",
        }
        & cutoff.keys()
    )
    assert {"assumption:monitor-unit", "evidence:monitor-pool"} <= trade.keys()
    assert not {"assumption:monitor-bypass", "evidence:monitor-assembly"} & trade.keys()
    # A whole-file withdrawal can affect every field. A comparison of two
    # snapshots tests each pinned scalar separately.
    changed = lab.consumers([ruling], comparing=True)
    assert "claim:monitor-cutoff" in changed
    assert "claim:monitor-classes" not in changed


def test_brief_separates_decision_assumptions(lab):
    note = "research/trade-stop/commitment.md"
    iid = "assumption:lot-independence"
    scope = "assumption:stop-wire"
    summary = lab.brief([note], [iid])
    assert scope in summary["common"]
    claims = summary["claims"]
    assert {k for k, v in claims.items() if v["recheck"]} == {
        "claim:commit-fixed",
        "claim:commit-gate",
        "claim:commit-game",
        "claim:commit-shortfall",
    }
    assert "assumption:lot-posterior" not in claims["claim:one-report"]["assumptions"]
    assert "assumption:full-order" not in claims["claim:commit-shortfall"]["assumptions"]
    assert "assumption:early-report" not in claims["claim:commit-fixed"]["assumptions"]
    both = lab.brief([note, "claim:posterior-mix"], ["assumption:early-report", scope])
    for key, row in both["claims"].items():
        assert row["recheck"][scope][0] == key and row["recheck"][scope][-1] == scope
    assert "assumption:early-report" in both["claims"]["claim:posterior-mix"]["recheck"]
    assert lab.brief([note], [iid]) == summary


def test_brief_detects_concerns_and_excludes_citations():
    db = Knowledge()
    db.node("claim:c", "claim", status="conditional", test="Repeat", title="Result")
    db.node("a", "assumption", status="withdrawn")
    db.node("m", "model")
    db.node("citation", "paper")
    db.link("claim:c", "uses", "m", "page")
    db.link("m", "assumes", "a", "page")
    db.link("m", "challenged_by", "citation", "page")
    db.link("claim:c", "context", "citation", "page")
    row = db.brief(["claim:c"], ["citation", "a"])["claims"]["claim:c"]
    assert row["review"] == ["a", "m"]
    assert row["recheck"] == {"a": ["claim:c", "m", "a"]}
    with pytest.raises(ValueError, match="Unknown"):
        db.brief(["claim:c"], ["typo"])
    with pytest.raises(ValueError, match="No claims"):
        db.brief(["citation"])
    with pytest.raises(ValueError, match="at least one"):
        db.brief([])
