from copy import deepcopy

import pytest
import trial_tables as tt

DATE = "2021-01-02"


def fixture(i):
    def cell(value):
        return dict(groupId="all", value=str(value))

    base = dict(
        groups=[dict(id="all", title="Total")],
        denoms=[dict(units="Participants", counts=[cell(i)])],
        measures=[
            dict(
                title=tt.SECTION,
                paramType="COUNT_OF_PARTICIPANTS",
                unitOfMeasure="Participants",
                classes=[
                    dict(
                        categories=[
                            dict(title="Male", measurements=[cell(i - 1)]),
                            dict(title="Female", measurements=[cell(1)]),
                        ]
                    )
                ],
            )
        ],
    )
    return {
        "protocolSection": {
            "identificationModule": {"nctId": f"NCT{i:08}"},
            "statusModule": {"lastUpdatePostDateStruct": {"date": DATE}},
        },
        "resultsSection": {"baselineCharacteristicsModule": base},
    }


def test_baseline_total_must_reconcile():
    assert tt.baseline(fixture(4), DATE).groups == {"female": 1, "male": 3}
    with pytest.raises(tt.Exclude, match="update_date_changed"):
        tt.baseline(fixture(4), "old")
    for field, value in [("groups", []), ("measures", []), ("denoms", [])]:
        altered = fixture(1)
        altered["resultsSection"]["baselineCharacteristicsModule"][field] = value
        with pytest.raises(tt.Exclude):
            tt.baseline(altered, DATE)
    data = fixture(5)
    base = data["resultsSection"]["baselineCharacteristicsModule"]
    for amount in [0, True, "5.0", "unknown", "0", "12"]:
        base["denoms"][0]["counts"][0]["value"] = amount
        with pytest.raises(tt.Exclude):
            tt.baseline(data, DATE)


def test_pairing_is_distinct_and_order_invariant_with_logged_exclusions():
    rows = [fixture(i) for i in range(1, 13)]
    dates = {tt.identity(s): DATE for s in rows}
    dates[tt.identity(rows[0])] = "old"
    version = {"dataTimestamp": DATE}

    def request(path, params=None):
        if path == "version":
            return version
        assert params["fields"] == tt.FIELDS and params["pageSize"] >= 12
        return dict(studies=rows, totalCount=len(rows))

    batch = tt.capture(dates, request)
    pairs, counts = tt.pairs(batch)
    assert len({c.source for pair in pairs for c in pair}) == 10
    assert (counts["unpaired"], counts["eligible"], counts["pairs"]) == (1, 11, 5)
    assert counts["excluded"] == {"update_date_changed": 1}
    assert tt.pairs(batch | {"studies": rows[::-1]})[0] == pairs
    duplicate = deepcopy(batch)
    duplicate["studies"][1] = duplicate["studies"][0]
    with pytest.raises(ValueError, match="duplicated"):
        tt.pairs(duplicate)
    with pytest.raises(ValueError, match="five pairs"):
        tt.pairs(batch | {"dates": dict.fromkeys(dates, "old")})


def test_capture_rejects_mixed_versions_and_truncation():
    responses = [
        {"dataTimestamp": "a"},
        dict(studies=[fixture(1)], totalCount=1),
        {"dataTimestamp": "b"},
    ]
    with pytest.raises(ValueError, match="changed"):
        tt.capture({"NCT00000001": DATE}, lambda *args: responses.pop(0))
    with pytest.raises(ValueError, match="No studies"):
        tt.capture({"NCT00000001": DATE}, lambda *args: {"totalCount": 0, "studies": []})


def test_decisions_require_identical_claims_code_counts_and_sources(tmp_path, monkeypatch):
    import gzip
    import json

    import cohort_challenge as ch

    rows = [fixture(i) for i in range(1, 11)]
    batch = dict(
        dates={tt.identity(s): DATE for s in rows},
        fields=tt.FIELDS,
        studies=rows,
        version={"dataTimestamp": DATE},
    )
    src = tmp_path / "baseline.json.gz"
    with gzip.open(src, "xt") as f:
        json.dump(batch, f)
    lock = ch.save(tmp_path)
    monkeypatch.setattr(ch, "LOCK", tmp_path / "commit.json")
    ch.LOCK.write_text(json.dumps(lock))
    pairs, items = ch.frozen(tmp_path)
    assert len(pairs) == 5 and len(items) == 120
    assert len({item["text"] for item in items}) == 120
    assert all(set(item["decisions"]) == set(ch.POLICIES) for item in items)
    with pytest.raises(FileExistsError):
        ch.save(tmp_path)
    path = tmp_path / "predictions.json"
    original = path.read_bytes()
    items[0]["text"] += " Changed."
    path.write_text(json.dumps(items))
    with pytest.raises(ValueError, match="decisions"):
        ch.frozen(tmp_path)
    path.write_bytes(original)
    ch.LOCK.write_text(json.dumps(lock | {"parser_sha256": "other"}))
    with pytest.raises(ValueError, match="digest"):
        ch.frozen(tmp_path)
    ch.LOCK.write_text(json.dumps(lock))
    batch["version"]["dataTimestamp"] = "changed"
    with gzip.open(src, "wt") as f:
        json.dump(batch, f)
    with pytest.raises(ValueError, match="digest"):
        ch.frozen(tmp_path)
