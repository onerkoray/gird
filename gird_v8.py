"""Version 8: add WDI Database Archives and PRIMAP-hist to the version 7 snapshot.

  python gird_v8.py ../data/gird.sqlite ../inputs-v8 --upgrade-to new.sqlite   build from the locked v0.7 file
  python gird_v8.py new.sqlite ../inputs-v8                                     replay all new files against a v8 file
"""

from adapters import primap, wdi
from extension import Extension, cli
from v8_selection import WDI, gird_series

LOCK = "b522315978b3ba622b8b77e4650d941479ab6a5be5d62f6da35ae79acf810553"


def profile(fam, series):
    if fam == "WDI":
        code = next(c for c in WDI if gird_series(c) == series)
        domain, producer, mechanism, channel, policy, unit = WDI[code]
        return (domain, producer, mechanism, channel, unit, policy)
    return ("climate", "PRIMAP", "C", "primary", "GG_PER_YEAR", "within_track")


V8 = Extension("v8.json", "v8.sql", LOCK, {"WDI": wdi.read, "PRIMAP": primap.read}, profile)

if __name__ == "__main__":
    cli(V8, __doc__)
