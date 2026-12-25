"""Monthly import replacement. One integer unit is one recorded customs item."""

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

from disruption import COMPRESSOR, EQUIPMENT

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Shock:
    loss: int = 0  # percent of remaining arrivals lost
    thai: int = 0  # percent of Thai arrivals unavailable through a separate input channel
    nested: bool = False  # maximize overlap of those two problems
    stock: int = 0  # opening items
    extra: int = 0  # percent extra from surviving sources after ramp
    lag: int = 0  # whole months without expanded supply
    ramp: int = 1  # expansion steps
    demand: int = 1  # multiplier on all ordered replacement imports
    contract: int = 0  # additional ready domestic items per month, after lag

    def __post_init__(self):
        fields = (
            self.loss,
            self.thai,
            self.stock,
            self.extra,
            self.lag,
            self.ramp,
            self.demand,
            self.contract,
        )
        if any(type(i) is not int or i < 0 for i in fields) or min(self.ramp, self.demand) == 0:
            raise ValueError("Expected integer units, months, multiplier and percentages")
        if max(self.loss, self.thai) > 100 or type(self.nested) is not bool:
            raise ValueError("Invalid share or overlap")


def surviving(total, china, thai, s):
    """Tight endpoints without assuming independent failures."""
    if any(type(i) is not int or i < 0 for i in [total, china, thai]) or china + thai > total:
        raise ValueError("Use distinct sources of the same total")
    b = total - china
    p = s.loss * b // 100
    q = s.thai * thai // 100
    common = min(p, q) if s.nested else max(0, p + q - b)
    return b - (p + q - common)


def balance(orders, arrivals, stock):
    """Extra receipts bank. An order missed today cannot count as met on time later."""
    if not orders or type(stock) is not int or stock < 0:
        raise ValueError("Nonempty horizon and nonnegative opening balance required")
    bank = stock
    peak = wanted = received = missed = 0
    monthly = []
    backlog = []
    for d, r in zip(orders, arrivals, strict=True):
        if type(d) is not int or type(r) is not int or d < 0 or r < 0:
            raise ValueError("Use nonnegative integer flows")
        wanted += d
        received += r
        peak = max(peak, wanted - received)
        loss = max(0, d - r - bank)
        bank += r - d + loss
        missed += loss
        monthly.append(loss)
        backlog.append(max(0, wanted - received - stock))
        if missed != max(0, peak - stock) or bank != stock + received - wanted + missed:
            raise AssertionError("Prefix or stock balance failed")
    return {
        "orders": wanted,
        "arrivals": received,
        "stock": stock,
        "required_opening": peak,
        "missed": missed,
        "closing": bank,
        "backlog_if_deferred": backlog[-1],
        "peak_backlog_if_deferred": max(backlog),
        "monthly_missed": monthly,
        "served_pct": round(100 * (wanted - missed) / wanted, 4) if wanted else None,
    }


def minimum_contract(orders, arrivals, stock, lag):
    """Smallest whole new deliveries per month after lag to meet every deadline."""
    amount = 0
    gap = -stock
    for m, (d, r) in enumerate(zip(orders, arrivals, strict=True), 1):
        gap += d - r
        if m <= lag:
            if gap > 0:
                return None
        else:
            amount = max(amount, -(-gap // (m - lag)))
    return amount


def path(rows, s):
    orders = []
    shipments = []
    for m, row in enumerate(rows, 1):
        b = surviving(*row, s)
        extra = b * s.extra * max(0, min(m - s.lag, s.ramp)) // (100 * s.ramp)
        shipments.append(b + extra + (s.contract if m > s.lag else 0))
        orders.append(row[0] * s.demand)
    result = balance(orders, shipments, s.stock)
    result["extra_contract_per_month_after_lag"] = minimum_contract(
        orders, shipments, s.stock, s.lag
    )
    return result


def cases(rows):
    average = sum(c for _, c, _ in rows) // len(rows)
    return {
        "direct": Shock(),
        "add_25": Shock(loss=25),
        "add_50": Shock(loss=50),
        "plus_thai_25_min_overlap": Shock(loss=25, thai=25),
        "plus_thai_25_max_overlap": Shock(loss=25, thai=25, nested=True),
        "expand_25_now": Shock(extra=25),
        "expand_25_march": Shock(extra=25, lag=2),
        "expand_25_late": Shock(extra=25, lag=3, ramp=3),
        "one_month": Shock(stock=average),
        "three_months": Shock(stock=3 * average),
        "three_and_expand": Shock(stock=3 * average, extra=25, lag=3, ramp=3),
        "spill_and_expand": Shock(loss=25, stock=3 * average, extra=25, lag=3, ramp=3),
        "double": Shock(demand=2),
        "double_and_spill": Shock(loss=25, demand=2),
    }


def compact(rows):
    sample = cases(rows)
    results = {k: path(rows, s) for k, s in sample.items()}
    for k, v in results.items():
        if k not in (
            "direct",
            "expand_25_now",
            "expand_25_march",
            "expand_25_late",
            "three_and_expand",
        ):
            del v["monthly_missed"]
        ratio = v["orders"] / v["arrivals"] if v["arrivals"] else None
        if k in ("direct", "double", "double_and_spill"):
            v["aggregate_multiple_without_stock"] = round(ratio, 6) if ratio is not None else None
    return results


def select(monthly, year, n=10):
    rows = [monthly[f"{year}{m:02d}"] for m in range(1, n + 1)]
    if any(None in row for row in rows):
        raise ValueError("Missing quantity")
    return rows


def run(goods):
    out = {}
    for code in (EQUIPMENT, COMPRESSOR):
        monthly = goods["monthly"][code]
        out[code] = {str(y): compact(select(monthly, y)) for y in [2025, 2026]}
    calendar = select(goods["monthly"][EQUIPMENT], 2025, 12)
    out["rotations"] = dict()
    for m in range(12):
        rows = calendar[m:] + calendar[:m]
        s = Shock(extra=25, lag=3, ramp=3)
        t = path(rows, s)
        out["rotations"][str(m + 1)] = {
            k: t[k] for k in ("arrivals", "required_opening", "backlog_if_deferred")
        }
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--year", type=int, choices=(2025, 2026), default=2026)
    p.add_argument("--product", choices=(EQUIPMENT, COMPRESSOR), default=EQUIPMENT)
    p.add_argument("--nested", action="store_true", help="maximum overlap of losses")
    for name in ("loss", "thai", "stock", "lag", "ramp", "extra", "demand", "contract"):
        p.add_argument("--" + name, type=int, default=getattr(Shock(), name))
    a = vars(p.parse_args())
    series = json.loads((HERE / "disruption.json").read_bytes())["goods"]["monthly"]
    rows = select(series[a.pop("product")], a.pop("year"))
    print(json.dumps(path(rows, Shock(**a)), indent=2))


if __name__ == "__main__":
    main()
