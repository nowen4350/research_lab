"""Check one controlled claim against reviewed aggregate counts, never participant records."""

import json
import re
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
ID = r"(?:PMID [1-9][0-9]{0,8}|NCT[0-9]{8})"
NUMBER = r"(?:0|[1-9][0-9]{0,8})"
SCOPE = r"(?:analysis|baseline|postoperative|surveillance)"
WHERE = rf"(?:in the {SCOPE} cohort|at baseline)"
COUNT = (
    rf"(?P<id>{ID}) (?:reports?|reported|lists?|listed) (?:exactly )?"
    rf"(?P<n>{NUMBER}) (?:of|out of) (?P<d>{NUMBER}) "
    r"(?:participants?|person|people|patients?) in the (?P<group>[a-z]+(?: [a-z]+){0,3}) category"
)
REPORT = [
    re.compile(rf"(?P<where>{WHERE}), {COUNT}\.", re.I | re.ASCII),
    re.compile(rf"{COUNT} (?P<where>{WHERE})\.", re.I | re.ASCII),
]
BASIS = r"by (?:primary site|recorded sex) alone"
MODAL = (
    r"(?P<verb>could not|cannot|can|could|might|may|must|must not|have to|do not|did not) "
    r"share|shared|share"
)
SHARE = (
    rf"(?P<action>{MODAL}) (?:(?P<quantity>exactly|at least|at most) )?"
    rf"(?P<k>{NUMBER}) (?:participants?|person|people|patients?)"
)
PAIR = re.compile(
    rf"(?:(?P<prefix>{BASIS}), )?the (?P<scope>{SCOPE}) cohorts (?:in|from) "
    rf"(?P<a>{ID}) and (?P<b>{ID}) {SHARE}(?: (?P<suffix>{BASIS}))?\.",
    re.I | re.ASCII,
)
WITHIN = re.compile(
    rf"(?P<coverage>assuming full coverage )?within (?P<id>{ID}), "
    rf"the postoperative and surveillance cohorts {SHARE}\.",
    re.I | re.ASCII,
)


@dataclass(frozen=True)
class Table:
    source: str
    scope: str
    axis: str
    total: int
    groups: dict[str, int]
    locator: str
    url: str
    inferred: tuple[str, ...] = ()

    def __post_init__(self):
        if (
            not re.fullmatch(ID, self.source)
            or not re.fullmatch(SCOPE, self.scope)
            or not self.axis
            or not self.locator
            or not self.url
            or type(self.total) is not int
            or self.total < 1
            or not self.groups
            or not set(self.inferred) <= self.groups.keys()
            or any(type(v) is not int or v < 0 for v in self.groups.values())
            or sum(self.groups.values()) != self.total
        ):
            raise ValueError("Expected a named source with one complete partition")

    def citation(self):
        return dict(source=self.source, scope=self.scope, locator=self.locator, url=self.url)


def catalog(tables):
    result = {(t.source, t.scope): t for t in tables}
    if not result or len(result) != len(tables):
        raise ValueError("Empty catalog or repeated cohort")
    return result


def reviewed():
    path = HERE.parent / "early-warning/cohorts.json"
    rows = json.loads(path.read_bytes())
    return catalog([Table(**(r | {"inferred": tuple(r.get("inferred", ()))})) for r in rows])


def answer(kind, truth, reason, rows=(), **extra):
    verdict = "abstain" if truth is None else "supported" if truth else "contradicted"
    return dict(
        verdict=verdict, kind=kind, reason=reason, sources=[r.citation() for r in rows], **extra
    )


def quantify(verb, quantity, k, low, high):
    """Evaluate existential and universal statements over a nonempty integer interval."""
    if not 0 <= low <= high:
        raise ValueError("Inconsistent premises")
    if quantity == "at least":
        possible, necessary = high >= k, low >= k
    elif quantity == "at most":
        possible, necessary = low <= k, high <= k
    elif quantity in (None, "exactly"):
        possible, necessary = low <= k <= high, low == high == k
    else:
        raise ValueError("Unknown quantity")
    if verb in {"could", "can", "may", "might"}:
        return possible
    if verb in {"could not", "cannot", "must not"}:
        return not possible
    if verb in {"must", "have to"}:
        return necessary
    # Raw assertions and denials ask about what actually happened.
    return None


def bounded(match, rows, low, high, premise):
    result = quantify(match["verb"], match["quantity"], int(match["k"]), low, high)
    if result is None:
        return answer("observed", None, "The counts do not document a participant linkage.", rows)
    return answer("conditional", result, premise, rows, compatible=[low, high])


def check_cohort(text, tables=None, *, totals_only=False):
    """A full sentence must match. The author of a claim cannot supply its own evidence."""
    text = " ".join(text.split()).lower()
    if len(text) > 500 or not text.isascii():
        return answer("unparsed", None, "Use one supported sentence.")
    if text.startswith(("assume ", "suppose ")):
        return answer("assumption", None, "An assumption is not a source.")
    if tables is None:
        tables = reviewed()
    for pattern in REPORT:
        if match := pattern.fullmatch(text):
            where = match["where"]
            scope = "baseline" if where == "at baseline" else where.split()[2]
            table = tables.get((match["id"].upper(), scope))
            label = match["group"]
            if table is None or label not in table.groups:
                return answer(
                    "reported", None, "No reviewed count for this source, scope and label."
                )
            if label in table.inferred:
                return answer(
                    "reported",
                    None,
                    "The catalog inferred this category count from other information.",
                    [table],
                )
            n, d = table.groups[label], table.total
            return answer(
                "reported",
                (n, d) == (int(match["n"]), int(match["d"])),
                f"The reviewed {label} count is {n} of {d}.",
                [table],
            )
    if match := PAIR.fullmatch(text):
        scope = match["scope"]
        a, b = [tables.get((match[key].upper(), scope)) for key in ("a", "b")]
        if a is None or b is None or a.source == b.source:
            return answer("unresolved", None, "Need two distinct sources at the stated scope.")
        if match["verb"] in {None, "do not", "did not"}:
            return answer(
                "observed", None, "Source counts cannot establish actual sharing.", [a, b]
            )
        bases = [match[k] for k in ("prefix", "suffix") if match[k]]
        if (
            bases != [f"by {a.axis} alone"]
            or a.axis != b.axis
            or a.groups.keys() != b.groups.keys()
        ):
            return answer("unresolved", None, "Need one explicit basis and matching categories.")
        if totals_only:
            high = min(a.total, b.total)
            premise = "Comparison rule using only the two cohort sizes."
        else:
            high = sum(min(a.groups[label], b.groups[label]) for label in a.groups)
            premise = (
                f"Assumes one consistent {a.axis} category per person, counted once per "
                "cohort. No identity links or other constraints."
            )
        return bounded(match, [a, b], 0, high, premise)
    if match := WITHIN.fullmatch(text):
        source = match["id"].upper()
        # Containment is a reviewed premise specific to this paper.
        if source == "PMID 43053293" and all(
            (source, k) in tables for k in ("analysis", "postoperative", "surveillance")
        ):
            parent, early, late = [
                tables[source, k] for k in ("analysis", "postoperative", "surveillance")
            ]
            if max(early.total, late.total) > parent.total:
                return answer("unresolved", None, "A subset exceeds the parent cohort.")
            low = max(0, early.total + late.total - parent.total)
            high = min(early.total, late.total)
            premise = "Both windows count distinct people from the same analysis cohort."
            if match["coverage"]:
                if early.total + late.total < parent.total:
                    return answer(
                        "unresolved", None, "Full coverage is incompatible with the totals."
                    )
                high = low
                premise += " Assumes their union covers that cohort."
            return bounded(match, [parent, early, late], low, high, premise)
    return answer("unparsed", None, "Unsupported wording or incomplete source information.")
