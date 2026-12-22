"""Check research outputs. Never download a replacement for an absent source."""

import argparse
import json
from pathlib import Path

import hidden_inputs
import magnet_choice
import paper_trace
import parts_model
import parts_sources
import product_graph
import reports
import robot_demand
import trade_baskets
from treasury_inputs import HERE


def models():
    return {"material": robot_demand.scenarios(), "decisions": magnet_choice.options()}


def sections(root, kit=False):
    if kit:
        yield "components", parts_model.examples
        if root is not None:
            yield (
                "parts",
                lambda: parts_sources.check(
                    root,
                    parts_model.requirements(product_graph.records(kit=True)[0], parts_model.KIT),
                ),
            )
        return
    yield "simulation", models
    if root is not None:
        yield "inputs", lambda: hidden_inputs.run(root / "source-cache")
        yield "products", lambda: product_graph.run(root)
        yield "markets", lambda: trade_baskets.run(root)
        yield "papers", lambda: paper_trace.run(root)
        yield "purchasing", lambda: reports.run(root)


def verify(name, observed):
    saved = HERE / f"{name}-results.json"
    if not observed or observed != json.loads(saved.read_bytes()):
        raise ValueError(f"Unexpected result in {name}. Preserve the original release.")
    print(f"{name} matches {saved.name}", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path, nargs="?", help="External input root, omit for models only")
    ap.add_argument(
        "--kit", action="store_true", help="Verify component calculations and source counts"
    )
    ap.add_argument("--section", help="Run one named section")
    ap.add_argument("--show", action="store_true", help="Print new values instead of comparing")
    args = ap.parse_args()
    checks = {
        k: v for k, v in sections(args.root, args.kit) if not args.section or k == args.section
    }
    if not checks:
        ap.error("Unknown section or missing input root")
    if args.show and len(checks) != 1:
        ap.error("Use --show with a single section")
    for name, run in checks.items():
        output = run()
        if args.show:
            print(json.dumps(output, indent=2, sort_keys=True))
        else:
            verify(name, output)


if __name__ == "__main__":
    main()
