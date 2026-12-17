"""Check the language, its evidence requirements and the optimized pair search offline."""

import re
from dataclasses import replace
from fractions import Fraction
from itertools import combinations, product
from random import Random

import pytest
from claims import Claim, verify
from distinct import Counts
from pair_study import HERE, predict
from pairs import Index, Observations, Paper
from plan import TOPICS, History, Plan, Ranking, Search, compile_plan

TEXT = (HERE / "biliary.plan").read_text()
DEFAULT = compile_plan(TEXT)
HISTORY = History("biliary", 2020, 2011, 1)


def test_roundtrip():
    assert DEFAULT.english() == TEXT
    for topic, rank, reuse, end in product(TOPICS, Ranking, (True, False), (None, 2025)):
        search = Search(replace(HISTORY, topic=topic), rank, 1, reuse)
        plan = Plan(search, end)
        assert compile_plan(plan.english()) == plan


@pytest.mark.parametrize(
    ("old", "new", "error"),
    [
        ("biliary", "everything", "Unknown title screen"),
        ("2011", "2021", "Candidate years"),
        ("3 citations", "0 citations", "positive"),
        ("Exclude", "Ignore", "exclusions"),
        ("titles and neighbors", "future citations", "historical scores"),
        ("20 pairs", "0 pairs", "positive"),
        ("from 2021", "from 2020", "immediately after"),
        ("through 2025", "through 2019", "observation period"),
        ("Check joint citations from 2021 through 2025.\n", "", "candidate report"),
        ("observed links", "new discoveries", "Novelty"),
        ("observed links", "causal relationships", "cause"),
        ("observed links.", "observed links.\nEmail results.", "instructions"),
    ],
)
def test_reject_unsupported_meanings(old, new, error):
    with pytest.raises(ValueError, match=error):
        compile_plan(TEXT.replace(old, new))


def paper(pmid, year, *refs, title=""):
    return Paper(pmid, year, title, frozenset(refs))


def records():
    return [
        paper(10, 1992),
        paper(11, 2011, 11, 12, 999),  # Self, later and out-of-screen references.
        paper(12, 2012),
        paper(13, 2012),
        paper(14, 2013, 11),
        paper(20, 2015, 10, 11, 11),
        paper(21, 2016, 10, 12),
        paper(22, 2020, 13, 14),
        paper(35, 2023, 11, 12),
        paper(34, 2021, 11, 12),
        paper(33, 2021, 11, 12),
        paper(36, 2025, 11),
        paper(37, 2026, 12, 13),
    ]


def test_cutoff_direction_exclusions_and_bridge():
    rows = records()
    index = Index(HISTORY, rows)
    assert index.lists[11] == set()
    assert index.pool == [11, 12, 13, 14]
    assert index.cited_by[11] == {14, 20}
    assert not index.eligible(11, 14)  # Direct citation.
    assert not index.eligible(13, 14)  # Prior co-citation.
    assert index.eligible(11, 12)
    assert index.evidence((11, 12))["path"] == [11, 20, 10, 21, 12]
    searches = [Search(HISTORY, r, 3) for r in Ranking]
    previous = [p for p in rows if p.year <= 2020]
    assert predict(HISTORY, searches, rows) == predict(HISTORY, searches, previous)
    with pytest.raises(ValueError, match="Duplicate"):
        Index(HISTORY, rows + [rows[0]])
    with pytest.raises(ValueError, match="eligible pairs"):
        Index(HISTORY, rows[:4]).rank(searches)
    with pytest.raises(ValueError, match="same history"):
        index.rank([DEFAULT.search])


def test_witness_year_source_and_scope():
    index = Index(HISTORY, records())
    plan = Plan(Search(HISTORY, Ranking.NEIGHBORS, 1), 2025)
    count, rankings = index.rank([plan.search])
    assert count == 4
    pairs = rankings[plan.search]
    obs = Observations(index, records(), 2025)
    assert obs.check(plan, pairs) == {
        "pairs": 1,
        "papers": 2,
        "hits": 1,
        "repeated": 1,
        "sources": 3,
        "first": [[2021, 33]],
    }
    assert obs.check(plan, [(12, 13)])["first"] == [None]
    claim = Claim.parse("In biliary, paper 35 cited both 12 and 11 in 2023.")
    assert verify(claim, plan, pairs, obs) == "In biliary, paper 35 cited both 11 and 12 in 2023."
    with pytest.raises(ValueError, match="scoped citation"):
        Claim.parse(claim.english() + " This proves a discovery.")
    for edited, error in [
        (replace(claim, topic="gastric"), "topic"),
        (replace(claim, source=33), "year"),
        (replace(claim, year=2022), "year"),
        (replace(claim, pair=(12, 13)), "not selected"),
        (replace(claim, source=36, year=2025), "both references"),
    ]:
        with pytest.raises(ValueError, match=error):
            verify(edited, plan, pairs, obs)
    with pytest.raises(ValueError, match="no matching"):
        verify(claim, Plan(plan.search), pairs, obs)
    with pytest.raises(ValueError, match="reference lists"):
        Observations(index, [paper(70, 2024)], 2025)
    with pytest.raises(ValueError, match="Duplicate"):
        Observations(index, [paper(11, 2021, 12)], 2025)


def test_bad_selection_fails():
    obs = Observations(Index(HISTORY, records()), records(), 2025)
    plan = Plan(Search(HISTORY, Ranking.NEIGHBORS, 2, True), 2025)
    with pytest.raises(ValueError, match="scopes"):
        obs.check(replace(plan, through=2024), [(11, 12)])
    for pairs in [[], [(11, 12)] * 2, [(11, 12), (12, 13), (12, 14)]]:
        with pytest.raises(ValueError, match="budget"):
            obs.check(plan, pairs)
    for pair in [(12, 11), (11, 14), (11, 999)]:
        with pytest.raises(ValueError, match="eligible"):
            obs.check(plan, [pair])
    with pytest.raises(ValueError, match="reused"):
        obs.check(plan, [(11, 12), (12, 13)])


def exhaustive(rows, search):
    """Independent quadratic oracle using sets, a full sort and a greedy pass."""
    history = search.history
    corpus = {p.pmid: p for p in rows if 1980 <= p.year <= history.cutoff}
    cited_by = {
        i: {j for j, p in corpus.items() if i != j and i in p.refs and q.year <= p.year}
        for i, q in corpus.items()
    }
    pool = sorted(i for i, s in cited_by.items() if s and corpus[i].year >= history.since)
    title = {i: set(re.findall("[a-z0-9]{3,}", corpus[i].title.lower())) for i in pool}
    graph = {i: {j for j in corpus if j != i and cited_by[i] & cited_by[j]} for i in pool}

    def similarity(left, right):
        return Fraction(len(left & right) ** 2, len(left) * len(right) or 1)

    scores = []
    for a, b in combinations(pool, 2):
        if a in cited_by[b] or b in cited_by[a] or cited_by[a] & cited_by[b]:
            continue
        pop = len(cited_by[a]) * len(cited_by[b])
        t = similarity(title[a], title[b])
        n = similarity(graph[a], graph[b])
        score = dict(zip(Ranking, (pop, t, n, t * n), strict=True))[search.ranking]
        scores.append((-score, -pop, a, b))
    result = []
    for _, _, a, b in sorted(scores):
        if search.disjoint and any(a in p or b in p for p in result):
            continue
        result.append((a, b))
        if len(result) == search.budget:
            break
    return len(scores), result


def test_row_pruning_and_ties_match_full_sort_on_generated_graphs():
    rng = Random(31)
    for _ in range(30):
        pool = list(range(11, 11 + rng.randint(6, 18)))
        rows = [paper(10, 1998)]
        for i in pool:
            words = rng.choices(["A", "Topic", "one", "two", "three", "42"], k=rng.randrange(5))
            rows += [paper(i, 2011, title=" ".join(words)), paper(i + 100, 2016, i)]
        for i in range(200, 214):
            rows.append(paper(i, 2019, *rng.sample([10, *pool], rng.randrange(1, 4))))
        rng.shuffle(rows)
        budget = rng.randint(1, 8)
        for disjoint in (True, False):
            searches = [Search(HISTORY, r, budget, disjoint) for r in Ranking]
            count, rankings = Index(HISTORY, rows).rank(searches)
            for search in searches:
                assert (count, rankings[search]) == exhaustive(rows, search)


def test_distinct_counts_and_rejections():
    text = (HERE / "overlap.plan").read_text()
    plan = Counts.parse(text)
    result = plan.solve()
    assert (result["minimum"], result["maximum"]) == (18, 22)
    with pytest.raises(ValueError, match="possible but unproven"):
        plan.solve("There are exactly 20 distinct people.")
    with pytest.raises(ValueError, match="impossible"):
        plan.solve("There are exactly 30 distinct people.")
    with pytest.raises(ValueError, match="No population"):
        replace(plan, abc=5).solve()
    resolved = Counts.parse(
        text.replace("Count distinct", "All three reports share 2 people.\nCount distinct")
    )
    assert resolved.solve("There are exactly 20 distinct people.")["minimum"] == 20
    with pytest.raises(ValueError, match="Expected a count"):
        Counts.parse(text.replace("share 4", "may share 4"))


def test_complete_small_populations():
    # Enumerate every feasible Venn diagram when each reported count is at most 3.
    # No individual region can contain more people than its smallest parent set.
    feasible = {}
    for cells in product(range(4), repeat=7):
        a, b, c, ab, ac, bc, t = cells
        reports = a + ab + ac + t, b + ab + bc + t, c + ac + bc + t
        if max(reports) <= 3:
            key = Counts(*reports, ab + t, ac + t, bc + t)
            feasible.setdefault(key, {})[sum(cells)] = cells
    for inputs in product(range(4), repeat=6):
        counts = Counts(*inputs)
        if counts not in feasible:
            with pytest.raises(ValueError, match="No population"):
                counts.solve()
            continue
        result = counts.solve()
        assert set(range(result["minimum"], result["maximum"] + 1)) == feasible[counts].keys()
        for witness in result["witnesses"]:
            values = tuple(witness.values())
            assert values == feasible[counts][sum(values)]
