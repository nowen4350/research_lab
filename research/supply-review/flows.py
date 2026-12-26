"""Physical imports. Reconcile the whole Census file before selecting the named forms."""

import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from ledger_inputs import HERE, file_digest, read, sources, verify

sys.path.insert(0, str(HERE.parent / "reallocation"))
from trade_tape import member, read_month  # noqa: E402


def form_codes():
    mapping = read(HERE / "forms.json")
    codes = {code: name for name, items in mapping.items() for code in items}
    if (
        len(codes) != sum(map(len, mapping.values()))
        or not codes
        or any(len(c) != 10 or not c.isdigit() for c in codes)
    ):
        raise ValueError("Check ten-digit identifiers, one material per form")
    return codes


def slice_trade(raw, cache, period, source=None):
    name = f"IMDB{period[2:]}.ZIP"
    source = source or sources()[name]
    verify(raw / name, source)
    recipe = [
        source["sha256"],
        period,
        file_digest(HERE / "forms.json"),
        file_digest(HERE.parent / "reallocation/trade_tape.py"),
        "flow-v1",
    ]
    key = hashlib.sha256(json.dumps(recipe).encode()).hexdigest()
    cache.mkdir(exist_ok=True, parents=True)
    target = cache / f"{period}-{key}.json"
    stamp = target.with_suffix(".sha256")
    if target.exists():
        if file_digest(target) != stamp.read_text().strip():
            raise ValueError("Changed trade projection")
        return read(target)
    tape = read_month(raw, period)
    with ZipFile(raw / name) as z:
        countries = {
            r[:4]: r[11:].strip().decode("ascii")
            for r in z.read(member(z, "COUNTRY.TXT")).splitlines()
        }
    lines = []
    for k, material in form_codes().items():
        code = k.encode()
        if code not in tape.legend:
            continue
        label, unit = tape.legend[code]
        for partner, (general, consumption, _, _) in sorted(tape.origin[code].items()):
            lines.append(
                [
                    period,
                    k,
                    material,
                    label.decode(),
                    unit.decode(),
                    partner.decode(),
                    countries[partner],
                    general,
                    consumption,
                ]
            )
    if not lines:
        raise ValueError("No supported forms")
    value = {"period": period, "rows": lines, "checks": tape.checks}
    with TemporaryDirectory(dir=cache) as td:
        tmp = Path(td) / "temp.json"
        tmp.write_text(json.dumps(value))
        tmp.rename(target)
        stamp.write_text(file_digest(target) + "\n")
    return value
