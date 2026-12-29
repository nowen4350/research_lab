"""Source-specific soybean balances. Keep publishers' clocks and scopes separate."""

import csv
import html
import re
from collections import defaultdict
from decimal import Decimal
from io import TextIOWrapper
from typing import NamedTuple
from zipfile import ZipFile

from openpyxl import load_workbook
from pypdf import PdfReader
from soy_routes import require

Amount = int | Decimal


class Book(NamedTuple):
    production: Amount
    imports: Amount
    use: Amount
    crush: Amount
    exports: Amount
    net: Amount
    opening: Amount | None = None

    def check(self):
        require(min(self[:5]) >= 0 and self.use >= self.crush, "Supply or use scope")
        require(
            self.production + self.imports == self.use + self.exports + self.net,
            "Unbalanced supply",
        )
        if self.opening is not None:
            require(self.opening >= 0 and self.opening + self.net >= 0, "Negative stocks")
        return self


def consecutive(a, b):
    a.check()
    b.check()
    if a.opening is not None:
        require(a.opening + a.net == b.opening, "Stock continuity")
    return a, b


def psd(folder):
    pdf = PdfReader(folder / "oil.pdf")
    for i, area, clock, year in (
        (30, "Brazil", "Jan-Dec", "January 2012 - December 2012"),
        (31, "Argentina", "Apr-Mar", "April 2012 - March 2013"),
    ):
        text = " ".join(pdf.pages[i].extract_text().split())
        require(
            all(x in text for x in (area, clock, year, "2011/12 MY", "December 2026")), "Local year"
        )
    data = defaultdict(dict)
    with ZipFile(folder / "psd.zip") as z, z.open("psd_oilseeds.csv") as f:
        need = (
            "Beginning Stocks",
            "Production",
            "Imports",
            "Domestic Consumption",
            "Crush",
            "Exports",
            "Ending Stocks",
        )
        for row in csv.DictReader(TextIOWrapper(f, encoding="utf-8-sig")):
            c = row["Country_Code"]
            if c not in {"BR", "AR", "CH", "US"}:
                continue
            local = c in {"BR", "AR"}
            y = int(row["Market_Year"]) + int(local)
            k = row["Attribute_Description"]
            if (
                y not in (2017, 2018, 2024, 2025)
                or k not in need
                or row["Commodity_Code"] != ("2222001" if local else "2222000")
            ):
                continue
            require(
                row["Commodity_Description"] == "Oilseed, Soybean" + (" (Local)" if local else "")
                and row["Unit_Description"] == "(1000 MT)"
                and k not in data[c, y],
                "PSD unit or duplicate",
            )
            value = Decimal(row["Value"]) * 1000
            require(int(value) == value, "PSD rounding")
            data[c, y][k] = int(value)
    out = {}
    for (c, y), v in data.items():
        a, p, m, u, q, x, b = [v[k] for k in need]
        out[c, y] = Book(p, m, u, q, x, b - a, a).check()
    require(len(out) == 16, "PSD coverage")
    return out


def conab(folder, *, january=False):
    """Grain only. Workbook estimates use the December 31 carryover."""
    name, issue = ("conab-jan", "janeiro") if january else ("conab-dec", "dezembro")
    w = load_workbook(folder / f"{name}.xlsx", read_only=True, data_only=True)
    try:
        rows = {
            i: [x for x in row if x is not None]
            for i, row in enumerate(w["Suprimento - Soja"].values, 1)
        }
    finally:
        w.close()
    require(
        rows[7] == ["1. Soja em grão"]
        and f"{issue}/2026" in rows[29][0]
        and "31 de Dezembro" in rows[30][0],
        "CONAB clock",
    )
    keys = [
        "Estoque Inicial",
        "Produção",
        "Importação",
        "Sementes/Outros",
        "Exportação",
        "Processamento",
        "Estoque Final",
    ]
    for n, k in enumerate(keys, 8):
        require(rows[n][0].endswith(k), "CONAB line")

    def year(label):
        col = rows[6].index(label) + 1
        a, p, m, f, x, q, b = [Decimal(round(rows[n][col] * 10**6)) / 1000 for n in range(8, 15)]
        return Book(p, m, f + q, q, x, b - a, a)

    return consecutive(year("2023/24"), year("2024/25"))


def casde(folder):
    """Chinese supply residuals. No starting or ending stock levels inferred."""
    old = []
    with (folder / "casde42-extract.csv").open() as f:
        next(f)
        for y, r in zip(("2017/18", "2018/19"), csv.DictReader(f), strict=True):
            require(r.pop("year") == y, "Earlier CASDE year")
            p, m, u, q, food, seed, other, x, z = [
                int(r[k]) * 10000
                for k in (
                    "production",
                    "imports",
                    "use",
                    "crush",
                    "food",
                    "seed",
                    "loss_other",
                    "exports",
                    "change",
                )
            ]
            require(q + food + seed + other == u, "Earlier use balance")
            old.append(Book(p, m, u, q, x, z).check())
    require("CASDE-No.126" in (folder / "casde-dec.html").read_text(), "MARA issue")
    text = PdfReader(folder / "casde-dec.pdf").pages[6].extract_text()
    require(
        all(
            t in re.sub(r"\s", "", text)
            for t in (
                "中国大豆供需平衡表",
                "2024/252025/26（12月估计）",
                "万吨（10000tons）",
                "大豆市场年度为当年10月至下年9月",
            )
        ),
        "CASDE scope",
    )

    def entry(i):
        def line(label):
            (value,) = [s.split()[i] for s in text.splitlines() if s.startswith(label + " ")]
            return int(value) * 10000

        p, m, u, q, x, z = map(line, ["产量", "进口", "消费", "压榨消费", "出口", "结余变化"])
        require(
            u == q + sum(map(line, ["食用消费", "种子用量", "损耗及其它"])), "CASDE consumption"
        )
        return Book(p, m, u, q, x, z).check()

    return old, [entry(1), entry(2)]


def post(folder):
    """Beijing staff assessment, November 2026. Use only the New Post columns."""
    r = PdfReader(folder / "gain-nov.pdf")
    t = " ".join(r.pages[16].extract_text().split())
    require(
        "Table 5. China: Soybeans" in t
        and "Market Year Begins Oct 2024 Oct 2025" in t
        and t.count("USDA Official New Post") == 3,
        "Post scope",
    )

    def estimate(i):
        def line(label):
            values = t.split(label + " (1000 MT) ")[1].split()
            return int(values[i].replace(",", "")) * 1000

        a, p, m, u, q, x, b = map(
            line,
            (
                "Beginning Stocks",
                "Production",
                "MY Imports",
                "Total Dom. Cons.",
                "Crush",
                "MY Exports",
                "Ending Stocks",
            ),
        )
        return Book(p, m, u, q, x, b - a, a)

    report = " ".join((r.pages[11].extract_text() + r.pages[12].extract_text()).split())
    require(
        all(
            term in report
            for term in (
                "December 11, 2025",
                "7.2 MMT",
                "October 20, 2026",
                "4.7 MMT",
                "Chart 9.",
                "Brazil United States Argentina Other",
            )
        ),
        "Auction or chart",
    )
    labels = report.split("Chart 9.")[1].split("56.5 55.3 ")
    require(len(labels) == 2, "Origin chart")
    values = [int(Decimal(s) * 10**6) for s in labels[1].split()[:16]]
    return consecutive(estimate(1), estimate(3)), [values[3] - values[2], values[9] - values[8]]


def warehouses(folder):
    lookup = {
        "2016_2": 24,
        "2017_2": 26,
        "2018_2": 25,
        "2023_2": 35,
        "2024_1": 34,
        "2024_2": 34,
        "2025_1": 35,
        "2025_2": 38,
    }
    out = {}
    crop = []
    for label, page in lookup.items():
        pdf = PdfReader(folder / f"ibge-{label}.pdf")
        t = pdf.pages[page - 1].extract_text()
        stamp = ("30/06/" if label.endswith("1") else "31/12/") + label[:4]
        require(
            "estoque declarado" in t and stamp in t and "(t)" in t and "Semente de Soja" in t,
            "Warehouse date or unit",
        )
        (fields,) = [
            s.strip().split("grão)")[1].split()
            for s in t.splitlines()
            if s.strip().startswith("Soja (em grão)")
        ]
        # Printed groups of three digits. First field is municipalities, second is respondents.
        respondents = int("".join(fields[-5:-3]))
        mass = int("".join(fields[-3:]))
        require(1000 < respondents < 10000 and 10**6 <= mass < 10**8, "IBGE scale")
        out[label] = [respondents, mass]
        if label in {"2024_2", "2025_2"}:
            desc = " ".join(pdf.pages[6].extract_text().split())
            require("2.000 m3 ou 1.200 t" in desc, "Survey scope")
            text = " ".join(pdf.pages[20 if label == "2024_2" else 22].extract_text().split())
            token = "145,0" if label == "2024_2" else "166,1"
            require(
                f"{token} milhões de toneladas" in text
                and "(LSPA) de dezembro de " + label[:4] in text,
                "LSPA reference",
            )
            crop.append(int(token.replace(",", "")) * 100000)
    return out, crop


def mills(folder):
    """Reposted monitoring estimates, not a national stock census."""
    out = {}
    for tag in ("0307", "0328", "0425", "0905", "1226"):
        raw = (folder / f"mill-{tag}.html").read_text()
        s = re.sub(r"\s", "", html.unescape(re.sub(r"<[^>]*>", "", raw)))
        stamp = f"{int(tag[:2])}月{int(tag[2:])}日"
        m = re.search(
            stamp + r"，全国主要油厂进口大豆库存(\d+)万吨.{0,60}?同比(回升|下降|上升)(\d+)万吨", s
        )
        require("2025-" in s and m, "Mill date or stock")
        out[tag] = [int(m[1]) * 10000, (-1 if m[2] == "下降" else 1) * int(m[3]) * 10000]
    return out
