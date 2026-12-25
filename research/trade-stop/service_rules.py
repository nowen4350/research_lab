"""Predeclared service tests for the 2024 RECS preliminary release."""


def income(code, year):
    if year not in (2020, 2024) or not 1 <= code <= (16 if year == 2020 else 15):
        raise ValueError("Income band outside file")
    if code <= (6 if year == 2020 else 4):
        return "low"
    return "high" if code >= (15 if year == 2020 else 13) else "middle"


def cell(dwelling, degree_days):
    if not (1 <= dwelling <= 5 and degree_days >= 0):
        raise ValueError("Unsupported stratum")
    return (dwelling >= 4, degree_days >= 1500)


def decisions(standard_low, standard_high, breakdown, disconnection, long_only, only):
    def check(a, b, limit):
        if a is None or b is None or b <= 0:
            return "open"
        return "pass" if a >= limit * b else "fail"

    return {
        "gradient": check(standard_low, standard_high, 3),
        "mechanism": check(breakdown, disconnection, 2),
        "duration": check(long_only, only, 0.5),
    }
