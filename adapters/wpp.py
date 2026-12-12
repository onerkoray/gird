import csv
from collections import defaultdict
from decimal import Decimal


def read(files, period):
    if len(files) == 2:
        totals = defaultdict(dict)
        for path in files:
            with path.open(encoding="utf-8-sig") as f:
                for row in csv.DictReader(f, delimiter="\t"):
                    for y, x in row.items():
                        if y.isdigit() and 1990 <= int(y) <= min(int(period), 2015):
                            a = totals[int(row["country_code"]), int(y)]
                            k = path.stem[-1], row["age"]
                            if k in a:
                                raise ValueError(k)
                            a[k] = Decimal(x)
        for (m, y), a in totals.items():
            if len(a) != 42:
                raise ValueError((m, y))
            yield "WPP_MID", m, y, sum(a.values()) / 1000, f"{m}:{y}:M+F:21 groups"
    else:
        import pyreadr

        t = pyreadr.read_r(str(files[0]))["popAge1dt"]
        if t.duplicated(["country_code", "year", "age"]).any():
            raise ValueError("Repeated age")
        g = t.groupby(["country_code", "year"]).agg(
            count=("pop", "count"), total=("pop", "sum")
        )
        for (m, y), n, x in g.itertuples():
            if n != 101:
                raise ValueError((m, y, n))
            if 1950 <= int(y) + 1 < int(period):
                yield (
                    "WPP_JAN",
                    int(m),
                    int(y) + 1,
                    round(x / 1000, 6),
                    f"popAge1dt:{int(m)}:{int(y)}:0-100",
                )
