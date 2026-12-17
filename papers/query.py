"""Shared search grammar and ordering for the terminal, HTTP API and local workers."""

import re
from collections import Counter
from dataclasses import asdict, dataclass
from operator import itemgetter

SOURCES = ("pubmed", "arxiv")
ID = re.compile(r"(?ai)(pmid):([1-9]\d{0,12})|(arxiv):(\d{4}\.\d{4,5}|[a-z][a-z0-9.-]*/\d{7})")
LEXEME = re.compile(r'"([^"]+)"(\*?)|([^\s"]+)')


def identify(value):
    match = ID.fullmatch(value) if isinstance(value, str) else None
    if not match:
        raise ValueError("Supply a PMID or an arXiv ID, e.g. pmid:38572754 or arxiv:1207.1394")
    return ("pubmed", int(match[2])) if match[1] else ("arxiv", match[4])


def terms(q, *, body=False):
    if not isinstance(q, str) or not 1 <= len(q) <= 300 or not q.isprintable():
        raise ValueError("Enter a search of 1–300 characters on one line")
    words = []
    pos = 0
    for match in LEXEME.finditer(q):
        if q[pos : match.start()].strip() or (pos and pos == match.start()):
            raise ValueError("Separate terms with spaces and close each double quote")
        term = ((match[1] or match[3]) + (match[2] or "")).strip()
        if not term or not any(c.isalnum() for c in term):
            raise ValueError("Each term needs a word or number")
        if "*" in term and (body or not term.endswith("*") or term.count("*") != 1):
            raise ValueError("Only one trailing * is allowed per term, outside body searches")
        if term.endswith("*") and len(re.findall(r"[^\W_]", term.split()[-1])) < 3:
            raise ValueError("Use at least three letters or numbers for a prefix")
        words.append(term)
        pos = match.end()
    if q[pos:].strip() or not 1 <= len(words) <= 12:
        raise ValueError("Use 1–12 terms and close each double quote")
    return list(dict.fromkeys(words))


@dataclass(frozen=True)
class Query:
    q: str
    source: str = "both"
    scope: str = "title"
    after: int | None = None
    before: int | None = None
    order: str = "newest"
    available: bool = False
    limit: int = 20
    offset: int = 0

    def __post_init__(self):
        if self.source not in (*SOURCES, "both") or self.scope not in ("title", "abstract", "body"):
            raise ValueError("Choose a collection and search field")
        if self.order not in ("newest", "oldest", "cited") or type(self.available) is not bool:
            raise ValueError("Invalid sort order or text filter")
        if (
            self.order == "cited" or self.available or self.scope == "body"
        ) and self.source != "arxiv":
            raise ValueError("Body search, local text and citation sorting require arXiv")
        for year in (self.after, self.before):
            if year is not None and (type(year) is not int or not 1000 <= year <= 9999):
                raise ValueError("Use a four-digit year")
        if self.after and self.before and self.after > self.before:
            raise ValueError("The start year must be no later than the end year")
        if type(self.limit) is not int or not 1 <= self.limit <= 100:
            raise ValueError("Choose between 1 and 100 results")
        if type(self.offset) is not int or not 0 <= self.offset <= 1000:
            raise ValueError("Refine your search after the first 1,000 records")
        terms(self.q, body=self.scope == "body")

    @property
    def size(self):
        return self.limit + self.offset

    @property
    def collections(self):
        return SOURCES if self.source == "both" else (self.source,)

    def match(self):
        # Quoting every input term keeps FTS operators and column names literal.
        phrases = []
        for word in terms(self.q):
            prefix = word.endswith("*")
            phrases.append('"' + word.removesuffix("*") + '"' + ("*" if prefix else ""))
        expr = " AND ".join(phrases)
        return f"title : ({expr})" if self.scope == "title" else expr

    def filters(self):
        where, args = ["flagged=0"], []
        for op, year in ((">=", self.after), ("<=", self.before)):
            if year:
                where.append("year " + op + " ?")
                args.append(year)
        if self.available:
            where.append("has_text=1")
        if self.order == "cited":
            where.append("cites IS NOT NULL")
        return " AND ".join(where), args

    @property
    def ordering(self):
        year = "year ASC NULLS LAST" if self.order == "oldest" else "year DESC NULLS LAST"
        return ("cites DESC, " if self.order == "cited" else "") + year + ", ref DESC"

    def ranked(self, rows):
        # Stable sorts keep the same order across index parts and collections as within one part.
        ordered = sorted(
            rows, key=lambda hit: (hit["source"], identify(hit["ref"])[1]), reverse=True
        )
        ordered.sort(key=lambda hit: hit["source"])
        ordered.sort(
            key=lambda hit: (
                hit["year"] is None,
                (hit["year"] or 0) * (1 if self.order == "oldest" else -1),
            ),
        )
        if self.order == "cited":
            ordered.sort(key=itemgetter("cites"), reverse=True)
        return ordered

    def combine(self, results):
        years = Counter()
        hits = []
        by_source = {}
        for source, result in results.items():
            years.update(result["years"])
            hits.extend(result["hits"])
            by_source[source] = {k: v for k, v in result.items() if k not in ("years", "hits")}
        return {
            "query": asdict(self),
            "terms": terms(self.q, body=self.scope == "body"),
            "total": sum(years.values()),
            "sources": by_source,
            "years": dict(sorted(years.items())),
            "hits": self.ranked(hits)[self.offset : self.size],
        }
