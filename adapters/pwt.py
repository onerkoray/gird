from . import sheet, table


def read(files, period):
    path = files[0]
    if path.suffix == ".zip":
        for n, r in enumerate(table(path), 2):
            if r["rgdpch"] not in ("", "na", "NA", "n/a", ".", "n.a."):
                yield (
                    "PWT_RGDPCH",
                    r["isocode"],
                    int(r["year"]),
                    r["rgdpch"],
                    f"csv:{n}:rgdpch",
                )
        return
    rows = sheet(path)
    h = next(rows)
    for n, row in enumerate(rows, 2):
        r = dict(zip(h, row))
        if not r["countrycode"]:
            continue
        for col in ("rgdpna", "pop"):
            if r[col] not in ("", None, "NA"):
                yield (
                    "PWT_" + col.upper(),
                    r["countrycode"],
                    int(r["year"]),
                    r[col],
                    f"Data!{n}:{col}",
                )
