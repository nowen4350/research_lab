"""Fast aggregate checks or an offline replay from pinned originals."""

import argparse
import json
import math
import re
from pathlib import Path

from filing_forms import form_pins, source
from filing_inputs import HERE, LOCAL, inventory, sha
from filing_lock import check_recipe, digest, dump, run, scalar
from filing_pool import LOCK as POOL
from filing_pool import recipe
from filing_publication import notice_pins
from filing_repeat_score import replica_pins, sources
from filing_replication import LOCK as REPEAT
from filing_replication import ODDS
from filing_vintages import vintage_pins

RESULTS = ("forecast", "challenges", "answers", "repetition", "pooling")


def pins():
    index = {**inventory(), **notice_pins(), **form_pins(), **replica_pins(), **vintage_pins()}
    last = json.loads((HERE / "filing-remainder.json").read_text())
    if last["name"] != "remainder.tar.xz" or last["documents"] != 886:
        raise ValueError("Wrong final archive")
    index[str(LOCAL / last["name"])] = last["sha256"]
    if len(index) != 44 or any(not re.fullmatch(r"[a-f0-9]{64}", key) for key in index.values()):
        raise ValueError("Incomplete release")
    return index


def verify_inputs(root):
    # Verify contextual originals too, including rules read in the source audit.
    for relative, expected in pins().items():
        if sha(root / relative) != expected:
            raise ValueError(f"Input changed: {relative}")


def normalized(obj):
    if isinstance(obj, dict):
        return {k: normalized(v) for k, v in sorted(obj.items())}
    if isinstance(obj, (list, tuple)):
        return [normalized(v) for v in obj]
    if isinstance(obj, float):
        if not math.isfinite(obj):
            raise ValueError("Nonfinite output")
        return float(f"{obj:.10g}")
    if obj is None or isinstance(obj, (int, str)):
        return obj
    return normalized(scalar(obj))


def compact(obj, level=0):
    """Keep short aggregate vectors together for review."""
    inline = json.dumps(obj, allow_nan=False)
    if not isinstance(obj, dict) or 2 * level + len(inline) <= 105:
        return inline
    prefix = "  " * level
    inner = ",\n".join(
        prefix + "  " + json.dumps(k) + ": " + compact(v, level + 1) for k, v in obj.items()
    )
    return "{\n" + inner + "\n" + prefix + "}"


def validate(result):
    """Light checks. An exact replay additionally re-fits every model."""
    core = result["forecast"]
    if tuple(core["fields"]) != ("log_loss", "brier", "predicted_rate", "auc"):
        raise ValueError("Score labels changed")
    for name, total, eligible, matched, first in [
        ("development", 10814, 1665, 10715, 2869),
        ("held", 2869, 413, 2772, 737),
    ]:
        audit = core["audit"][name]
        tables = core[name]
        if (
            sum(audit["all"].values()) != total
            or audit["eligible_10"] != eligible
            or sum(audit["outside"].values()) != total - matched
            or tables["docs"]["n"] != matched
            or tables["grant"]["n"] != first
            or tables["file"]["n"] != eligible
            or tables["file"]["yes"] != audit["filed_10"]
            or audit["all"]["Granted"] - audit["outside"]["Granted"] != tables["docs"]["yes"]
            or tables["early"]["yes"] > tables["file"]["yes"]
            or tables["any"]["yes"] > tables["file"]["yes"]
        ):
            raise ValueError("Scope mismatch")
        for table in tables.values():
            if not table["values"] or not 0 < table["yes"] < table["n"]:
                raise ValueError("Missing comparison")
            for error, brier, mean, auc in table["values"].values():
                if not (error >= 0 and all(0 <= v <= 1 for v in (brier, mean, auc))):
                    raise ValueError("Invalid forecast metrics")
    if max(core["fitting"]["equilibrium"].values()) >= 1e-12:
        raise ValueError("Check equilibrium")
    comparisons = core["comparisons"]
    for task in ("file", "grant"):
        metrics = core["held"][task]["values"]
        entry = comparisons[task]
        for key in ("primary", "rival"):
            comp = entry[key]
            a, b = comp["models"]
            if abs(metrics[b][0] - metrics[a][0] - comp["gain"]) > 1e-8:
                raise ValueError("Reversed or inconsistent comparison")
        useful = (
            entry["primary"]["gain"] >= 0.01
            and entry["primary"]["hs4"]["delete"][0] > 0
            and entry["rival"]["gain"] > 0
        )
        if useful != entry["useful"]:
            raise ValueError("Decision threshold")
    if comparisons["joint"] != (comparisons["file"]["useful"] and comparisons["grant"]["useful"]):
        raise ValueError("Joint criterion")
    challenges = result["challenges"]
    check_vintages(core, challenges["vintages"])
    for n, entries, whole in (("1", 727, 17), ("2", 270, 0)):
        scope = challenges["publication"][n]["snapshot"]
        if (scope["entries"], scope["whole_entries"]) != (entries, whole):
            raise ValueError("Publication scope")
    for rule in challenges["equivalence"]["equivalence"].values():
        if rule["residual"] >= 1e-10:
            raise ValueError("Counterfactual mismatch")
    answers = result["answers"]
    for n, key in ((1, "development"), (2, "held")):
        cover = answers["coverage"][key]
        counts = cover["status"]
        cells = answers["selection"][key]["cells"]
        if (
            cover["selected"] != sum(counts.values())
            or cover["selected"] != json.loads(source(n).read_text())["documents"]
            or counts["linked"] != sum(cover["responses"].values())
            or counts["linked"] != sum(map(sum, cells))
            or cover["linked_grants"] != sum(row[1] for row in cells)
        ):
            raise ValueError("Claim coverage")
    primary = answers["held"]["targets"]["neither"]
    if (
        primary["yes"] != answers["coverage"]["held"]["responses"]["11"]
        or primary["n"] != answers["coverage"]["held"]["status"]["linked"]
    ):
        raise ValueError("Claim response changed")
    check_repetition(answers, result["repetition"])
    check_pool(result["pooling"])
    check_order(core, challenges["vintages"], result["pooling"]["forward"])


def check_order(core, late, forward):
    equal = forward["calibration"]
    if (
        len(equal["splits"]) != 5
        or any(z["residual"] >= 1e-12 for z in equal["splits"])
        or sum(z["products"] for z in equal["splits"]) != core["development"]["file"]["n"]
        or sum(z["first"] for z in equal["splits"]) != core["development"]["grant"]["n"]
    ):
        raise ValueError("Mismatched cross-fit groups")
    for task in ("file", "grant"):
        target = core["held"][task]
        fair = equal[task]["held"]
        game = "game_post" if task == "grant" else "game"
        if (
            fair["values"]["game"] != target["values"][game]
            or fair["values"]["private"] != forward["held"][task]["values"]["private"]
            or equal[task]["development_out_of_fold"]["n"] != core["development"][task]["n"]
        ):
            raise ValueError("Mismatched fold scoring")
        for vintage, analysis in late["order"].items():
            table = analysis[task]
            original = target if vintage == "annual" else late["updated"][task]["score"]
            if analysis["folds"] != 134 or table["score"]["n"] != original["n"]:
                raise ValueError("Different calibration population")
            for key, block in table["exchange"].items():
                gain = original["values"][key][0] - table["score"]["values"]["game"][0]
                if (
                    abs(gain - block["gain"]) > 1e-8
                    or abs(block["gain"] - block["ordering"] - block["distribution"]) > 1e-8
                ):
                    raise ValueError("Missing order contribution")
        for label, coeff in equal[task]["calibration"].items():
            pairs = equal[task]["pairs"][label]
            observed = fair["values"][label + "_adjusted"][3] - fair["values"][label][3]
            if (
                coeff[1] <= 0
                or pairs["gap"] >= 1e-12
                or pairs["n"] != target["yes"] * (target["n"] - target["yes"])
                or not 0 <= pairs["changed"] <= pairs["n"]
                or abs(pairs["auc_change"] - observed) > 1e-8
            ):
                raise ValueError("Calibration changed ranking")


def check_vintages(core, report):
    april = report["schedules"]["1804"]
    updated = report["updated"]
    if (
        report["schedules"]["1807"] != april
        or report["schedules"]["1812"] != april
        or report["cards"] != 28345229
        or report["april"]["detail_rows"] != 1272894
    ):
        raise ValueError("Census vintage reconciliation")
    for n, key in (("1", "development"), ("2", "held")):
        audit = core["audit"][key]
        if april[n]["eligible"] != audit["eligible_10"] or april[n]["outside"] != sum(
            audit["outside"].values()
        ):
            raise ValueError("Different vintage scope")
    for stage in ("file", "early", "grant", "any"):
        old = core["held"][stage]
        table = report["scores"][stage]["score"]
        game = "game_post" if stage == "grant" else "game"
        if (
            table["values"]["game"] != old["values"][game]
            or table["values"]["annual"] != old["values"]["activity"]
            or (table["n"], table["yes"]) != (old["n"], old["yes"])
        ):
            raise ValueError("Changed comparison sample")
        if stage in ("file", "grant"):
            refreshed = updated[stage]["score"]
            if refreshed["values"]["activity"] != table["values"]["combined"] or (
                refreshed["n"],
                refreshed["yes"],
            ) != (table["n"], table["yes"]):
                raise ValueError("Different refreshed controls")
    if max(updated["residual"].values()) >= 1e-12:
        raise ValueError("Late equilibrium error")
    for fits in updated["starts"].values():
        if min(fits, key=lambda a: a["objective"])["max_gradient"] > 2e-5:
            raise ValueError("Late objective unstable")
    for rule in ("full", "activity"):
        if updated["hurdles"][rule]["held"]["beta"] != updated["joint"][rule + "_beta"]:
            raise ValueError("Late mark score mismatch")


def check_pool(report):
    last = report["fresh"]
    original = last["original"]
    if (
        sum(last["status"].values()) != 886
        or last["attempted"] != 886
        or last["all"]["n"] != last["status"]["linked"]
        or not 0 < original["n"] <= last["all"]["n"]
    ):
        raise ValueError("Final coverage")
    total = 0
    for n, target in (("1", 2868), ("2", 736)):
        group = report["census"][n]
        if (
            sum(group["status"].values()) != target
            or group["attempted"] != target
            or group["status"]["linked"] != group["flexibility"]["n"]
            or sum(map(sum, group["association"]["cells"])) != group["status"]["linked"]
        ):
            raise ValueError("Initial census")
        total += group["status"]["linked"]
    if report["combined"]["n"] != total:
        raise ValueError("Combined census")
    check_support(report)
    integrity = report["integrity"]
    for key, expected in (("fresh", last["all"]["n"]), ("1", 10814), ("2", 2869)):
        if key == "fresh":
            item = integrity[key]
        else:
            if integrity[key]["xml"] != expected:
                raise ValueError("Direct XML count")
            item = integrity[key]["first"]
            expected = report["census"][key]["status"]["linked"]
        if (
            item["n"] != expected
            or sum(item["defaults"].values()) != expected
            or sum(item["status"].values()) != expected
            or item["read_fields"] > 2 * expected
            or item["conflicts"] != 0
            or item["confirmed"]["n"] != item["status"]["agree"]
        ):
            raise ValueError("Review appearance evidence")
    network = report["reporting"]["conditional"]["combined"]
    if (
        network["n"] != total
        or network["mutable"] != report["combined"]["ten"]["mutable"]
        or not 0 <= network["mutable_grants"] <= network["mutable"]
    ):
        raise ValueError("Insufficient network accounting")
    for analysis in report["earlier_statements"].values():
        if analysis["all"]["n"] != 737 or analysis["all"]["yes"] != 220:
            raise ValueError("Changed approval population")
    for key in ("original", "all"):
        case = last[key]
        joint = case["joint"]
        loss = joint["loss"]
        enough = (
            case["n"] >= 30
            and 0 < joint["yes"] < case["n"]
            and all(joint["structure"][k]["repeated"] >= 10 for k in ("name", "code"))
        )
        if (
            case["n"] != case["individual"]["n"]
            or case["n"] != joint["n"]
            or joint["enough"] != enough
            or case["individual"]["yes"] != joint["yes"]
            or any(abs(loss[k] - loss["name"] - v) > 1e-8 for k, v in joint["gain"].items())
        ):
            raise ValueError("Joint statement scoring")
        sides = joint["delete"]
        passes = bool(
            joint["enough"]
            and min(joint["gain"].values()) >= 0.01
            and all(values and min(r[0] for r in values.values()) > 0 for values in sides.values())
        )
        if passes != joint["passes"]:
            raise ValueError("Pooling criterion")
        gain = case["reverse_gain"]
        rank = case["individual"]["values"]["private_literal"][-1]
        repaired = bool(
            rank is not None
            and rank > 0.5
            and all(
                gain[k]["gain"] >= 0.01 and gain[k]["hs4"].get("delete", [-1])[0] > 0
                for k in ("rate", "common")
            )
        )
        if repaired != case["repaired"]:
            raise ValueError("Heterogeneity criterion")
    forward = report["forward"]
    if (
        abs(
            forward["opponents"]["loss"]["private"]
            - forward["held"]["likelihood"]["private"]["joint"]
        )
        > 1e-8
        or forward["residual"] >= 1e-12
        or last["fitting"]["residual"] >= 1e-12
    ):
        raise ValueError("Independent difficulties")


def check_support(report):
    data = report["support"]
    for key in ("1", "2", "both"):
        case = data[key]
        for scope in ("linked", "plus_no_fields", "pdf", "attempts"):
            group = case[scope]
            count = group["mutable"]
            if not (0 <= count <= group["n"] and count == sum(group["by_status"].values())):
                raise ValueError("Mutable grant count")
            if scope != "attempts" or key != "both":
                record = group["conditional"]
                if (
                    record["mutable"] != count
                    or int(record["allocations"]) < 1
                    or record["unreadable"] != count - group["by_status"].get("linked", 0)
                    or (not count and record["allocations"] != "1")
                ):
                    raise ValueError("Conditional grants")
        if key != "both":
            switch = case["switch"]
            count = report["census"][key]["attempted"]
            sides = [switch[k] for k in ("high", "low")]
            difference = sides[0]["observed_minus_mean"] - sides[1]["observed_minus_mean"]
            complete = case["attempts"]["conditional"]
            if (
                switch["changes"] != 4
                or not 0 < switch["nonzero"] <= switch["candidates"]
                or not sides[0]["odds"] > 1 > sides[1]["odds"]
                or abs(difference - switch["greatest_gap"]) > 1e-8
                or sum(map(sum, switch["cells"])) != count
                or case["attempts"]["n"] != count
                or case["linked"]["n"] != report["census"][key]["status"]["linked"]
                or any(
                    not complete["bounds"]["log_gain"][0]
                    <= s["log_gain"]
                    <= complete["bounds"]["log_gain"][1]
                    for s in sides
                )
            ):
                raise ValueError("Missing statement switch")
    total = math.prod(int(data[k]["attempts"]["conditional"]["allocations"]) for k in ("1", "2"))
    joint = data["both"]
    if (
        joint["attempts"]["allocations_at_least"] != total
        or joint["linked"]["n"] != report["combined"]["n"]
        or any(
            joint[scope]["n"] != sum(data[k][scope]["n"] for k in ("1", "2"))
            for scope in ("linked", "pdf", "attempts", "with_repeats")
        )
        or joint["with_repeats"]["informative"] > joint["with_repeats"]["mixed"]
    ):
        raise ValueError("Combined grant support")


def check_repetition(answers, repetition):
    seal = json.loads(REPEAT.read_text())
    combined = 0
    for n, key in (("1", "development"), ("2", "held")):
        item = repetition[n]
        lock = seal["lists"][n]
        counts = item["codes"]
        literal = answers["literal"][key]
        cells = literal["lower_bound"]
        if (
            cells["minimum_statements"] != literal["claims"]
            or cells["reported"] > literal["codes"]
            or cells["active"] < literal["codes"]
            or answers["coverage"][key]["status"]["linked"] != literal["n"]
            or sum(item["decoded"].values()) != lock["unique"]
            or item["attempted"] != lock["unique"]
            or sources()[f"replica{n}.tar.xz"]["documents"] != lock["unique"]
            or counts["frame"] != lock["code_docs"]
            or counts["codes"] != lock["code_groups"]
            or counts["readable"] != item["flexibility"]["n"]
            or counts["readable"] + item["stress"]["unlinked"] != counts["frame"]
            or abs(item["stress"]["worst_full_per_row"] - counts["all_row_bounds"][0]) > 1e-8
        ):
            raise ValueError("Repetition coverage")
        combined += literal["n"]
        if n == "1":
            combined += counts["readable"]
        for record in (counts, item["unique_codes"]):
            case = record["score"]
            admissible = bool(
                case["informative"] >= 10
                and case["gain"] >= 0.01
                and case["leave_heading"]
                and case["leave_heading"][0] > 0
            )
            if (
                case["passes"] != admissible
                or case["n"] > record["readable"]
                or record["readable"] > record["frame"]
                or case["n"] != case["association"]["n"]
                or (
                    case["n"]
                    and abs(case["loss_uniform"] - case["loss_tripled"] - case["gain"]) > 1e-8
                )
            ):
                raise ValueError("Repetition score")
    if repetition["combined_first"]["n"] != combined:
        raise ValueError("Combined graph changed")
    for item in (
        repetition["1"]["paired"],
        repetition["2"]["paired"],
        repetition["pooled"],
        repetition["one_group_per_name"],
    ):
        if item["both"] != item["same_answer"] + item["grant_only"] + item["denial_only"]:
            raise ValueError("Paired counts changed")


def artifact(name):
    return HERE / f"filing-{name}.json"


def check():
    pins()
    _, second = check_recipe()
    claims = json.loads((HERE / "filing-claims-lock.json").read_text())
    files = (
        "filing-claims-protocol.md",
        "filing-claims-challenge.md",
        "filing_download.py",
        "filing_forms.py",
        "filing_claims.py",
    )
    if (
        claims["documents"] != digest(second)
        or claims["recipe"] != digest({key: sha(HERE / key) for key in files})
        or claims["development_bundle"] != sha(source(1))
    ):
        raise ValueError("Claim lock chain")
    repeat = json.loads(REPEAT.read_text())
    repeat_files = (
        "filing-replication-protocol.md",
        "filing_replication.py",
        "filing_download.py",
        "filing_forms.py",
        "filing_posts.py",
        "filing-claims-lock.json",
        "filing-document-lock.json",
    )
    if (
        repeat["recipe"] != digest({key: sha(HERE / key) for key in repeat_files})
        or repeat["odds"] != ODDS
    ):
        raise ValueError("Conditional prediction lock chain")
    final = json.loads(POOL.read_text())
    if (
        final["recipe"] != recipe()
        or final["n"] != 886
        or final["development_archives"] != {str(n): sha(source(n)) for n in (1, 2)}
    ):
        raise ValueError("Final application lock chain")
    recorded = {name: json.loads(artifact(name).read_text()) for name in RESULTS}
    validate(recorded)
    return recorded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".local"))
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--check", action="store_true")
    choice.add_argument("--pins", action="store_true")
    choice.add_argument("--emit", choices=RESULTS)
    args = parser.parse_args()
    if args.pins:
        print(dump({"files": pins()}))
        return
    if args.check:
        check()
        print("Aggregate invariants, source recipe and lock chain verified")
        return
    verify_inputs(args.root)
    generated = normalized(run(args.root, "score"))
    validate(generated)
    if args.emit:
        print(compact(generated[args.emit]))
        return
    check()
    for name in RESULTS:
        if artifact(name).read_text() != compact(generated[name]) + "\n":
            raise ValueError(f"Replay mismatch: {name}")
    print(f"Exact replay of five prediction locks and {len(RESULTS)} aggregate files")


if __name__ == "__main__":
    main()
