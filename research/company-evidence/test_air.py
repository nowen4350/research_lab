from air import fit, profiles, summarize


def test_links_and_positive_only():
    def row(site, parent, frs, air):
        r = [""] * 53
        r[0], r[1], r[2], r[16], r[29], r[38], r[52] = "2024", site, frs, parent, "331110", "X", air
        return r

    data, n = profiles(
        [
            row("a", "A INC", "1", "0"),
            row("b", "A Inc.", "2", "2"),
            row("c", "NA", "2", "3"),
            row("d", "NA", "3", "NA"),
        ]
    )
    assert n == 4
    assert [r[0] for r in data] == ["a", "a", "a", "d"]
    assert [r[1] for r in data] == [(), ("X",), ("X",), ()]


def test_unseen_and_identity():
    predict = fit([("a", ("x",), "A"), ("b", ("y",), "B")])
    assert predict(("z",)) == ("A", "A", "A")
    assert predict(("y",)) == ("A", "A", "B")


def test_conflicting_labels():
    result = summarize([(y, ("x",), True, ("A",) * 4, y) for y in "AAB"])
    assert result["ambiguous"] == 3
    assert result["ceiling"] == 2
    assert result["balanced"] == [0.5] * 4
