"""Public commitments, checked without the numerical stack."""

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEAL = HERE / "bargaining-prediction.json"
RESULTS = HERE / "bargaining-results.json"
SCHEMES = ("sector", "industry", "refit")
LOCKED = (
    "tariff-game-protocol.md",
    "tariff-game-design.md",
    "target-prediction.json",
    "target-inputs.json",
    "target-calendar.json",
    "tariff_inputs.py",
    "tariff_rank.py",
    "tariff_score.py",
    "tariff_game_inputs.py",
    "tariff_game_model.py",
    "tariff_game_fit.py",
    "tariff_game_lock.py",
    "tariff_game_predict.py",
)


def hashes():
    return {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in LOCKED}


def digest(data):
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def receipt(bundle):
    return {
        "files": hashes(),
        "inputs_sha256": digest([bundle["rows"], bundle["labels"]]),
        "sha256": digest(bundle["predictions"]),
        "indices_sha256": digest(bundle["indices"]),
        "costs_sha256": digest(bundle["costs"]),
        "diagnostics": bundle["diagnostics"],
    }


def check(bundle):
    if receipt(bundle) != json.loads(SEAL.read_text()):
        raise ValueError("Different inputs, code or predictions")


def private(directory):
    path = directory.resolve()
    if not path.is_relative_to((HERE.parents[1] / ".local").resolve()):
        raise ValueError("Keep row data in this checkout's .local")
    return path / "predictions.json.gz"
