"""Thailand 28191 separate physical counts. December 2026 historical lock."""


def decide(rows):
    def change(code, field, stop, last):
        def total(y):
            values = [rows.get((code, field, y, m)) for m in range(1, last + 1)]
            if any(type(x) is not int or x < 0 for x in values):
                return None
            return sum(values)

        a, b = total(stop - 1), total(stop)
        if a is None or b is None:
            return None
        return b - a

    def check(delta, limit):
        if delta is None:
            return "open"
        return "pass" if delta < limit else "fail"

    return {
        "production": check(change("010", "made", 2025, 12), 0),
        "world_export": check(change("010", "export", 2025, 12), 1094120),
        "next_year": check(change("010", "made", 2026, 10), 471880),
    }
