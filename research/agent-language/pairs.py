"""Search among historical papers, then look for later co-citation witnesses."""

import heapq
import re
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations

from plan import History, Plan, Ranking, Search

type Pair = tuple[int, int]


@dataclass(frozen=True, slots=True)
class Paper:
    pmid: int
    year: int
    title: str
    refs: frozenset[int]


def tokens(title):
    return set(re.findall("[a-z0-9]{3,}", title.lower()))


def bitsets(groups):
    """One shared vocabulary per feature. Contents only determine intersections and counts."""
    words = {}
    result = {}
    for pmid, group in groups.items():
        bits = 0
        for token in group:
            bits |= 1 << words.setdefault(token, len(words))
        result[pmid] = bits
    return result


class Index:
    """A single title screen as of a fixed publication year. No future records retained."""

    def __init__(self, history: History, papers: list[Paper]):
        self.history = history
        self.papers = {}
        for p in papers:
            if 1980 <= p.year <= history.cutoff:
                if p.pmid in self.papers:
                    raise ValueError(f"Duplicate PMID {p.pmid}")
                self.papers[p.pmid] = p
        self.cited_by = defaultdict(set)
        self.lists = {}
        for p in self.papers.values():
            eligible = {
                r
                for r in p.refs
                if r != p.pmid and r in self.papers and self.papers[r].year <= p.year
            }
            self.lists[p.pmid] = eligible
            for r in eligible:
                self.cited_by[r].add(p.pmid)
        self.pool = sorted(
            i
            for i, cites in self.cited_by.items()
            if len(cites) >= history.minimum and self.papers[i].year >= history.since
        )
        self.neighbors = {}
        for i in self.pool:
            others = set().union(*(self.lists[c] for c in self.cited_by[i]))
            others.discard(i)
            self.neighbors[i] = others
        self.words = {i: tokens(self.papers[i].title) for i in self.pool}

    def eligible(self, a, b):
        return (
            a != b
            and a in self.neighbors
            and b in self.neighbors
            and a not in self.lists[b]
            and b not in self.lists[a]
            and b not in self.neighbors[a]
        )

    def evidence(self, pair: Pair):
        """Identifiers to follow by hand, with one concrete path through a shared paper."""
        a, b = pair
        common = self.neighbors[a] & self.neighbors[b]
        result = {
            "pair": list(pair),
            "prior_citations": [len(self.cited_by[i]) for i in pair],
            "title_intersection": len(self.words[a] & self.words[b]),
            "title_sizes": [len(self.words[i]) for i in pair],
            "neighbor_intersection": len(common),
            "neighbor_sizes": [len(self.neighbors[i]) for i in pair],
        }
        if common:
            middle = min(common)
            result["path"] = [
                a,
                min(self.cited_by[a] & self.cited_by[middle]),
                middle,
                min(self.cited_by[b] & self.cited_by[middle]),
                b,
            ]
        return result

    def rank(self, searches: list[Search]):
        """Score pairs once. Retain enough of each row for exact global greedy selection."""
        if not searches or any(s.history != self.history for s in searches):
            raise ValueError("All searches need the same history")
        graphs, titles = bitsets(self.neighbors), bitsets(self.words)
        n = {i: max(1, len(self.neighbors[i])) for i in self.pool}
        t = {i: max(1, len(self.words[i])) for i in self.pool}
        popularity = {i: len(self.cited_by[i]) for i in self.pool}
        size = {}
        for s in searches:
            # Before choice k, at most 2(k-1) earlier partners of any free paper are taken.
            limit = 2 * s.budget - 1 if s.disjoint else s.budget
            size[s.ranking] = max(size.get(s.ranking, 0), limit)
        heads = {m: [] for m in size}
        count = 0
        for pos, a in enumerate(self.pool):
            scores = {m: [] for m in size}
            for b in self.pool[pos + 1 :]:
                if not self.eligible(a, b):
                    continue
                count += 1
                shared_t = (titles[a] & titles[b]).bit_count()
                shared_n = (graphs[a] & graphs[b]).bit_count()
                pop = popularity[a] * popularity[b]
                # Exact ratios preserve ties even if two different factorizations cancel.
                title = Fraction(shared_t**2, t[a] * t[b]) if shared_t else 0
                graph = Fraction(shared_n**2, n[a] * n[b]) if shared_n else 0
                values = {
                    Ranking.POPULARITY: pop,
                    Ranking.TITLES: title,
                    Ranking.NEIGHBORS: graph,
                    Ranking.BOTH: title * graph if title and graph else 0,
                }
                for method, row in scores.items():
                    row.append((values[method], pop, -a, -b))
            for method, row in scores.items():
                heads[method].extend(heapq.nlargest(size[method], row))
        if not count:
            raise ValueError("No eligible pairs in the search history")
        for head in heads.values():
            head.sort(reverse=True)
        selected = {}
        for s in searches:
            chosen = []
            used = set()
            for _, _, x, y in heads[s.ranking]:
                pair = -x, -y
                if s.disjoint and not used.isdisjoint(pair):
                    continue
                chosen.append(pair)
                used.update(pair)
                if len(chosen) == s.budget:
                    break
            selected[s] = chosen
        return count, selected


class Observations:
    """Missing joint references are unobserved. They do not establish absence."""

    def __init__(self, index: Index, later: list[Paper], through: int):
        self.index = index
        self.history = index.history
        self.through = through
        self.witnesses = defaultdict(list)
        self.records = {}
        self.with_refs = 0
        for p in later:
            if not self.history.cutoff < p.year <= through:
                continue
            if p.pmid in self.records or p.pmid in index.papers:
                raise ValueError(f"Duplicate PMID {p.pmid}")
            self.records[p.pmid] = p
            self.with_refs += bool(p.refs)
            for a, b in combinations(sorted(p.refs & index.neighbors.keys()), 2):
                if index.eligible(a, b):
                    self.witnesses[a, b].append(p.pmid)
        self.count = len(self.records)
        if not self.with_refs:
            raise ValueError("No reference lists to check in this period")
        for ids in self.witnesses.values():
            ids.sort(key=lambda i: (self.records[i].year, i))

    def check(self, plan: Plan, pairs: list[Pair]):
        if plan.through != self.through or plan.search.history != self.history:
            raise ValueError("Search and observation scopes differ")
        if not pairs or len(pairs) > plan.search.budget or len(set(pairs)) != len(pairs):
            raise ValueError("Expected distinct pairs within the reading budget")
        if any(a >= b or not self.index.eligible(a, b) for a, b in pairs):
            raise ValueError("Pairs must be eligible and in increasing PMID order")
        endpoints = {i for pair in pairs for i in pair}
        if plan.search.disjoint and len(endpoints) != 2 * len(pairs):
            raise ValueError("This search does not allow papers to be reused")
        witnesses = [self.witnesses.get(pair, []) for pair in pairs]
        sources = set().union(*witnesses)
        return {
            "pairs": len(pairs),
            "papers": len(endpoints),
            "hits": sum(bool(ids) for ids in witnesses),
            "repeated": sum(len(ids) >= 2 for ids in witnesses),
            "sources": len(sources),
            "first": [[self.records[w[0]].year, w[0]] if w else None for w in witnesses],
        }
