"""Replay a 1 GW queue on the six-unit TVA scenario. All storage values are kWh."""

import argparse
import json
import sys
from pathlib import Path

from job_queue import cycle, least_battery

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "delivery-frontier"
sys.path.insert(0, str(PREVIOUS))
try:
    import dd_hours as hours
finally:
    sys.path.pop(0)

Q = 1_000_000
DELAYS = (0, 4, 24, 72, 168, 194, 288)
RATES = (1000, 1100, 1150, 1200, 1250, 1300, 1397)


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def physical(trace, rate, energy, work=Q):
    """Independent implementation in charge and pending work. Do not use the gap."""
    pending = 0
    charge = energy
    for _ in range(3):
        opened = charge, pending
        high = 0
        for power in trace:
            service = min(pending + work, rate, charge + power)
            pending += work - service
            charge = min(energy, charge + power - service)
            high = max(high, pending)
    return high if opened == (charge, pending) else None


def threshold(trace):
    """Smallest integer processing rate that can keep up without a battery."""

    def balance(rate):
        return sum(min(g, rate) for g in trace) - Q * len(trace)

    low, high = Q - 1, max(trace)
    check(balance(low) < 0 <= balance(high), "annual bracket")
    while high - low > 1:
        mid = (high + low) // 2
        if balance(mid) < 0:
            low = mid
        else:
            high = mid
    peak = cycle(trace, Q, 0, high)
    check(peak is not None and cycle(trace, Q, 0, low) is None, "annual boundary")
    return dict(rate_kw=high, net_kwh=balance(high), below_kwh=balance(low), room_kwh=peak[0])


def evaluate(trace, ref):
    check(len(trace) == 8760, "incomplete trace")
    need = ref["required_kwh"]
    rows = {}
    for mw in RATES:
        rate = mw * 1000
        alone = hours.ideal([min(g, rate) - Q for g in trace])
        joint = cycle(trace, Q, 0, rate)
        check(
            joint
            == (None if alone is None else (alone[0], (alone[1] + alone[2] - 1) % len(trace))),
            "no-battery criterion",
        )
        values = []
        for delay in DELAYS:
            room = delay * Q
            cap = least_battery(trace, Q, room, rate, need)
            check(cap is not None, "sufficient capacity fails")
            peak = physical(trace, rate, cap)
            check(peak is not None and peak <= room, "infeasible battery")
            if cap:
                short = physical(trace, rate, cap - 1)
                check(short is None or short > room, "smaller battery also works")
            values.append(cap)
        rows[str(mw)] = dict(
            store_kwh=values,
            no_store_peak_kwh=None if joint is None else joint[0],
            annual_net_without_store_kwh=sum(min(g, rate) - Q for g in trace),
        )
    return dict(threshold=threshold(trace), rates_mw=rows)


def replay(root):
    old = hours.read(PREVIOUS / "hours.json")
    check(hours.replay(root) == old, "changed base study")
    output, stamps, _, _ = hours.traces(root / "grid")
    gross = [sum(row) for row in zip(*output.values(), strict=True)]
    results = {}
    for case, report in old["scenarios"].items():
        power = [report["cap_kwh"] - used for used in gross]
        if case == "individual":
            check(
                stamps[126] == "2025-01-06T06" and stamps[1281] == "2025-02-23T09", "winter dates"
            )
            check(sum(Q - x for x in power[126:1282]) == 193067010, "Lean winter input")
        results[case] = evaluate(power, report["mw"]["1000"])
    return dict(arrival_kw=Q, delays=list(DELAYS), limits=results)


def verify(result):
    old = hours.read(PREVIOUS / "hours.json")
    check(result["delays"] == list(DELAYS) and result["arrival_kw"] == Q, "parameters")
    check(set(result["limits"]) == {"individual", "together"}, "supply cases")
    for case, table in result["limits"].items():
        monthly = old["scenarios"][case]["mw"]["1000"]["months"]
        need = hours.from_months(monthly)
        if case == "individual":
            check(need == monthly[0]["suffix"] + monthly[1]["prefix"] == 193067010, "winter gap")
        rates = table["rates_mw"]
        cut = table["threshold"]
        check(cut["below_kwh"] < 0 <= cut["net_kwh"] and cut["room_kwh"] >= need, "rate boundary")
        check({int(k) for k in rates} == set(RATES), "missing processing limits")
        earlier = [need] * len(DELAYS)
        for mw in RATES:
            row = rates[str(mw)]
            peak, curve = row["no_store_peak_kwh"], row["store_kwh"]
            check(
                (peak is None)
                == (mw * 1000 < cut["rate_kw"])
                == (row["annual_net_without_store_kwh"] < 0),
                "rate viability",
            )
            check(curve == sorted(curve, reverse=True), "decreasing flexibility")
            for d, cap, prev in zip(DELAYS, curve, earlier, strict=True):
                floor = max(0, need - d * Q)
                check(floor <= cap <= prev and (mw != 1000 or cap == need), "limits")
                check((cap == 0) == (peak is not None and peak <= d * Q), "zero battery")
                if mw == 1397:
                    check(cap == floor, "nonbinding rate")
            earlier = curve
    print(f"{len(RATES) * len(DELAYS) * 2} rate and delay combinations checked")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    result = json.loads((HERE / "queue-results.json").read_text())
    verify(result)
    if args.check:
        check(replay(args.check) == result, "hourly replay differs")
        print("Both power limits reproduced from all unit hours")


if __name__ == "__main__":
    main()
