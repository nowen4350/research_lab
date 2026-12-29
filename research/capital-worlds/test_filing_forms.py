"""Offline tests of posting selection, choice interpretation and archive structure."""

import hashlib
import tarfile
from dataclasses import replace
from datetime import date
from types import SimpleNamespace

import pytest
from filing_download import pack, private, public_id, select
from filing_forms import CODE, DOMESTIC, FOREIGN, answer, decode_archive
from filing_inputs import HERE
from filing_posts import Post, histories
from filing_publication import entries, scope

C = "1234567890"
DOC = Post(13, "test only", C, date(2018, 8, 4), "Denied")
MENU = [SimpleNamespace(code=C)]


def test_sampling_ignores_grants_and_excludes_pilot():
    posts = [replace(DOC, doc=i, name=str(i)) for i in range(1, 810)]
    sample = histories(posts, MENU, 1)
    example = public_id(1, DOC)
    assert example == "USTR-2018-0025-0013"
    ids = [row.post.doc for row in select(1, sample, example)]
    assert len(ids) == len(set(ids)) == 737 and 13 not in ids
    flip = histories([replace(r, status="Granted") for r in posts], MENU, 1)
    assert ids == [row.post.doc for row in select(1, flip[::-1], example)]
    assert len(select(2, sample, public_id(2, DOC))) == 808


def test_native_answer_and_refusal_to_guess():
    def field(raw):
        return {"/V": raw, "/FT": "/Ch", "/Opt": [["Y", "YES"], ["N", "NO"]]}

    data = {DOMESTIC: field("N"), FOREIGN: field("NO"), CODE: {"/V": "1234.56.7890"}}
    claim = answer(DOC, data)
    assert claim.status == "linked" and claim.outcome("neither") == 1
    data[FOREIGN] = field("YES")
    claim = answer(DOC, data)
    assert claim.outcome("neither") == 0 and claim.outcome("domestic") == 1
    data[CODE]["/V"] = "1234.56.7890 / 2345.67.8900"
    assert answer(DOC, data).status == "code"
    data[DOMESTIC] = field("maybe")
    assert answer(DOC, data).status == "incomplete"
    with pytest.raises(ValueError):
        answer(DOC, data).outcome("neither")
    data[DOMESTIC] = field("N")
    data[FOREIGN + "/2"] = {}
    data[FOREIGN + ".2"] = {}
    assert answer(DOC, data).status == "multiple"


def test_deterministic_pack_and_checked_input(tmp_path):
    # No PDF parser is needed to reject a corrupted file.
    ids = public_id(1, DOC)
    pdf = b"%PDF synthetically corrupted"
    (tmp_path / (ids + ".pdf")).write_bytes(pdf)
    rec = [{"id": ids, "status": "pdf", "bytes": len(pdf), "sha256": "0" * 64}]
    bundles = [tmp_path / f"{i}.tar.xz" for i in range(2)]
    for file in bundles:
        pack(tmp_path, rec, file)
    assert (
        hashlib.sha256(bundles[0].read_bytes()).digest()
        == hashlib.sha256(bundles[1].read_bytes()).digest()
    )
    sample = histories([DOC], MENU, 1)
    with tarfile.open(bundles[0], "r|xz") as handle, pytest.raises(ValueError, match="Altered"):
        decode_archive(handle, 1, sample)
    with tarfile.open(bundles[0], "r|xz") as handle, pytest.raises(ValueError, match="selection"):
        decode_archive(handle, 2, sample)
    with pytest.raises(ValueError):
        private(HERE / "output")
    assert private(HERE.parents[1] / ".local/filing-signals/v1/inputs").name == "inputs"


def test_federal_register_whole_line_and_scope():
    line = "after exclusion (92): (93) 1234.56.7890. B. Effective"
    assert entries("1i", line) == [(True, (C,))]
    with pytest.raises(ValueError, match="scope"):
        entries("1i", line.replace("(93) ", "(93) Parts in "))
    narrow = "after exclusion (111): 112. Parts in 1234.56.7890. B. Effective"
    partial = entries("2d", narrow)
    winner = replace(DOC, doc=14, status="Granted", name="second")
    rows = histories([DOC, winner], MENU, 1)
    summary = scope(rows, MENU, partial)
    assert summary["denied"] == {"n": 1, "other": 1, "any": 1, "full": 0}
    blanket = scope(rows, MENU, entries("1i", line))
    assert blanket["no_grant_pairs"]["full"] == 1
    rows = histories([DOC, replace(winner, name=DOC.name)], MENU, 1)
    assert scope(rows, MENU, partial)["denied"]["other"] == 0


def test_new_conditional_weights_normalize():
    import math
    from itertools import combinations

    from filing_replication import assignment

    for size in range(1, 9):
        for winners in range(size + 1):
            for claims in range(size + 1):
                cases = combinations(range(size), claims)
                total = sum(
                    math.exp(assignment(size, winners, claims, sum(i < winners for i in a)))
                    for a in cases
                )
                assert total == pytest.approx(1.0)
    assert math.exp(assignment(2, 1, 1, 1)) == pytest.approx(0.75)
    assert math.exp(assignment(2, 1, 1, 0)) == pytest.approx(0.25)


def test_new_application_frames_preserve_priors_and_ties():
    from filing_replication import frame

    rows = histories(
        [
            replace(DOC, doc=j + 1, name=str(j // 7), status="Granted" if j % 2 else "Denied")
            for j in range(70)
        ],
        MENU,
        1,
    )
    frame2 = frame(2, rows, "unused")
    assert len(frame2.code) == 1 and len(frame2.same) == 10
    assert all(not r.initial for r in frame2.union)
    assert len(frame2.union) == 60
    for left, right in frame2.same:
        assert len(left) == len(right) == 3
        assert all(r.post.label == 0 for r in left) and all(r.post.label == 1 for r in right)


def test_remainder_and_content_history_are_predictable():
    from filing_forms import Response
    from filing_pool import earlier_answers, remainder
    from filing_posts import DOCKET

    m = [SimpleNamespace(code=c) for c in (C, "1234567891", "1234567892", "1234567893")]
    rows = histories(
        [
            Post(13, "a", C, date(2018, 7, 12), "Granted"),
            Post(14, "b", "1234567891", date(2018, 7, 13), "Denied"),
            Post(16, "a", "1234567891", date(2018, 7, 13), "Denied"),
            Post(17, "c", "1234567892", date(2018, 7, 15), "Granted"),
            Post(18, "c", "1234567893", date(2018, 7, 16), "Granted"),
        ],
        m,
        1,
    )
    held = remainder(rows, rows[:2], rows[3:4], DOCKET[1] + "-0018")
    assert [r.post.doc for r in held] == [16] and held[0].post.status is None
    answers = [Response(13, "linked", 1, 1), Response(14, "linked", 1, 1)]
    result = earlier_answers(rows[:2], answers, held, 0.5)
    assert result["name"] == ([1], [0.75])
    assert result["code"] == ([0], [0.5])
    with pytest.raises(ValueError):
        earlier_answers(rows[:2], answers[::-1], held, 0.5)


def test_choice_appearance_supports_literal_labels_only(monkeypatch):
    import filing_integrity as appearance
    from filing_forms import Response

    displayed = appearance.displayed
    assert displayed([(["No"], b"Tj")]) == 1
    assert displayed([([["Y", 0.1, "ES"]], b"TJ")]) == 0
    assert displayed([([b"NO"], b"'"), (["yes"], b"Tj")]) is None
    assert displayed([]) is None
    answer = Response(2, "linked", 1, 0)
    monkeypatch.setattr(appearance, "check_pdf", lambda data: (["no", "no"], [1, 0]))
    assert appearance.classify(answer, b"") == ("no", "agree", 2, 0)
    monkeypatch.setattr(appearance, "check_pdf", lambda data: (["no", "empty"], [0, None]))
    assert appearance.classify(answer, b"") == ("mixed", "conflict", 1, 1)
    monkeypatch.setattr(appearance, "check_pdf", lambda data: (["empty", "empty"], [1, None]))
    assert appearance.classify(answer, b"") == ("empty", "unknown", 1, 0)


def test_direct_index_reading_catches_row_errors(monkeypatch, tmp_path):
    from datetime import timedelta
    from zipfile import ZipFile

    import filing_integrity as integrity

    path = tmp_path / "input.xlsx"
    strings = ["REQUEST", "USTR-2018-0025-0212", "Applicant", "Granted"]
    shared = "<sst>" + "".join(f"<si><t>{s}</t></si>" for s in strings) + "</sst>"
    values = (0, 1, 2, 1234567890, 43012, 43040, 43045, 3)
    cells = "".join(
        f'<c r="{k}14"' + (' t="s"' if k in "ABCH" else "") + f"><v>{v}</v></c>"
        for k, v in zip("ABCDEFGH", values, strict=True)
    )
    with ZipFile(path, "w") as archive:
        archive.writestr("xl/sharedStrings.xml", shared)
        archive.writestr(
            "xl/worksheets/sheet1.xml",
            f'<worksheet><sheetData><row r="14">{cells}</row></sheetData></worksheet>',
        )
    monkeypatch.setattr(integrity, "checked", lambda *args: path)
    post = Post(212, "applicant", C, date(1899, 12, 30) + timedelta(days=43012), "Granted")
    assert integrity.index_xml(tmp_path, 1, [post]) == 1
    with pytest.raises(ValueError):
        integrity.index_xml(tmp_path, 1, [replace(post, status="Denied")])
