"""Run with the pinned optional NumPy dependency. Test fitting and split isolation."""

from math import log

import numpy as np
from risk_data import Panel
from risk_predict import design, fit, forecast
from risk_rules import BLOCKS, PRIMARY


def check():
    train = np.array([[2, 4], [4, 4], [6, 4], [8, 4]])
    x, z, keep = design(train, np.array([[400, 0], [-400, 7]]))
    if keep.tolist() != [True, False] or z.tolist() != [[1, 4], [1, -4]]:
        raise ValueError("Test statistics leaked into standardization")
    y = np.array([0.0, 0.0, 0.0, 1.0])
    intercept, _ = fit(x[:, 0:1], y)
    if abs(intercept[0] - log(1 / 3)) > 1e-7:
        raise ValueError("Incorrect intercept penalty")
    data = {}
    events = set()
    for j, group in enumerate(BLOCKS):
        for yr in (2010, 2011, 2012, 2013, 2014, 2015, 2025):
            data[str(j), j, yr, group] = {"x": j + yr % 3}
            if yr in (2011, 2012):
                events.add((j, yr))

    def run(labels):
        panel = Panel(data, {endpoint: labels for endpoint in PRIMARY}, {})
        return forecast(panel, {"context": ["x"]})[0]

    first = run(events)
    changed = run(events | {(j, y) for j in range(5) for y in (2014, 2015, 2025)})
    if len(first) != 60 or first != changed:
        raise ValueError("Gap year or future labels affected the fit")
    second = run(events | {(0, 2010)})
    n = 0
    for key, p in first.items():
        if key[0] == "time_region" and key[3][1] == 0 and p != second[key]:
            raise ValueError("Omitted region affected its fit")
        n += int(p != second[key])
    if n == 0:
        raise ValueError("Training perturbation had no effect")
    print("60 forecasts unchanged after editing gap and future labels,", n, "moved in control")


if __name__ == "__main__":
    check()
