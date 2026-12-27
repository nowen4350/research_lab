import pytest

from research.leverage.helmand import compare, selection


def test_unambiguous_match_with_distinct_leads():
    a = "Respondents indicated that the motivating factors: one, two. Foreign forces."
    b = "Other context. The MOTIVATING factors one-two foreign forces!"
    check = compare(a, b)
    assert check["tokens"] == 6
    assert check["field_has_attribution"] and not check["joint_has_attribution"]
    with pytest.raises(ValueError):
        compare(a, b.replace("two", "three"))
    with pytest.raises(ValueError):
        compare(a, a)


@pytest.mark.parametrize(
    "line",
    [
        "motivating factors",
        "foreign forces",
        "motivating factors motivating factors foreign forces",
        "motivating factors foreign forces foreign forces",
    ],
)
def test_reject_ambiguous_page(line):
    with pytest.raises(ValueError):
        selection(line)
