"""Inverting converter. Units V, A, MHz, µH and µF, except displayed mV."""

import argparse
import json
import logging
import math
import statistics
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).parent
RESULTS = HERE / "buck-results.json"


def peak_charge(base, x):
    """Maximum charge times frequency and its location in the delivery interval."""
    if base < 0 or x < 0:
        raise ValueError("Negative charge or ramp")
    s = F(1) if x <= base else (base + x) / (2 * x)
    return base * s + x * s * (1 - s), s


def cycle(u, i, inductance, f, bank):
    """Periodic CCM at 12 V magnitude. Never extrapolate through zero current."""
    u, i, inductance, f, bank = map(F, (u, i, inductance, f, bank))
    if min(u, i, inductance, f, bank) <= 0:
        raise ValueError("All inputs must be positive")
    g = u / (u + 12)
    r = 6 * g / (inductance * f)
    mean = i / g
    if mean <= r:
        raise ValueError("Outside strict CCM")
    base = i * (1 - g)
    q, s = peak_charge(base, r * g)
    return dict(
        valley_a=mean - r,
        peak_a=mean + r,
        endpoint_mv=1000 * base / (f * bank),
        peak_at=s,
        ripple_mv=1000 * q / (f * bank),
    )


def requirement(f, reserve_mv):
    """Theorem minimum_bank extended by allocating voltage to a residual span."""
    if f <= 0 or not 0 <= reserve_mv < 120:
        raise ValueError("No positive budget")
    return F(720) / (f * (120 - reserve_mv))


def classify(bank, f, reserve_mv):
    return math.ceil((requirement(f, reserve_mv) - F(1, 10)) / bank)


def dcm_check(table):
    """Separate experiment at fixed voltage and resistance. Vary input with duty."""
    f = table["frequency_khz"] / 1000
    c = table["capacitance_uf"]
    r = table["load_ohm"]
    i = table["output_v"] / r
    h = math.sqrt(2 * table["inductance_uh"] * f / r)
    duty = table["duty_pct"]
    measured = table["measured_mv"]
    if not duty or len(measured) != len(duty) or any(not 0 < d < 100 * (1 - h) for d in duty):
        raise ValueError("Expected matched zero-current dwell cases")
    q, _ = peak_charge(i * (1 - h), i)
    mv = 1000 * q / (f * c)
    if abs(mv - table["published_mv"]) > 0.001:
        raise ValueError("Check paper inputs and rounding")
    return dict(
        delivery_fraction=h,
        calculated_mv=mv,
        rows=len(duty),
        largest_abs_error_mv=max(abs(x - mv) for x in measured),
    )


def curve(image, axes):
    """Centerline on the 12 V column of the TDK chart. Linear axes."""
    if image.size != (550, 290):
        raise ValueError("Unexpected bias curve")
    left, right = axes["x_interval_px"]
    top, bottom = axes["y_interval_px"]
    if axes["volts"] != [0, 35] or axes["uf"] != [25, 0]:
        raise ValueError("Check axis calibration")
    x = left + round(12 * (right - left) / 35)

    def center(col):
        ys = []
        for y in range(top, bottom):
            r, g, b = image.getpixel((col, y))
            if r - max(g, b) > 80:
                ys.append(y)
        if not 1 <= len(ys) <= 8:
            raise ValueError("Missing or ambiguous bias curve")
        return statistics.median(ys)

    y = center(x)
    step = 25 / (bottom - top)
    return dict(
        column=x,
        row=y,
        typical_uf=(bottom - y) * step,
        low_uf=(bottom - max(center(x + 1), y) - 1) * step,
        high_uf=(bottom - min(center(x - 1), y) + 1) * step,
    )


def digitize(image, threshold, trim):
    """Read centerlines inside the published TI graticule, origin at upper left."""
    if image.size != (1000, 676):
        raise ValueError("Unexpected graticule")
    px = image.load()

    def center(x, voltage):
        ys = []
        for y in range(90, 270) if voltage else range(345, 558):
            r, g, b = px[x, y]
            if (min(g, b) - r if voltage else min(r, b) - g) > threshold:
                ys.append(y)
        if not ys:
            raise ValueError(f"Missing trace at column {x}")
        return statistics.median(ys)

    xs = range(110, 991)
    high = {x: center(x, False) < 435 for x in xs}
    edges = [x for x in xs[1:] if high[x] != high[x - 1]]
    if len(edges) != 19 or high[xs[0]]:
        raise ValueError("Expected nine complete cycles between ten rising edges")
    out = {x: center(x, True) for x in xs}
    pp, delta, steps, duty, period = [], [], [], [], []
    for j in range(0, 18, 2):
        a, z, c = edges[j : j + 3]
        ys = [out[x] for x in range(a, c)]
        pp.append(max(ys) - min(ys))
        margin = round((z - a) * trim)
        x1, x2 = a + margin, z - margin
        delta.append(out[x1] - out[x2])
        steps.append(x2 - x1)
        duty.append((z - a) / (c - a))
        period.append(c - a)
    return pp, delta, steps, duty, period


def scope(image, axes):
    """One screenshot. Vary color mask, time calibration and edge exclusion."""
    dx, dy = (b - a for a, b in (axes["x_interval_px"], axes["y_interval_px"]))
    mv = axes["channel_mv_div"] * axes["divisions"] / dy
    us = axes["us_div"] * axes["divisions"] / dx
    spans, slopes = [], []
    detail = None
    for t in (25, 45, 65, 95):
        for trim in (0.10, 0.20, 0.30):
            pp, delta, steps, duty, period = digitize(image, t, trim)
            if min(delta) <= 0:
                raise ValueError("Expected a rising on-time voltage")
            v = [p * mv for p in pp]
            spans.append(statistics.median(v))
            grid = []
            counter = []
            for dv, w, p in zip(delta, steps, period, strict=True):
                scale = axes["load_a"] * 1000 * w / (dv * mv)
                grid.append(scale * us)
                counter.append(scale * 1000 / (axes["frequency_readout_khz"] * p))
            slopes.extend([statistics.median(grid), statistics.median(counter)])
            if (t, trim) == (45, 0.2):
                detail = dict(
                    cycles=len(pp),
                    median_mv=statistics.median(v),
                    min_mv=min(v),
                    max_mv=max(v),
                    median_high=statistics.median(duty),
                    grid_khz=1000 / (us * statistics.mean(period)),
                    slope_grid_uf=statistics.median(grid),
                    slope_counter_uf=statistics.median(counter),
                )
    return dict(
        **detail,
        mask_min_mv=min(spans),
        mask_max_mv=max(spans),
        slope_min_uf=min(slopes),
        slope_max_uf=max(slopes),
    )


def remeasure(root, meta):
    from pypdf import PdfReader

    from data.evidence import anchors, archived

    logging.getLogger("pypdf").setLevel(logging.ERROR)
    documents = meta["documents"]
    for key, r in documents.items():
        path = archived(root / meta["version"], Path(key).stem, r)
        anchors(path, r)

    def read(name, fn):
        a = meta["figures"][name]
        page = PdfReader(root / meta["version"] / name).pages[a["page"] - 1]
        return fn(page.images[a["object"]].image.convert("RGB"), a)

    print(
        len(documents),
        "documents,",
        sum(len(v["checks"]) for v in documents.values()),
        "passages, two embedded charts",
    )
    return dict(bias=read("tdk-bias.pdf", curve), trace=read("ti-board.pdf", scope))


def published(obj):
    if isinstance(obj, dict):
        return {k: published(v) for k, v in obj.items()}
    if isinstance(obj, F | float):
        return round(float(obj), 6)
    return obj


def build(figures, table):
    reading = figures["trace"]["median_mv"]
    single = F(str(figures["bias"]["typical_uf"]))
    small = F(1, 10)
    full = F(6, 5)
    f = F(1, 2)
    floor = F(9, 20)
    comparison = {}
    for label, part in [("nameplate", F(22)), ("at_bias", single)]:
        bank = 3 * part + small
        pred = cycle(12, full, 12, f, bank)["ripple_mv"]
        worst = cycle(8, full, 12, floor, bank)["ripple_mv"]
        comparison[label] = dict(
            bank_uf=bank,
            ripple_mv=pred,
            trace_minus_model_mv=reading - float(pred),
            worst_450_mv=worst,
            residual_budget_mv=120 - worst,
            chips_450=classify(part, floor, 0),
            chips_450_reserve40=classify(part, floor, 40),
        )
    return published(
        dict(
            figures=figures,
            comparison=comparison,
            trial=cycle(16, F(2, 5), 12, f, 3),
            envelope=dict(
                peak_a=cycle(8, full, 10, f, 20)["peak_a"],
                valley_a=cycle(16, F(2, 5), 10, f, 20)["valley_a"],
                min_500_uf=requirement(f, 0),
                min_450_uf=requirement(floor, 0),
                min_450_reserve40_uf=requirement(floor, 40),
            ),
            table7=dcm_check(table),
        )
    )


def main():
    from data.evidence import read

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, help="archive root containing proof-bench/v1")
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    if args.write and not args.root:
        p.error("--write requires both original figures")
    meta = read(HERE / "buck-inputs.json")
    figures = published(remeasure(args.root, meta)) if args.root else read(RESULTS)["figures"]
    result = build(figures, meta["table7"])
    if args.write:
        RESULTS.write_text(json.dumps(result, indent=2) + "\n")
    if result != read(RESULTS):
        raise SystemExit("Reproduction mismatch")
    print(
        "Two bank models, two ripple budgets, one false pass,",
        result["table7"]["rows"],
        "DCM rows and",
        figures["trace"]["cycles"],
        "cycles from",
        "raw figures" if args.root else "committed measurements",
    )


if __name__ == "__main__":
    main()
