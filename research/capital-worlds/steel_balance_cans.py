"""Stress constant steel per can with two contradictory EPA vintages.

Only ratios of the generation figures enter. These estimates reuse shipments.
They cannot independently validate consumption, use of stock, or a shortage.
"""

from fractions import Fraction as F

from steel_balance_mix import rounded
from steel_balance_sources import number, pages, readings, require
from trade_forecast_data import check


def generations(folder):
    method = pages(folder / "epamethod.pdf")
    require(method(1), "April 2014")
    require(
        method(28),
        "domestic can makers",
        "American Iron and Steel",
        "Assumes that the percent of total imported",
        "is equal to the percent of",
    )
    require(
        method(29),
        "conversion loss factor of 12.5 percent",
        "loss of cans by product filler (1 percent)",
    )
    editions = [pages(folder / f"epatab{edition}.pdf") for edition in (14, 15, 17)]
    first = []
    for get, y, cover in zip(
        editions, (2014, 2015, 2016), ("December 2016", "July 2018", "November 2019"), strict=True
    ):
        require(get(1), cover)
        text = get(13 if y == 2016 else 11)
        require(
            text,
            f"Metal Products in MSW, {y}",
            "thousands of tons and percent of generation",
            "Steel Cans",
        )

        def quantity(label, text=text):
            return number(readings(text, label, 5, str)[0])

        first.append(quantity("Cans"))
        check(
            first[-1] + quantity("Other Steel Packaging") == quantity("Total Steel Packaging"),
            "EPA packaging total",
        )
    latest = []
    for get, p, size in ((editions[1], 33, 9), (editions[2], 39, 10)):
        history = get(p)
        require(
            history, "Table 22", "Products Generated", "Steel Packaging", "Beer and Soft Drink Cans"
        )
        steel = history.split("Steel Packaging")[1].split("Other Steel")[0]
        latest.append(readings(steel, "Cans", size))
    require(editions[1](33), "2010 2014 2015")
    require(editions[2](39), "2015 53,940 2016 56,090 2017")
    check(
        latest[0][-1] == first[1] and latest[1][-3:-1] == first[1:] and first[0] != latest[0][-2],
        "Revisit cross-vintage comparison",
    )
    return first, [latest[0][-2], *first[1:]]


def scaled(levels, counts, error=0):
    """Anchor the entire tonnage requirement to a separate index, no stock in the base flow."""
    a, b, c = levels
    p, q, r = counts
    check(min(a, b, c) > 0 and min(p, q, r) > abs(error), "Missing proxy levels")
    first = F(a * (q - error), p + error) - b
    second = F(a * (r - error), p + error) - c
    return first, max(0, first, first + second)


def compare(folder, levels, units):
    earlier, updated = generations(folder)
    supply = [levels[i] for i in (2014, 2015, 2016)]

    def min_change(error):
        # Give every can category the fastest decline compatible with rounding.
        return min((F(x) - error) / (F(units[2014][k]) + error) for k, x in units[2015].items())

    def stress(data):
        start, following, _ = data
        g, opening = scaled(supply, data)
        return {
            "generation_change_pct": rounded(100 * (F(following, start) - 1)),
            "signed_year_one_gap_st": rounded(g),
            "required_opening_st": rounded(opening),
            "required_opening_if_nearest_10000_st": [
                rounded(scaled(supply, data, d)[1]) for d in (5, -5)
            ],
        }

    # Under constant loadings, the generation ratio must be a convex
    # combination of the unit ratios, if those sources count the same cans.
    a, b, _ = updated
    floor = min_change(0)
    low = min_change(F(1, 2))
    return {
        "generation_thousand_tons_2014_to_2016": {
            "as_first_printed": earlier,
            "revised_base": updated,
        },
        "as_first_printed": stress(earlier),
        "revised_base": stress(updated),
        "fastest_cmi_drop_pct": rounded(100 * (1 - floor)),
        "min_loading_cut_pct_if_same_cans": rounded(100 * max(0, 1 - F(b, a) / floor)),
        "min_cut_pct_with_favorable_rounding": rounded(100 * max(0, 1 - F(b + 5, a - 5) / low)),
    }
