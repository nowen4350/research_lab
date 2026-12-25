"""Production, sales and stocks by physical product in Thailand. No destination link."""

import calendar
import json
import re

from factory_rules import decide

LABELS = {
    "010": "เครื่องปรับอากาศแบบแยกส่วน คอนเดนซิ่งยูนิต",
    "020": "เครื่องปรับอากาศแบบแยกส่วน แฟนคอยล์ยูนิต",
    "030": "คอมเพรสเซอร์",
    "040": "เครื่องปรับอากาศแบบหน้าต่าง",
}
FIELDS = {
    "การผลิต": "made",
    "การจำหน่ายในประเทศ": "domestic",
    "การจำหน่ายส่งออก": "export",
    "สินค้าคงคลังปลายเดือน": "closing",
}
MONTHS = {calendar.month_abbr[m].upper(): m for m in range(1, 13)}


def chart(rows, code):
    observations = {}
    for row in rows:
        field = FIELDS[row["SeriesName"]]
        expected = f"{LABELS[code]} (28191 : {code})"
        valid = row["SeriesYAixTitle"] == "เครื่อง" and row["SeriesTitle"].endswith(expected)
        for p in row["SeriesData"].split(":"):
            stamp, value = p.split("=")
            name, year = stamp.split("-")
            key = code, field, 2500 + int(year) - 543, MONTHS[name]
            observations[key] = (
                int(value)
                if valid and key not in observations and re.fullmatch("[0-9]+", value)
                else None
            )
    return observations


def read(root):
    data = {}
    for code in LABELS:
        file = root / f"oie-{code}-2023-2026-10.json"
        data.update(chart(json.loads(json.loads(file.read_bytes())["d"]), code))
    return data


def between(data, code, y, end):
    def amounts(m):
        return {k: data.get((code, k, y, m)) for k in FIELDS.values()}

    rows = [amounts(m) for m in range(1, end + 1)]
    start = data.get((code, "closing", y - 1, 12))
    if start is None or any(None in x.values() for x in rows):
        return None
    made, domestic, export = [sum(x[k] for x in rows) for k in ("made", "domestic", "export")]
    residuals = []
    opening = start
    for x in rows:
        residuals.append(opening + x["made"] - x["domestic"] - x["export"] - x["closing"])
        opening = x["closing"]
    return {
        "opening": start,
        "closing": opening,
        "made": made,
        "domestic": domestic,
        "export": export,
        "draw": start - opening,
        "unassigned": sum(residuals),
        "monthly_unassigned_abs": sum(map(abs, residuals)),
        "peak_month": max(x["made"] for x in rows),
    }


def changes(before, after):
    if before is None or after is None:
        return None
    d = {k: after[k] - before[k] for k in ("made", "domestic", "export", "draw", "unassigned")}
    if d["made"] + d["draw"] != d["domestic"] + d["export"] + d["unassigned"]:
        raise AssertionError("Stock identity")
    return d


def run(root):
    data = read(root)
    tables = {}
    for code in LABELS:
        values = {}
        for year, end in [(2024, 12), (2025, 12), (2025, 10), (2026, 10)]:
            values[f"{year}-{end:02d}"] = between(data, code, year, end)
        for period in ("2025-12", "2026-10"):
            prior = str(int(period[:4]) - 1) + period[4:]
            values["change_" + period] = changes(values[prior], values[period])
        tables[code] = values
    return {"decisions": decide(data), "observations": len(data), "products": tables}
