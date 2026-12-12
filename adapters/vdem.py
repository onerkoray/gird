import math

from . import table


def read(files, period):
    path = files[0]
    keys = ["country_text_id", "year", "v2x_polyarchy", "v2x_libdem", "v2x_regime"]
    if path.suffix == ".zip":
        rows = ([r[k] for k in keys] for r in table(path))
    else:
        import pyreadr

        df = pyreadr.read_r(str(path))["vdem"][keys]
        rows = df.itertuples(index=False, name=None)
    for idx, (iso, year, *values) in enumerate(rows, 1):
        if int(year) < 1990:
            continue
        for key, x in zip(keys[2:], values):
            if x in ("", "NA", None) or math.isnan(float(x)):
                continue
            yield key, iso, int(year), x, f"record:{idx}:{key}"
