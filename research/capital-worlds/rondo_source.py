"""Extract rounded seed marginals and independently read a vector chart."""

import hashlib
import re
from collections import defaultdict
from fractions import Fraction as Q

from pypdf import PdfReader
from pypdf.generic import ContentStream

from data.evidence import normalized

LOADS = (16, 24, 32, 48)
RATES = ("4.5", "6.5", "7.5", "10.0")
METHODS = ("native", "kairos", "round-1", "round-5", "round-10", "rondo")


def tables(pdf):
    # Appendix B has integer percentage points. Preserve reported precision.
    # Verify every row in table order, including group and table breaks.
    pages = [normalized(page.extract_text()) for page in pdf.pages[-2:]]
    pattern = (
        r"(native|kairos|round-1|round-5|round-10|rondo) "
        r"((?:\d+/\d+/\d+\.\d{2} ){6})(\d+) \((\d+)\)"
    )
    text = " ".join(pages)
    matches = list(re.finditer(pattern, text))
    out = {}
    cursor = 0
    for i, match in enumerate(matches):
        name, values, n, mean_n = match.groups()
        before = text[cursor : match.start()]
        cursor = match.end()
        load = LOADS[i // 24]
        hz = RATES[i // 6 % 4]
        if i % 24 == 0 and f"c = {load} concurrent robots" not in before:
            raise ValueError("Check table labels")
        if (i % 6 == 0 and not before.endswith(hz + " ")) or name != METHODS[i % 6]:
            raise ValueError("Check rate and method")
        seeds = []
        for cell in values.split():
            g, c, delay = cell.split("/")
            seeds.append((int(g), int(c), int(100 * Q(delay))))
        avg = seeds.pop()
        for j in range(3):
            if abs(sum(row[j] for row in seeds) - 5 * avg[j]) > 5:
                raise ValueError("Mean outside joint rounding allowance")
        if abs(5 * int(mean_n) - int(n)) > 2:
            raise ValueError("Episode count disagrees")
        if any(not 0 <= min(a, b) <= max(a, b) <= 100 or d <= 0 for a, b, d in [*seeds, avg]):
            raise ValueError("Invalid rate or delay")
        out[load, hz, name] = (seeds, avg, int(n))
    if len(out) != 96 or len(matches) != 96:
        raise ValueError("Missing group")
    return out


def figure(pdf):
    """Extract the 144 bars of Figure 6 with legend order and axis checks."""
    form = pdf.pages[8]["/Resources"]["/XObject"]["/Im6"].get_object()
    paths = ContentStream(form, pdf).operations
    bands = defaultdict(list)
    ticks = defaultdict(set)
    color = ()
    legend = []
    pts = []
    for args, op in paths:
        if op == b"rg":
            color = tuple(round(float(x) * 255) for x in args)
        if op == b"m":
            pts = [tuple(map(float, args))]
        if op == b"l":
            pts.append(tuple(map(float, args)))
        if op == b"B" and len(pts) == 4:
            (x, y), (right, bottom), (rx, top), (left, ty) = pts
            if 7 < right - x < 8:
                if (left, bottom, rx, ty) != (x, y, right, top):
                    raise ValueError("Expected rectangular bars")
                bands[y].append((x, top, color))
            if 26 < right - x < 27 and y > 330:
                legend.append(color)
        if op == b"S" and len(pts) == 2:
            (x, y), (right, other) = pts
            if right - x >= 180 and other == y:
                ticks[x].add(y)
    if len(bands) != 2 or len(set(legend)) != 6 or len(ticks) != 4:
        raise ValueError("Unexpected Figure 6 panels")
    result = defaultdict(list)
    # The figure puts the two short-budget workloads first, unlike the tables.
    for y in sorted(bands, reverse=True):
        if len(bands[y]) != 72:
            raise ValueError("Unexpected bar count")
        for i, (x, top, color) in enumerate(sorted(bands[y])):
            panel = i // 18
            start = sorted(ticks)[panel]
            axis = sorted(z for z in ticks[start] if y - 0.01 <= z < y + 110)
            if (
                len(axis) != 6
                or axis[0] != y
                or not start < x < start + 194
                or legend[i % 6] != color
            ):
                raise ValueError("Check chart alignment")
            if any(abs(z - y - j * (axis[-1] - y) / 5) > 0.00001 for j, z in enumerate(axis)):
                raise ValueError("Check percentage axis")
            key = (LOADS[1 + i // 6 % 3], RATES[(panel + 2) % 4], METHODS[i % 6])
            result[key].append(round(100 * (top - y) / (axis[-1] - y), 5))
    if len(result) != 72 or any(len(pair) != 2 for pair in result.values()):
        raise ValueError("Incomplete panel")
    return result


def band(g, c, n):
    """Allow either direction of rounding at half a percentage point."""

    def limits(rate):
        low = max(0, ((2 * rate - 1) * n + 199) // 200)
        high = min(n, (2 * rate + 1) * n // 200)
        return low, high

    gl, gu = limits(g)
    cl, cu = limits(c)
    if gl <= gu and cl <= cu:
        return max(0, gl + cl - n), min(gu, cu)
    return None


def totals(seeds, episodes):
    """Alternate weights. Integer extremes given only per-seed marginals
    and the total number of episodes. No assumed counts within each seed.
    """
    if not seeds or episodes < len(seeds):
        raise ValueError("No eligible episodes")
    running = {0: (0, 0)}
    for i, (g, c, _) in enumerate(seeds):
        fresh = {}
        if i == len(seeds) - 1:
            for m, (a, b) in running.items():
                pair = band(g, c, episodes - m)
                if pair is None:
                    continue
                lo, hi = pair
                x, y = fresh.get(episodes, (episodes, 0))
                fresh[episodes] = (min(x, a + lo), max(y, b + hi))
        else:
            for n in range(1, episodes - len(seeds) + i + 2):
                pair = band(g, c, n)
                if pair is None:
                    continue
                lo, hi = pair
                # running is inserted in increasing order only by the first pass
                for m, (a, b) in running.items():
                    if n + m > episodes - len(seeds) + i + 1:
                        continue
                    x, y = fresh.get(n + m, (episodes, 0))
                    if x > a + lo or y < b + hi or n + m not in fresh:
                        fresh[n + m] = (min(x, a + lo), max(y, b + hi))
        running = fresh
    if episodes not in running:
        raise ValueError("Rounded seed data and denominator cannot coexist")
    return running[episodes]


def endpoint(seeds):
    # Use 200 ticks per seed so rounded percentages have integer endpoints.
    # Five equally weighted seeds give 1,000 ticks per case.
    ends = [band(g, c, 200) for g, c, _ in seeds]
    if len(ends) != 5 or None in ends:
        raise ValueError("Need five marginal pairs")
    return [sum(x) for x in zip(*ends, strict=True)]


def extract(path, lock):
    if hashlib.sha256(path.read_bytes()).hexdigest() != lock["input_sha256"]:
        raise ValueError("Check paper version")
    pdf = PdfReader(path)
    base = tables(pdf)
    chart = figure(pdf)
    rows = []
    errors = []
    flags = []
    averaged = 0
    checks = 0
    for (n, hz, name), (p, avg, m) in base.items():
        row = [n, hz, name]
        sums = [sum(t[j] for t in p) for j in range(3)]
        lo, hi = endpoint(p)
        # Compute the looser bound after pooling the five marginal intervals.
        gl, cl = (sum(max(0, 2 * t[j] - 1) for t in p) for j in (0, 1))
        gu, cu = (sum(min(200, 2 * t[j] + 1) for t in p) for j in (0, 1))
        loose = [max(0, gl + cl - 1000), min(gu, cu)]
        if not loose[0] <= lo <= hi <= loose[1]:
            raise ValueError("Unexpected widening")
        counts = totals(p, m)
        rows.append([*row, *sums, lo, hi, *loose, m, *counts])
        if n == 16:
            continue
        for j, z in enumerate(chart[n, hz, name]):
            delta = round(z - sums[j] / 5, 5)
            errors.append(abs(delta))
            averaged += int(abs(z - avg[j]) <= 0.5001)
            checks += 1
            if abs(delta) > 0.2:
                flags.append([*row, ("goal", "cadence")[j], delta])
    return {
        "columns": [
            "load",
            "Hz",
            "policy",
            "goal points sum",
            "cadence points sum",
            "delay centiseconds sum",
            "joint min per 1000",
            "joint max per 1000",
            "pooled min",
            "pooled max",
            "episodes",
            "integer low",
            "integer high",
        ],
        "cells": rows,
        "figure": {
            "checked": checks,
            "flags": flags,
            "max_pp": max(errors),
            "rounded_matches": averaged,
            "narrative_check": chart[48, "10.0", "round-1"][0],
        },
    }
