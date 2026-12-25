"""Count observable listings by publisher. Hold names and criteria fixed before scoring."""

import hashlib
import re
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
KNOWN = ("deepseek-ai", "moonshotai", "Qwen", "zai-org")
OTHER = (
    "MiniMaxAI",
    "XiaomiMiMo",
    "meituan-longcat",
    "inclusionAI",
    "stepfun-ai",
    "tencent",
    "baidu",
    "ByteDance-Seed",
)
PREDICTION = "At least four of eight listed in 2026, at least two tagged permissively."
URL = (
    "https://huggingface.co/api/models?author={author}&limit=1000"
    "&expand=author&expand=createdAt&expand=disabled&expand=gated&expand=private"
    "&expand=lastModified&expand=pipeline_tag&expand=safetensors&expand=sha&expand=tags&expand=siblings"
)
FORMAT = re.compile(
    r"(?:^|[^a-z0-9])(?:gguf|gptq|awq|mlx|lora|qlora|adapter|int[248]|bnb|[248]bit|quant|distill|nvfp4|exl2)(?:[^a-z0-9]|$)",
    re.I,
)
TASKS = ("text-generation", "image-text-to-text")
MIN_BYTES = 100_000_000_000


def urls():
    return {f"list-{a}.json": URL.format(author=a) for a in KNOWN + OTHER}


def lock():
    return {
        "prediction": PREDICTION,
        "prediction_sha256": hashlib.sha256(PREDICTION.encode()).hexdigest(),
        "urls": urls(),
        "sha256": {
            f: hashlib.sha256((HERE / f).read_bytes()).hexdigest()
            for f in ("roster.py", "roster-protocol.md")
        },
    }


def inspect(row):
    """Return the measured attributes, independently of the collection year."""
    if row.get("pipeline_tag") not in TASKS or any(
        row.get(k) is not False for k in ("private", "disabled", "gated")
    ):
        return None
    names = {s["rfilename"] for s in row.get("siblings", [])}
    indexed = {"model.safetensors.index.json", "README.md"} <= names and any(
        n.endswith(".safetensors") and "/" not in n for n in names
    )
    size = (row.get("safetensors") or {}).get("totalFileSize")
    if size is not None and (type(size) is not int or size < 0):
        raise ValueError("Invalid byte count")
    large = indexed and size is not None and size >= MIN_BYTES
    passed = large and FORMAT.search(row["id"].split("/", 1)[1]) is None
    tags = sorted(t[8:] for t in row.get("tags", []) if t.startswith("license:"))
    return {
        "missing_bytes": size is None,
        "before_name_filter": large,
        "passes": passed,
        "tagged": passed and tags in (["mit"], ["apache-2.0"]),
    }


def count(author, rows):
    if not isinstance(rows, list) or len(rows) > 1000:
        raise ValueError("Bad listing")
    if len({r["id"].casefold() for r in rows}) != len(rows):
        raise ValueError("Repeated model")
    matched = all(
        r["author"].casefold() == author.casefold()
        and r["id"].split("/")[0].casefold() == author.casefold()
        for r in rows
    )
    out = {"rows": len(rows), "complete_response": matched and 0 < len(rows) < 1000}
    for year in (2025, 2026):
        values = []
        quarters = set()
        for r in rows if matched else []:
            created = datetime.fromisoformat(r["createdAt"])
            if created.tzinfo is None:
                raise ValueError("Date needs zone")
            created = created.astimezone(UTC)
            if created.year != year:
                continue
            x = inspect(r)
            if x is not None:
                values.append(x)
                if x["passes"]:
                    quarters.add((created.month - 1) // 3 + 1)
        out[str(year)] = {
            "public_task": len(values),
            **{
                k: sum(int(x[k]) for x in values)
                for k in ("missing_bytes", "before_name_filter", "passes", "tagged")
            },
            "quarters": sorted(quarters),
        }
    return out


def decision(summaries):
    if set(summaries) != set(KNOWN + OTHER):
        raise ValueError("Wrong roster")
    result = {}
    for key, threshold in [("passes", 4), ("tagged", 2)]:
        yes = sum(summaries[a]["2026"][key] > 0 for a in OTHER)
        unknown = sum(
            not summaries[a]["complete_response"] and not summaries[a]["2026"][key] for a in OTHER
        )
        status = "passes" if yes >= threshold else "fails" if yes + unknown < threshold else "open"
        result[key] = {"yes": yes, "missing": unknown, "status": status}
    outcomes = {r["status"] for r in result.values()}
    result["joint"] = "fails" if "fails" in outcomes else "open" if "open" in outcomes else "passes"
    return result
