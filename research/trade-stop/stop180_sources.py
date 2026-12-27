"""Check the two line reports and the physical and institutional source readings."""

import argparse
import json
from pathlib import Path

from solar_battery_replay import replay, verify_file
from stop180_inputs import HERE


def check(root):
    f = json.loads((HERE / "stop180-files.json").read_text())
    items = {k: v for k, v in f["documents"].items() if "passages" in v["checks_for"]}
    if not items:
        raise ValueError("Expected primary source checks")
    count = sum(verify_file(root / k, v) for k, v in items.items())
    print(f"Verified {len(items)} supporting sources and {count} passage checks.")
    replay(root / "stop180/physical")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    check(p.parse_args().root)
