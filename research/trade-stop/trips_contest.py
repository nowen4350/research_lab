"""Reuse the checked quotient program on the public examples for yukicoder 3397."""

import html
import os
import random
import re
import subprocess
from pathlib import Path

import trips


def samples(page):
    blocks = [
        html.unescape(re.sub("<[^>]+>", "", s)).strip()
        for s in re.findall(r"<pre\b[^>]*>(.*?)</pre>", page, re.S)
    ]
    if len(blocks) != 7:
        raise ValueError("expected input format and three example pairs")
    for i in (1, 3, 5):
        count, *lines = blocks[i].splitlines()
        if not lines or len(lines) != int(count):
            raise ValueError("incomplete example")
        for line, value in zip(lines, blocks[i + 1].splitlines(), strict=True):
            yield tuple(map(int, line.split())), int(value)


def generated():
    """The offset and slope may also exceed the modulus in the Lean interface."""
    rng = random.Random(11107)
    for _ in range(4096):
        n, m = rng.randint(1, 256), rng.randint(1, 256)
        a, b = rng.randint(-500, 500), rng.randint(-500, 500)
        c, d = rng.randrange(4 * m), rng.randrange(4 * m)
        row = (n, m, a, b, c, d)
        yield row, max(evaluate(row, i) for i in range(n))


def evaluate(row, i):
    _, m, a, b, c, d = row
    return i * a + b * ((c * i + d) // m)


def validate(cases, output):
    count = 0
    for (row, target), line in zip(cases, output.splitlines(), strict=True):
        index, value = map(int, line.split())
        if not (0 <= index < row[0] and evaluate(row, index) == value == target):
            raise ValueError(f"mismatch on {row} at {index}")
        count += 1
    if count == 0:
        raise ValueError("no examples")
    return count


def contest(raw: Path, obj: Path, work: Path):
    examples = list(samples((raw / "task.html").read_text()))
    checks = list(generated())
    cases = examples + checks
    env = dict(os.environ, LEAN_PATH=str(obj.resolve()))
    (obj / "Studies").mkdir(exist_ok=True)
    subprocess.run(
        ["lean", "-o", obj / "Studies" / "TripContest.olean", "Studies/TripContest.lean"],
        check=True,
        cwd=trips.ROOT / "proofs",
        env=env,
    )
    driver = work / "Transfer.lean"
    driver.write_bytes((trips.HERE / "trips_contest.lean.in").read_bytes())
    inputs = work / "samples.txt"
    inputs.write_bytes(trips.encode(r for r, _ in cases))
    answers = subprocess.check_output(
        ["lean", "--run", driver, inputs], env=env, cwd=trips.ROOT / "proofs"
    )
    total = validate(cases, answers.decode())
    return dict(
        examples=len(examples),
        billion=sum(r[0] == 10**9 for r, _ in examples),
        extra=len(checks),
        total=total,
        inputs=trips.digest(inputs.read_bytes()),
        outputs=trips.digest(answers),
    )
