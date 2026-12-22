import hashlib
import json

import duckdb
import hidden_inputs as model
import pytest


def test_locked_protocol_and_inventory():
    lock = json.loads(model.LOCK.read_text())
    for key, path in [("protocol", model.PROTOCOL), ("source", model.SOURCE)]:
        assert hashlib.sha256(path.read_bytes()).hexdigest() == lock[f"{key}_sha256"]


def test_fallback_and_pooling():
    train = {"p": "1111", "q": "2222"}
    test = {"r": "1111", "s": "3333"}
    observations = {"p": frozenset(["A"]), "q": frozenset(["B"])}
    vocab, p = model.predict(train, test, observations, 4)
    assert vocab == ["A", "B"]
    assert p["industry"]["1111"] == [1, 0]
    assert p["pooled"]["1111"] == [0.6, 0.4]
    assert p["pooled"]["3333"] == [0.5, 0.5]
    assert p["global"]["1111"] == [0.5, 0.5]
    assert model.predict(train, test, observations, 4)[1] == p
    assert model.digest(p) != model.digest({**p, "industry": p["global"]})


def test_no_evaluation_input_can_enter_fit():
    with pytest.raises(ValueError, match="training"):
        model.predict({"a": "1234"}, {"b": "1234"}, {"a": {"f"}, "b": {"h"}})
    with pytest.raises(ValueError, match="disjoint"):
        model.predict({"a": "1234"}, {"a": "1234"}, {"a": {"f"}})


def test_loss_unknown_and_abstention():
    vocab = list(range(6))
    rates = {"g": [0.2] * 6}
    losses, summary = model.evaluate(vocab, rates, {"p": "g"}, {"p": {0, 5, 7}})
    assert losses["p"] == pytest.approx(1.44)
    assert summary["hits"] == 1
    assert summary["recall_at_five"] == 0.333333
    assert summary["precision_at_half"] is None
    assert summary["abstentions"] == 1


def test_empty_test_rows_and_duplicates():
    train = {"a": "3341", "b": "3334"}
    observations = {"a": frozenset(["x"]), "b": frozenset(["y"])}
    test = {"r": "3341", "s": "3334", "z": "3334"}
    vocab, p = model.predict(train, test, observations, 2)
    out = model.score(
        test,
        observations,
        {"r": frozenset(["x"]), "s": frozenset(), "z": frozenset(["new"])},
        vocab,
        p,
    )
    assert out["secondary"]["electronics"]["n"] == 1
    assert out["secondary"]["nonduplicate"]["n"] == 2
    assert (out["empty"], out["unseen_links"]) == (1, 1)
    assert out["policies"]["industry"]["precision_at_half"] == 0.333333
    assert not out["supported"]


def test_flow_property_and_unit_group():
    with duckdb.connect() as db:
        db.execute("""
        attach ':memory:' as base;
        create table base.processes as select * from (values
            ('p','UNIT_PROCESS','31-33: Manufacturing/3341: Test'),
            ('q','UNIT_PROCESS','31-33: Manufacturing/3341: Test'),
            ('r','UNIT_PROCESS','31-33: Manufacturing/3341: Test')
        ) t(process_id,kind,category);
        create table base.units as select * from (values
            ('lb','mass'),('kg','mass'),('foot','length')) t(unit_id,group_id);
        create table base.flows as select * from (values
            ('f','PRODUCT_FLOW'),('a','PRODUCT_FLOW'),('b','ELEMENTARY_FLOW'),
            ('c','PRODUCT_FLOW')) t(flow_id,kind);
        create table base.exchanges as select * from (values
            ('p','a','lb','w',1,false,true,false),
            ('q','a','kg','w',1,false,true,false),
            ('r','c','kg','w',1,false,true,false),
            ('p','f','lb','w',10,true,false,false),
            ('p','f','kg','w',3,true,false,false),
            ('p','f','foot','l',1,true,false,false),
            ('p','b','lb','w',1,true,false,false),
            ('q','c','lb','w',1,true,false,false),
            ('p','c','lb','w',-1,true,false,false),
            ('p','c','lb','w',1,true,false,true)
        ) t(process_id,flow_id,unit_id,property_id,amount,is_input,is_reference,avoided);
        """)
        db.execute((model.HERE / "inputs.sql").read_text())
        assert model.read_links(db, ["a", "c"]) == {
            "a": {("f", "w", "mass"), ("f", "l", "length")},
            "c": set(),
        }
