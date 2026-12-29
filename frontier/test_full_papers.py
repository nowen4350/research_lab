"""Editorial prominence stays separate from evidence and distinct reuse counts."""

from argparse import Namespace

import pytest
from knowledge import Knowledge, report

ARTICLE = "research/stock/z.md"
RELEASE = "releases/stock-v1.json"


def graph():
    db = Knowledge()
    db.node(ARTICLE, "paper", title="Stock check", sha256="f" * 64)
    db.anchors[ARTICLE] = {"review"}
    db.node("research/stock/a.md", "paper", title="Stock note")
    db.node(RELEASE, "release")
    db.node("claim:headline", "claim", status="conditional")
    db.node("model:flow", "model")
    db.node("source", "evidence")
    db.link(ARTICLE, "reports", "claim:headline", ARTICLE, "result", "reviewer")
    db.link(ARTICLE, "uses", RELEASE, ARTICLE, "lock", "reviewer")
    db.link(ARTICLE, "uses", "source", ARTICLE)
    db.link("claim:headline", "uses", "model:flow", ARTICLE)
    db.link("model:flow", "uses", "source", ARTICLE)
    db.link("research/stock/a.md", "uses", "source", ARTICLE)
    db.link(ARTICLE, "context", "research/stock/a.md", ARTICLE)
    return db


def entry(**updates):
    meta = dict(
        version="1", sha256="f" * 64, review="review", claim="claim:headline", release=RELEASE
    )
    return {ARTICLE: {**meta, **updates}}


def test_prominence_without_extra_dependencies(capsys):
    db = graph()
    before = db.rank(), db.affected(["source"]), db.nodes["claim:headline"].copy()
    db.register_papers(entry())
    db.validate()
    assert before == (db.rank(), db.affected(["source"]), db.nodes["claim:headline"])
    assert (2, 1, "source") in db.rank()
    assert (3, 1, "source") in db.rank(priority=True)
    assert (2, 1, "model:flow") in db.rank(priority=True)
    assert not any(k == ARTICLE for _, _, k in db.rank(priority=True))
    report(db, Namespace(action="find", id="stock", limit=1))
    assert capsys.readouterr().out.startswith(ARTICLE)
    report(db, Namespace(action="priority", kind="evidence", limit=1))
    assert capsys.readouterr().out.startswith("3 review points")


@pytest.mark.parametrize(
    "update",
    [
        {"sha256": "0" * 64},
        {"claim": "claim:other"},
        {"release": "other"},
        {"review": "missing"},
        {"version": ""},
    ],
)
def test_stale_or_unreviewed_entry_fails(update):
    with pytest.raises(ValueError):
        graph().register_papers(entry(**update))


def test_withdrawn_result_and_citation_only_cannot_promote():
    db = graph()
    db.nodes["claim:headline"]["status"] = "withdrawn"
    with pytest.raises(ValueError):
        db.register_papers(entry())
    db = graph()
    db.node("claim:other", "claim", status="conditional")
    db.link(ARTICLE, "references", "claim:other", ARTICLE)
    with pytest.raises(ValueError):
        db.register_papers(entry(claim="claim:other"))
