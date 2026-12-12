from . import table


def read(files, period):
    for n, r in enumerate(table(files[0], "summary.csv"), 2):
        for k in ("gini_disp", "gini_mkt"):
            if r[k] not in ("", "NA"):
                yield k, r["country"], int(r["year"]), r[k], f"summary.csv:{n}:{k}"
