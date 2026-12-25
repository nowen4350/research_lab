"""Eurostat FIGARO industry-by-industry. See economy.md for the units and assumptions."""

from dataclasses import dataclass

import duckdb
import numpy as np

DEMAND = ["P3_S13", "P3_S14", "P3_S15", "P51G"]
STOCK = "P5M"
PRIMARY = ["D1", "D21X31", "D29X39", "B2A3G", "OP_RES", "OP_NRES"]


@dataclass
class Network:
    areas: list
    sectors: list
    z: np.ndarray  # source, product, destination, using sector
    final: np.ndarray  # source, product, destination, consumer
    inventory: np.ndarray  # signed inventory change and valuables
    other: np.ndarray  # primary rows, destination, using sector

    def __post_init__(self):
        self.c = len(self.areas)
        self.s = len(self.sectors)
        self.n = self.c * self.s
        assert self.z.shape == (self.c, self.s, self.c, self.s)
        assert self.final.shape == (self.c, self.s, self.c, len(DEMAND))
        assert self.inventory.shape == (self.c, self.s, self.c)
        if np.min(self.z) < 0 or np.min(self.final) < 0:
            raise ValueError("Unexpected negative intermediate or final demand")
        self.goods = np.array([i[0] in "ABC" for i in self.sectors], bool)
        self.trade = self.z.sum(axis=3) + self.final.sum(axis=3)
        self.output = self.trade.sum(axis=2)
        self.use = self.z.sum(axis=0).transpose(1, 0, 2)
        self.demand = self.final.sum(axis=(0, 3)).T
        self.active = self.output > 0

    def audit(self):
        # Supply at basic prices, including P5M, should match the use columns.
        reported = self.output + self.inventory.sum(axis=2)
        cost = self.use.sum(axis=1)
        errors = reported - cost - self.other.sum(axis=0)
        return {
            "areas": self.c,
            "sectors": self.s,
            "positions": self.n,
            "zero_output": int((~self.active).sum()),
            "nonzero_inputs": int((self.z > 0).sum()),
            "cost_above_gross": int((cost > self.output + 0.001).sum()),
            "renormalized_ppm": round(
                np.maximum(cost - self.output, 0).sum() / self.output.sum() * 1e6, 4
            ),
            "p5m_pct_gross": round(self.inventory.sum() / reported.sum() * 100, 4),
            "p5m_absolute_pct_gross": round(np.abs(self.inventory).sum() / reported.sum() * 100, 4),
            "balance_error_max_million": round(float(abs(errors).max()), 4),
            "balance_error_net_million": round(float(errors.sum()), 4),
            "final_pct": round(self.demand.sum() / self.output.sum() * 100, 4),
        }

    def positions(self, country):
        i = self.areas.index(country)
        return slice(i * self.s, (i + 1) * self.s)

    def ratios(self):
        # Use a fixed-price cost share for random backward tracing.
        # Gross here is a positive use total without changes in inventories.
        # Eleven positions in 2024 spend more on intermediates than that total.
        z = self.z.reshape((self.n, self.n))
        base = np.maximum(z.sum(axis=0), self.output.ravel())
        return np.divide(z, base, out=np.zeros_like(z), where=base > 0)


def read(path, years):
    """Decode once. Collapse no input or geography. Validate the full key space."""
    db = duckdb.connect(config={"threads": 3, "memory_limit": "4GB"})
    header = open_header(path)
    if header != [r"freq,ind_use,ind_ava,c_dest,unit,c_orig\TIME_PERIOD", "2022", "2023", "2024"]:
        raise ValueError(header)
    db.execute(
        """
        create table flows as select
            split_part(line, ',',1) as frequency, split_part(line, ',',2) as buyer,
            split_part(line, ',',3) as item, split_part(line, ',',4) as dst,
            split_part(line, ',',5) as unit, split_part(line, ',',6) as src,
            y2022,y2023,y2024
        from read_csv(?,header=true,delim='\t',
        columns={'line':'varchar','y2022':'double','y2023':'double','y2024':'double'})
        """,
        [str(path)],
    )

    def column_values(col):
        return [v for (v,) in db.execute(f"select distinct {col} from flows order by 1").fetchall()]

    areas = column_values("dst")
    sectors = sorted(set(column_values("buyer")) - set(DEMAND + [STOCK]))
    if (len(areas), len(sectors)) != (50, 64) or set(areas + ["DOM"]) != set(column_values("src")):
        raise ValueError("Check geographies and industries")
    if column_values("frequency") != ["A"] or column_values("unit") != ["MIO_EUR"]:
        raise ValueError("Source unit or frequency changed")
    if set(column_values("item")) != set(sectors + PRIMARY):
        raise ValueError("Input classification changed")
    cells = db.execute(
        """select count(*), count(distinct(src,item,dst,buyer)),
       count(y2022),count(y2023),count(y2024),count_if((src='DOM')!=(item in ?)),
       count_if(round(y2022,3)!=y2022 or round(y2023,3)!=y2023 or round(y2024,3)!=y2024)
       from flows""",
        [PRIMARY],
    ).fetchone()
    if cells != (11060700,) * 5 + (0, 0):
        raise ValueError(f"Unexpected coverage: {cells}")
    buyers = sectors + DEMAND + [STOCK]
    for name, labels in [("origin", areas), ("product", sectors), ("uses", buyers)]:
        db.execute(
            f"create table {name} as select unnest(?) as label,generate_subscripts(?,1)-1 as id",
            [labels, labels],
        )
    db.execute("""create table parts as
        select (((a.id*64+b.id)*50+d.id)*69+e.id)::integer as k,y2022,y2023,y2024
        from flows f join origin a on f.src=a.label join product b on f.item=b.label
            join origin d on f.dst=d.label join uses e on f.buyer=e.label""")
    if db.execute("select count(*) from parts").fetchone()[0] != 11040000:
        raise ValueError("Out of order")
    for year in years:
        if year not in (2022, 2023, 2024):
            raise ValueError(year)
        packed = db.execute(f"select k,y{year} as v from parts").fetchnumpy()
        block = np.empty(11040000)
        block[packed["k"]] = packed["v"]
        del packed
        block = block.reshape(50, 64, 50, 69)
        basic = np.zeros((len(PRIMARY), 50, 64))
        for k, i, j, v in db.execute(f"""select item,d.id,e.id,y{year} from flows f
          join origin d on f.dst=d.label join product e on f.buyer=e.label
          where f.src='DOM'""").fetchall():
            basic[PRIMARY.index(k), i, j] = v
        yield (
            year,
            Network(
                areas,
                sectors,
                np.ascontiguousarray(block[:, :, :, :64]),
                block[:, :, :, 64:68].copy(),
                block[:, :, :, -1].copy(),
                basic,
            ),
        )
    db.close()


def open_header(path):
    import gzip

    with gzip.open(path, "rt", encoding="utf-8-sig") as stream:
        return [x.strip() for x in next(stream).split("\t")]
