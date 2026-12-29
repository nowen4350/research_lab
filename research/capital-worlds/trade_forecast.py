"""Replay the sealed FT900A forecasts or resolve January 2027 from the official final."""

import argparse
import io
import json
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from trade_forecast_data import (
    CLASSES,
    FUTURE,
    HERE,
    ROOT,
    STEEL,
    check,
    month,
    pretty,
    read_pdf,
    sha,
    tag,
)
from trade_forecast_lock import (
    SPLITS,
    predictions_bytes,
    public_check,
    verified,
)
from trade_forecast_model import METHODS, SIMPLE
from trade_forecast_score import aggregate, evaluate, rounded, score_one

RESULTS = HERE / "trade_forecast_results.json"
FINAL_URL = STEEL + f"steelf_{tag(FUTURE)}.pdf"
EASTERN = ZoneInfo("America/New_York")


def check_summary(summary, n, methods=METHODS):
    check(summary["origins"] == n > 0, "Origin count changed")
    metrics = summary["metrics"]
    check(set(metrics) == set(methods), "Incomplete score table")
    for result in metrics.values():
        check(result["n"] == n * 3, "Class count changed")
        check(result["width80_t"] >= result["width50_t"] >= 0, "Sharpness accounting")
        check(result["inside80"] >= result["inside50"], "Nested intervals")
        for level in ("50", "80"):
            check(
                sum(result[k + level] for k in ("inside", "below", "above")) == n * 3,
                "Coverage accounting",
            )
    baseline = min(SIMPLE, key=lambda m: metrics[m]["scaled_wis"])
    gain = 1 - metrics["pooled"]["scaled_wis"] / metrics[baseline]["scaled_wis"]
    check(baseline == summary["paired"]["best_baseline"], "Baseline changed")
    check(abs(gain - summary["paired"]["gain"]) < 1e-6, "Skill changed")
    check(sum(v["median6"]["n"] for v in summary["years"].values()) == 3 * n, "Year totals")
    check(sum(v["median6"]["n"] for v in summary["by_class"].values()) == 3 * n, "Product totals")
    down, offset = (summary["events"][name] for name in ("china_down", "offset"))
    check(0 <= offset["occurred"] <= down["occurred"] <= n, "Impossible offset count")
    check(down["n"] == offset["n"] == n, "Event totals")


def public_results():
    public_check()
    results = json.loads(RESULTS.read_bytes())
    check(set(results) == {"development", "primary"}, "Missing original comparison")
    for key, table in results.items():
        check_summary(table, len(SPLITS[key]))
    return results


def settlement(issued, outcome):
    """Same resolution function for the rehearsal and future live check."""
    row = score_one(issued, outcome)
    return rounded(
        {
            "reference_month": row["target"],
            "final_release": outcome.release.isoformat(),
            "china_tonnes": dict(zip(CLASSES, outcome.tonnes[:3], strict=True)),
            "other_origin_tonnes": dict(zip(CLASSES, outcome.tonnes[3:], strict=True)),
            "china_down": row["outcomes"][0],
            "offset": row["outcomes"][1],
            "brier_down_offset": row["brier"],
            "metrics": {method: aggregate(cells) for method, cells in row["losses"].items()},
        }
    )


def replay(root, rebuild):
    panel, predictions, _ = verified(root, rebuild)
    result = {}
    for key in ("development", "primary"):
        scores, result[key] = evaluate(panel, predictions[key], SPLITS[key])
        (root / "work" / f"{key}_scores.jsonl").write_bytes(predictions_bytes(scores))
    check(pretty(result) == RESULTS.read_bytes(), "Original scores changed")
    # Pass an actual past January through the future PDF path and score it again.
    t = 144  # January 2023
    actual, _ = read_pdf(t, root / "input" / f"steelf_{tag(t)}.pdf")
    row = predictions["primary"][SPLITS["primary"].index(t)]
    check(actual == panel[t], "Rehearsal input mismatch")
    check(settlement(row, actual)["metrics"]["median6"]["n"] == 3, "Rehearsal failed")
    print(f"Matched 190 final reports, 118 forecast origins, {len(METHODS)} methods, January lock.")
    print("Exact development and primary scores, 288 class-months. January 2023 rehearsal passed.")
    return panel, predictions


def write_once(path, data):
    if path.exists():
        check(path.read_bytes() == data, f"Refusing to replace {path.name}")
    else:
        with path.open("xb") as file:
            file.write(data)


def capture(root, pdf, observed_at, correction=False):
    issued = public_check()["january_2027"]
    report, _ = read_pdf(FUTURE, io.BytesIO(pdf))
    check(observed_at.tzinfo is not None, "Capture time requires a zone")
    local = observed_at.astimezone(EASTERN)
    check(
        (local.date(), local.hour, local.minute) >= (report.release, 8, 30),
        "Final release time has not arrived",
    )
    result = settlement(issued, report)
    digest = sha(pdf)
    location = root / "resolution"
    location.mkdir(parents=True, exist_ok=True)
    reference = location / "first.json"
    if reference.exists():
        first = json.loads(reference.read_bytes())["pdf_sha256"]
        check((first != digest) == correction, "Use --correction only for a changed final")
    else:
        check(not correction, "No original resolution")
    receipt = location / f"correction-{digest}.json" if correction else reference
    write_once(location / f"{digest}.pdf", pdf)
    if receipt.exists():
        saved = json.loads(receipt.read_bytes())
        check(saved["resolution"] == result and saved["pdf_sha256"] == digest, "Receipt mismatch")
        return saved
    record = {
        "expected_source": FINAL_URL,
        "captured_utc": observed_at.astimezone(UTC).isoformat(),
        "correction": correction,
        "pdf_sha256": digest,
        "forecast_sha256": public_check()["january_2027_sha256"],
        "resolution": result,
    }
    write_once(receipt, pretty(record))
    return record


def resolve(args):
    if args.fetch:
        check(datetime.now(EASTERN).date() >= month(FUTURE + 1), "Target month has not ended")
        with urllib.request.urlopen(FINAL_URL, timeout=60) as response:
            pdf = response.read()
    else:
        pdf = args.pdf.read_bytes()
    result = capture(args.root, pdf, datetime.now(UTC), args.correction)
    print(pretty(result).decode(), end="")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Private v1 folder")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="Check the public lock and published arithmetic only")
    replay_cmd = commands.add_parser("replay", help="Regenerate and compare private predictions")
    replay_cmd.add_argument("--rebuild", action="store_true", help="Read the pinned Census PDFs")
    live = commands.add_parser("resolve", help="Lock an official final PDF and score it")
    source = live.add_mutually_exclusive_group(required=True)
    source.add_argument("--pdf", type=Path, help="Saved January 2027 FT900A final PDF")
    source.add_argument("--fetch", action="store_true", help="Fetch January 2027 final from Census")
    live.add_argument("--correction", action="store_true", help="Record a distinct later release")
    args = parser.parse_args()
    if args.command == "check":
        public_results()
        print("Verified public digests, January 2027 call, 108 development and 180 primary cells.")
    elif args.command == "replay":
        public_results()
        replay(args.root, args.rebuild)
    else:
        resolve(args)


if __name__ == "__main__":
    main()
