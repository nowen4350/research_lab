"""Precommit the sign and two distinct coverage tests on the exporter side."""


def classify(reported, world, us_growth=2188240):
    results = {"mirror": "open", "growth": "open"}
    if reported is None:
        return results
    if us_growth <= 0:
        raise ValueError("Missing US import comparison")
    results["mirror"] = "pass" if abs(reported - us_growth) * 5 <= us_growth else "fail"
    if world is not None and reported > 0:
        results["growth"] = "pass" if world * 2 >= reported else "fail"
    return results
