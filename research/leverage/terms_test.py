"""Locked cohort comparison of permissive metadata plus separate documentation."""

import hashlib
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
CATALOG = {
    "apache-reference": "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30",
    "list-ByteDance-Seed.json": "9f0d3908d7ab7c07e80c4075d136dc83b6e2d6f1bc327135ae8ddf626357d778",
    "list-MiniMaxAI.json": "74d9a896209bd4e175cbfce6d29e85fd7793350a0e958e1bd444c01813dfa1b0",
    "list-Qwen.json": "85f77e577815ba26020a25e374a97fc839be4425bbc0e1f7cc6f2c40ae7cce9d",
    "list-XiaomiMiMo.json": "a04f934cb7549f261ba021e49eb322c85c32bfbc3204f271289a57feaeb72443",
    "list-baidu.json": "273834dabdb265a6424a984cbd73bc658891f5700cef9b381ea6d4b71e2c13fb",
    "list-deepseek-ai.json": "1e9e2a61fe06413022bd7b1981988e3936012446b2ac7d4563a9b88e8b7a497b",
    "list-inclusionAI.json": "96958aaa96f2e0a0d5dfadf4209145a3d6314d528853e06b2dbb1c8fcee4aa8f",
    "list-meituan-longcat.json": "878ad077709822be6efe29eb0577cb8ce7fe080b7368f670d4158944020d8895",
    "list-moonshotai.json": "59a190626e43cf0d99165c73db35e51326e9488dda3c928e5cfcc7f2fca6a1ab",
    "list-stepfun-ai.json": "6f5cdb2ccd13d19a2a9cdc60c5d03f44ac1ef082a25c77025578cfe3189e55e6",
    "list-tencent.json": "38f96cf9f5115073b91cb6f5ff3a32d0f7274fe8f15c225404d50bf51897ad33",
    "list-zai-org.json": "8574062f2fcd65ce2575c063510a35fbab1f795682d6a9de489443c54d618fb4",
    "mit-reference": "b05785f9f18e6716bab63424b11454513b9943a222595b70411009202fc592b5",
}
PREDICTION = (
    "The 2025 creation cohort has a strictly higher share of tagged listings "
    "with matching separate texts than 40 of 119."
)


def lock():
    return {
        "prediction": PREDICTION,
        "prediction_sha256": hashlib.sha256(PREDICTION.encode()).hexdigest(),
        "sha256": {
            f: hashlib.sha256((HERE / f).read_bytes()).hexdigest()
            for f in ("roster.py", "terms-protocol.md", "terms_test.py")
        },
    }


def body(tag, text):
    """Case and space folded. Exclude copyright headers and the Apache appendix."""
    packed = "".join(text.casefold().split())
    if tag == "mit":
        return packed[packed.index("permissionisherebygranted") :]
    if tag != "apache-2.0":
        raise ValueError("No comparison text for this tag")
    start = packed.index("apachelicenseversion2.0")
    marker = "endoftermsandconditions"
    return packed[start : packed.index(marker, start) + len(marker)]


def sources(row):
    return sorted(
        f"https://huggingface.co/{row['id']}/raw/{row['sha']}/" + quote(f["rfilename"])
        for f in row["siblings"]
        if "licen" in f["rfilename"].casefold()
    )


def classify(row, texts, reference):
    """An untagged listing or a card alone cannot meet the paired criterion."""
    tags = [t[8:] for t in row["tags"] if t.startswith("license:")]
    if len(tags) != 1 or tags[0] not in ("mit", "apache-2.0"):
        return "untagged"
    tag = tags[0]
    paths = sources(row)
    if not paths:
        return "no_file"
    missing = False
    for url in paths:
        if url not in texts:
            missing = True
            continue
        try:
            same = body(tag, texts[url]) == reference[tag]
        except ValueError:
            same = False
        if same:
            return tag
    return "unread" if missing else "different"


def decision(confirmed, unread):
    if min(confirmed, unread) < 0 or confirmed + unread > 82:
        raise ValueError("Impossible number of comparison records")
    if confirmed * 119 > 40 * 96:
        return "passes"
    return "fails" if (confirmed + unread) * 119 <= 40 * 96 else "open"
