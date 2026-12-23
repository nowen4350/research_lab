import json

import pytest
from repeat_control import HERE, classify, contrast_se, passages, summarize

REVIEW = json.loads((HERE / "registry.json").read_text())


def study(number: str, arm: str) -> dict:
    return {
        "protocolSection": {
            "identificationModule": {"nctId": number},
            "armsInterventionsModule": {"armGroups": [{"label": "Control", "description": arm}]},
        }
    }


def test_reviewed_labels_and_counts():
    assert len(REVIEW["designs"]) == 9
    for design in REVIEW["designs"]:
        assert classify(design) == design["label"], design["id"]
        assert design["source"].startswith("https://") and design["locator"]
    reviewed = [key for group in REVIEW["flagged_review"].values() for key in group]
    assert sorted(reviewed) == REVIEW["screen"]["flagged_ids"]
    assert len(set(reviewed)) == REVIEW["screen"]["flagged"]


@pytest.mark.parametrize(
    "field",
    [
        "ai_group_first_unaided",
        "ai_group_second_with_ai",
        "no_ai_group_unaided_twice",
        "same_reader",
        "same_image",
    ],
)
@pytest.mark.parametrize("value", [False, None])
def test_missing_control_feature_is_never_a_match(field, value):
    design = next(x for x in REVIEW["designs"] if x["id"] == "NCT07946276")
    assert classify(design | {field: value}) == "no matching repeat control"


def test_allocation_stays_separate():
    design = next(x for x in REVIEW["designs"] if x["id"] == "NCT07946276")
    assert classify(design | {"groups_randomized": None}).endswith("not stated")
    assert classify(design | {"groups_randomized": False}).endswith("not randomized")


def test_screen_finds_a_repeat_and_deduplicates():
    repeat = study("NCT1", "Readers review the same image again without an AI report.")
    single = study("NCT2", "Readers interpret each image without AI.")
    other = study("NCT3", "Participants repeat the exercise without assistance.")
    assert passages(repeat)
    assert not passages(single)
    assert not passages(other)
    counts, flagged = summarize({"a": [repeat, single], "b": [repeat, other]})
    assert counts["queries"] == {"a": 2, "b": 2}
    assert counts["distinct"] == 3
    assert list(flagged) == ["NCT1"]


def test_five_controls_limit_precision():
    assert 1.96 * contrast_se(30, 5) == pytest.approx(0.947, abs=0.001)
    assert contrast_se(17, 18) < contrast_se(30, 5)
