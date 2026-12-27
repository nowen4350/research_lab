"""Compare committed schedules to the billing intervals, independently of the forecasts."""

from datetime import datetime

import openpyxl
from choose import YEARS

# Cents for a 1 MW customer, one fourth of the reference annual amount.
CREDIT = 6855 * 1000 // 4
COSTS = (0, 250, 1000)


def read_peaks(root):
    peaks = {}
    for year in YEARS:
        book = openpyxl.load_workbook(root / f"4cp{year}.xlsx", read_only=True, data_only=True)
        try:
            header = next(book.active.iter_rows(min_row=3, max_row=3, values_only=True))
            if "4CP" not in header[7]:
                raise ValueError("Check workbook layout")
            for m, col in enumerate(header[3:7], start=6):
                stamp = datetime.strptime(" ".join(col.split()[1:]), "%m/%d/%Y %H:%M")
                if (stamp.year, stamp.month, stamp.minute % 15) != (year, m, 0):
                    raise ValueError("Check 4CP dates")
                peaks[stamp.strftime("%Y-%m")] = stamp
        finally:
            book.close()
    return peaks


def covered(stamp, days, shift=0):
    # A period ending at 18:00 is inside. One ending at 15:00 is outside.
    end = stamp.hour * 60 + stamp.minute + shift
    return stamp.date().isoformat() in days and 15 * 60 + 15 <= end <= 18 * 60


def cash(hits, pauses):
    energy = pauses * 3
    amount = CREDIT * hits
    return {
        "hits": hits,
        "calls": pauses,
        "mwh": energy,
        "gross_cents": amount,
        "net_cents": {str(c): amount - 100 * c * energy for c in COSTS},
        "break_even_per_mwh": round(amount / (100 * energy), 2) if energy else None,
    }


def totals(months, rule, shift=0):
    hits = sum(covered(peak, entry["actions"][rule], shift) for peak, entry in months)
    return cash(hits, sum(len(entry["actions"][rule]) for _, entry in months))


def score(days, peaks):
    if days.keys() != peaks.keys() or len(peaks) != 12:
        raise ValueError("Need all three summers")
    months = [(peaks[k], days[k]) for k in sorted(peaks)]
    rules = list(months[0][1]["actions"])
    comparisons = {}
    for rule in rules:
        row = totals(months, rule)
        row["year"] = {str(y): totals([p for p in months if p[0].year == y], rule) for y in YEARS}
        row["shift_hits"] = {str(s): totals(months, rule, s)["hits"] for s in (-60, 15, 60)}
        comparisons[rule] = row
    return {
        "fees": comparisons,
        "best_forecast_day": sum(p.date().isoformat() == d["best_day"] for p, d in months),
        "weekends": sum(p.weekday() >= 5 for p in peaks.values()),
        "pass": all(
            comparisons["optimal_rank"]["net_cents"]["250"] > comparisons[k]["net_cents"]["250"]
            for k in ("first", "wait_five", "none")
        ),
    }
