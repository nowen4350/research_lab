"""Replay the sealed FT900A forecasts or resolve January 2027 from the official final."""

import argparse
import io
import json
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from zipfile import BadZipFile
from zoneinfo import ZoneInfo

from pypdf import PdfReader
from pypdf.errors import PdfReadError
from trade_forecast_challenge import NEW, PERIODS, public_new, verify_new
from trade_forecast_data import (
    CLASSES,
    FUTURE,
    HERE,
    LAST,
    ROOT,
    STEEL,
    check,
    encode,
    month,
    norm,
    parse,
    pretty,
    read_pdf,
    sha,
    tag,
)
from trade_forecast_early import preliminary
from trade_forecast_forms import ALL, DIRECT, TEST, public_forms, verify_forms
from trade_forecast_forms_data import GOODS, detail, read_forms
from trade_forecast_forms_score import evaluate_products, score_products
from trade_forecast_lock import (
    SPLITS,
    predictions_bytes,
    public_check,
    verified,
)
from trade_forecast_model import METHODS, SIMPLE
from trade_forecast_score import (
    additional_results,
    aggregate,
    evaluate,
    gate,
    rounded,
    score_new,
    score_one,
    simultaneous,
)
from trade_forecast_vintage import RESULTS as VINTAGE_RESULTS
from trade_forecast_vintage import audit_cutoffs, verify_vintages

RESULTS = HERE / "trade_forecast_results.json"
CHALLENGE_RESULTS = HERE / "trade_forecast_challenge_results.json"
FORM_RESULTS = HERE / "trade_forecast_forms_results.json"
FINAL_URL = STEEL + f"steelf_{tag(FUTURE)}.pdf"
PRODUCT_URL = STEEL + f"steelf-excel_{tag(FUTURE)}.zip"
EASTERN = ZoneInfo("America/New_York")


def check_metrics(summary, n, methods):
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
    return metrics


def check_summary(summary, n, methods=METHODS):
    metrics = check_metrics(summary, n, methods)
    baseline = min(SIMPLE, key=lambda m: metrics[m]["scaled_wis"])
    gain = 1 - metrics["pooled"]["scaled_wis"] / metrics[baseline]["scaled_wis"]
    check(baseline == summary["paired"]["best_baseline"], "Baseline changed")
    check(abs(gain - summary["paired"]["gain"]) < 1e-6, "Skill changed")
    check(summary["gate"] == gate(metrics, summary["paired"]), "Decision changed")
    check(sum(v["median6"]["n"] for v in summary["years"].values()) == 3 * n, "Year totals")
    check(sum(v["median6"]["n"] for v in summary["by_class"].values()) == 3 * n, "Product totals")
    down, offset = (summary["events"][name] for name in ("china_down", "offset"))
    check(0 <= offset["occurred"] <= down["occurred"] <= n, "Impossible offset count")
    check(down["n"] == offset["n"] == n, "Event totals")


def check_products(summary, extra):
    lock = public_forms()
    metrics = check_metrics(summary, len(TEST), ALL)
    products = summary["products"]
    check(set(products) == set(GOODS), "Expected product scores")
    for name in ALL:
        rows = [p["metrics"][name] for p in products.values()]
        check(sum(v["n"] for v in rows) == lock["cells"], "Product cells")
        check(sum(v["inside80"] for v in rows) == metrics[name]["inside80"], "Product coverage")
        check(
            abs(sum(v["scaled_wis"] for v in rows) / 3 - metrics[name]["scaled_wis"]) < 1e-7,
            "Product loss",
        )
    best = min(DIRECT, key=lambda m: metrics[m]["scaled_wis"])
    for name in ("allocate_pooled", "allocate_smooth", "fast"):
        for label, baseline in (("vs_direct", "direct"), ("vs_best", best)):
            comparison = summary["comparisons"][name][label]
            gain = 1 - metrics[name]["scaled_wis"] / metrics[baseline]["scaled_wis"]
            check(
                comparison["best_baseline"] == baseline and abs(comparison["gain"] - gain) < 1e-6,
                "Product skill changed",
            )
    offsets = summary["match"]
    trial = summary["comparisons"]["allocate_pooled"]["vs_direct"]
    check(
        summary["transfer_pass"] == (trial["gain"] >= 0.05 and trial["gain_lo"] > 0),
        "Product decision changed",
    )
    check(offsets["origins"] == sum(map(len, PERIODS.values())), "Missing offset trials")
    expected = {k: extra[k]["events"]["offset"]["occurred"] for k in PERIODS}
    check(offsets["months_by_period"] == expected, "Wrong event population")
    for key in ("all", "excluding_used_rails"):
        result = offsets[key]
        check(result["months"] == sum(expected.values()) > 0, "Wrong number of offsets")
        prev = 0
        for level in ("same_group_type", "same_type", "national"):
            item = result[level]
            observed = item["matched_kg"] / result["gross_kg"]
            check(
                prev <= observed <= 1 and abs(observed - item["fraction"]) < 1e-8,
                "Matched offset accounting",
            )
            prev = observed


def public_results():
    supplement = public_new(public_check()["january_2027"])
    results = json.loads(RESULTS.read_bytes())
    check(set(results) == {"development", "primary"}, "Missing original comparison")
    for key, table in results.items():
        check_summary(table, len(SPLITS[key]))
    extra = json.loads(CHALLENGE_RESULTS.read_bytes())
    check_summary(extra["late"], len(SPLITS["challenge"]))
    for key, period in PERIODS.items():
        entry, n = extra[key], len(period)
        check_metrics({"origins": n, "metrics": entry["metrics"]}, n, NEW)
        reference = results["primary"] if key == "primary" else extra["late"]
        trial = entry["early_vs_smooth"]
        gain = (
            1
            - entry["metrics"]["early"]["scaled_wis"] / reference["metrics"]["smooth"]["scaled_wis"]
        )
        check(abs(gain - trial["gain"]) < 1e-6, "Early gain changed")
        check(
            entry["passes"] == (trial["gain"] >= 0.05 and trial["gain_lo"] > 0),
            "Early decision changed",
        )
        for name, event in reference["events"].items():
            check(
                all(entry["events"][name][k] == v for k, v in event.items()),
                "Original events changed",
            )
        counts = entry["by_availability"]
        timely = supplement["history"][key]["preliminary_used"]
        check(counts["timely"]["early"]["n"] == timely * 3, "Timeliness")
        check(counts["fallback"]["early"]["n"] == (n - timely) * 3, "Fallback")
        hits = entry["joint_coverage"]
        check(hits["joint"]["origins"] == n, "Joint count")
        check(
            hits["joint"]["all_three_inside"] >= hits["ranked"]["all_three_inside"],
            "Joint containment",
        )
        check(
            entry["same_class_offset_n"] <= entry["events"]["offset"]["occurred"],
            "Same-class offset",
        )
    check_products(json.loads(FORM_RESULTS.read_bytes()), extra)
    vintage = json.loads(VINTAGE_RESULTS.read_bytes())
    check(vintage["origins"] == sum(map(len, PERIODS.values())), "Vintage count")
    early = vintage["preliminary"]
    check(
        early["china_cells"] == 3 * early["paired_months"]
        and 0 <= early["unchanged"] <= early["china_cells"],
        "Preliminary revision count",
    )
    for key in PERIODS:
        agreement = early["adjusted_vs_raw"][key]
        check(
            agreement["timely_cells"] == 3 * supplement["history"][key]["preliminary_used"],
            "Missing preliminary comparisons",
        )
        check(
            0
            <= agreement["same_all_quantiles"]
            <= agreement["same_point"]
            <= agreement["timely_cells"],
            "Inconsistent early agreement",
        )
    for gap in (1, 12):
        for name, period in PERIODS.items():
            table = vintage[f"after_{gap}m"][name]
            n = sum(t + gap <= LAST for t in period)
            check(table["origins"] == n > 0, "Vintage denominator")
            for version in ("original", "later"):
                check(set(table[version]) == set(METHODS), "Missing vintage method")
                check(all(v["n"] == 3 * n for v in table[version].values()), "Vintage cells")
            if name == "primary":
                for method, values in table["original"].items():
                    primary = results["primary"]["metrics"][method]
                    check(all(primary[k] == v for k, v in values.items()), "Unpaired vintage audit")
    return results


def settlement(issued, outcome, extra=None):
    """Same resolution function for the rehearsal and future live check."""
    row = score_one(issued, outcome) if extra is None else score_new(issued, extra, outcome)
    return rounded(
        {
            "reference_month": row["target"],
            "final_release": outcome.release.isoformat(),
            "china_tonnes": dict(zip(CLASSES, outcome.tonnes[:3], strict=True)),
            "other_origin_tonnes": dict(zip(CLASSES, outcome.tonnes[3:], strict=True)),
            "china_down": row["outcomes"][0],
            "offset": row["outcomes"][1],
            "brier_down_offset": row["brier"],
            "metrics": {
                method: aggregate(cells)
                for method, cells in row["losses"].items()
                if method != "joint"
            },
            "joint_coverage": simultaneous([row]) if extra else None,
            "same_class_offset": row.get("same_class"),
        }
    )


def product_settlement(call, archive, report):
    table, count = detail(io.BytesIO(archive), report)
    score = score_products(call, table, report.t)
    return rounded(
        {
            "reference_month": score["target"],
            "final_release": report.release.isoformat(),
            "source_rows": count,
            "china_kg": score["china_kg"],
            "metrics": {m: aggregate(cells) for m, cells in score["losses"].items()},
        }
    )


def census_zero(text):
    """Use the report's explicit rounded zero notation. Missing cells still fail."""
    check(
        "(-) REPRESENTS ZERO OR LESS THAN ONE HALF OF MEASUREMENT SHOWN" in norm(text),
        "Unknown zero notation",
    )
    return "\n".join(
        " ".join("0" if word == "(-)" else word for word in line.split())
        if line.strip().startswith(("China ", "Total Census Basis "))
        else line
        for line in text.splitlines()
    )


def resolution_report(t, pdf):
    try:
        return read_pdf(t, io.BytesIO(pdf))[0]
    except ValueError as error:
        if str(error) not in ("Bad China row", "Bad Total Census Basis row"):
            raise
    # No selected historical row needed this fallback. A valid future zero must still score.
    pages = PdfReader(io.BytesIO(pdf)).pages
    check(len(pages) == 11, "Final supplement page count")
    texts = [pages[0].extract_text(), *(census_zero(pages[i].extract_text()) for i in range(5, 9))]
    return parse(t, texts)[0]


def replay(root, rebuild, cutoffs=False):
    panel, predictions, prospective = verified(root, rebuild)
    extension = verify_new(panel, predictions, prospective, root, rebuild)
    folder = root.parent / "forms"
    reports = preliminary(root.parent / "preliminary")
    final, early, _ = read_forms(panel, reports, folder)
    calls = verify_forms(
        final, early, predictions, extension, prospective, public_new(prospective)["january_2027"]
    )
    if cutoffs:
        n, m, k = audit_cutoffs(panel, predictions, reports, extension, final, early, calls)
        print(f"Removed unavailable inputs and matched {n} class, {m} early and {k} product calls.")
    work = folder / "work"
    work.mkdir(exist_ok=True)
    (work / "forms.jsonl").write_bytes(predictions_bytes(calls))
    form_scores, form_summary = evaluate_products(panel, final, calls)
    check(pretty(form_summary) == FORM_RESULTS.read_bytes(), "Product scores changed")
    (work / "scores.jsonl").write_bytes(predictions_bytes(form_scores))
    result = {}
    for key in ("development", "primary"):
        scores, result[key] = evaluate(panel, predictions[key], SPLITS[key])
        (root / "work" / f"{key}_scores.jsonl").write_bytes(predictions_bytes(scores))
    check(pretty(result) == RESULTS.read_bytes(), "Original scores changed")
    scores, late = evaluate(panel, predictions["challenge"], SPLITS["challenge"])
    (root / "work/challenge_scores.jsonl").write_bytes(predictions_bytes(scores))
    comparison = {"late": late}
    for key, period in PERIODS.items():
        scores = [
            score_new(issued, additional, panel[t])
            for issued, additional, t in zip(predictions[key], extension[key], period, strict=True)
        ]
        directory = root.parent / "preliminary/work"
        (directory / f"{key}_scores.jsonl").write_bytes(predictions_bytes(scores))
        comparison[key] = additional_results(scores)
    check(
        pretty(comparison) == CHALLENGE_RESULTS.read_bytes(), "Late or supplementary scores changed"
    )
    verify_vintages(panel, predictions, reports, extension, root, rebuild)
    # Pass an actual past January through the future PDF path and score it again.
    t = 144  # January 2023
    actual = resolution_report(t, (root / "input" / f"steelf_{tag(t)}.pdf").read_bytes())
    index = SPLITS["primary"].index(t)
    row = predictions["primary"][index]
    check(actual == panel[t], "Rehearsal input mismatch")
    rehearsal = settlement(row, actual, extension["primary"][index])
    check(len(rehearsal["metrics"]) == len(METHODS) + len(NEW), "Rehearsal failed")
    archive = (folder / "input" / f"steelf-excel_{tag(t)}.zip").read_bytes()
    product_check = product_settlement(calls[TEST.index(t)], archive, actual)
    check(product_check["china_kg"] == form_scores[TEST.index(t)]["china_kg"], "Rehearsal product")
    print("Matched 190 final and 181 preliminary reports, 94 final and 78 preliminary ZIPs.")
    print("Exact scores for 354 class-months, 82 supplementary origins and 174 product-months.")
    print("Verified 81 one-month and 70 year-later outcome comparisons.")
    print("Three January locks and the January 2023 PDF and ZIP rehearsal passed.")
    return panel, predictions


def write_once(path, data):
    if path.exists():
        check(path.read_bytes() == data, f"Refusing to replace {path.name}")
    else:
        with path.open("xb") as file:
            file.write(data)


def receipt(location, data, suffix, observed_at, correction, record):
    """The first capture is immutable. Corrections may change either side of a PDF/ZIP pair."""
    digest = sha(data)
    key = suffix + "_sha256"
    record = {**record, key: digest, "correction": correction}
    location.mkdir(parents=True, exist_ok=True)
    reference = location / "first.json"
    if reference.exists():
        first = json.loads(reference.read_bytes())
        changed = (first[key], first["pdf_sha256"]) != (digest, record["pdf_sha256"])
        check(changed == correction, "Use --correction only for a changed final")
    else:
        check(not correction, "No original resolution")
    identity = digest if suffix == "pdf" else sha(encode([record["pdf_sha256"], digest]))
    path = location / f"correction-{identity}.json" if correction else reference
    write_once(location / f"{digest}.{suffix}", data)
    if path.exists():
        saved = json.loads(path.read_bytes())
        check(saved == {**record, "captured_utc": saved["captured_utc"]}, "Receipt mismatch")
        return saved
    record["captured_utc"] = observed_at.astimezone(UTC).isoformat()
    write_once(path, pretty(record))
    return record


def pdf_result(pdf, observed_at):
    issued = public_check()["january_2027"]
    supplement = public_new(issued)
    report = resolution_report(FUTURE, pdf)
    check(observed_at.tzinfo is not None, "Capture time requires a zone")
    local = observed_at.astimezone(EASTERN)
    check(
        (local.date(), local.hour, local.minute) >= (report.release, 8, 30),
        "Final release time has not arrived",
    )
    result = settlement(issued, report, supplement["january_2027"])
    record = {
        "expected_source": FINAL_URL,
        "forecast_sha256": public_check()["january_2027_sha256"],
        "supplement_sha256": supplement["january_2027_sha256"],
        "resolution": result,
    }
    return report, record


def capture(root, pdf, observed_at, correction=False):
    _, record = pdf_result(pdf, observed_at)
    return receipt(root / "resolution", pdf, "pdf", observed_at, correction, record)


def capture_products(root, archive, observed_at, correction=False, pdf_sha256=None):
    location = root / "resolution"
    check(observed_at.tzinfo is not None, "Capture time requires a zone")
    if pdf_sha256 is not None:
        check(correction and valid_sha(pdf_sha256), "Expected a captured corrected PDF digest")
    path = location / (f"correction-{pdf_sha256}.json" if pdf_sha256 else "first.json")
    check(path.is_file(), "Resolve the January final PDF first")
    saved = json.loads(path.read_bytes())
    digest = saved["pdf_sha256"]
    check(valid_sha(digest) and (pdf_sha256 is None or digest == pdf_sha256), "Invalid PDF digest")
    pdf = (location / f"{digest}.pdf").read_bytes()
    check(sha(pdf) == digest, "Saved PDF changed")
    stamp = datetime.fromisoformat(saved["captured_utc"])
    check(stamp <= observed_at, "Product check precedes the PDF")
    report, original = pdf_result(pdf, stamp)
    check(
        saved
        == {
            **original,
            "pdf_sha256": digest,
            "captured_utc": saved["captured_utc"],
            "correction": pdf_sha256 is not None,
        },
        "PDF resolution changed",
    )
    lock = public_forms()
    record = {
        "expected_source": PRODUCT_URL,
        "pdf_sha256": digest,
        "forecast_sha256": lock["january_2027_sha256"],
        "resolution": product_settlement(lock["january_2027"], archive, report),
    }
    return receipt(location / "products", archive, "zip", observed_at, correction, record)


def valid_sha(value):
    return len(value) == 64 and all(char in "0123456789abcdef" for char in value)


def download(url):
    # The archive returned 403 to the default Python client on the January 2023 rehearsal.
    request = urllib.request.Request(
        url, headers={"User-Agent": "Research-Lab/1.0 (FT900A monthly forecast verification)"}
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise SystemExit(f"Pending. No final at {url}. Check the Census archive.") from error
        raise


def resolve(args):
    products = args.command == "resolve-products"
    if products:
        check(
            (args.root / "resolution" / "first.json").is_file(),
            "Resolve the January final PDF first",
        )
    if args.fetch:
        check(datetime.now(EASTERN).date() >= month(FUTURE + 1), "Target month has not ended")
        data = download(PRODUCT_URL if products else FINAL_URL)
    else:
        data = (args.zip if products else args.pdf).read_bytes()
    if products:
        result = capture_products(
            args.root, data, datetime.now(UTC), args.correction, args.pdf_sha256
        )
    else:
        result = capture(args.root, data, datetime.now(UTC), args.correction)
    print(pretty(result).decode(), end="")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Private v1 folder")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="Check the public lock and published arithmetic only")
    replay_cmd = commands.add_parser("replay", help="Regenerate and compare private predictions")
    replay_cmd.add_argument("--rebuild", action="store_true", help="Read the pinned Census PDFs")
    replay_cmd.add_argument(
        "--cutoffs", action="store_true", help="Refit each origin without future rows"
    )
    for name, extension in (("resolve", "pdf"), ("resolve-products", "zip")):
        label = extension.upper()
        live = commands.add_parser(name, help=f"Capture the official final {label} and score it")
        source = live.add_mutually_exclusive_group(required=True)
        source.add_argument("--" + extension, type=Path, help=f"Saved January 2027 final {label}")
        source.add_argument("--fetch", action="store_true", help="Fetch January 2027 from Census")
        live.add_argument("--correction", action="store_true", help="Save a distinct later release")
        if extension == "zip":
            live.add_argument("--pdf-sha256", help="Use a previously captured PDF correction")
    args = parser.parse_args()
    if args.command == "check":
        public_results()
        print("Verified 3 locks. 108 development, 180 primary, 66 late and 174 product cells.")
    elif args.command == "replay":
        public_results()
        replay(args.root, args.rebuild, args.cutoffs)
    else:
        try:
            resolve(args)
        except (OSError, ValueError, BadZipFile, PdfReadError) as error:
            parser.error(f"Unresolved. {error}")


if __name__ == "__main__":
    main()
