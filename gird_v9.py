"""Version 9: add ILO modelled-estimate snapshots (DBnomics git archive) to the version 8 snapshot.

  python gird_v9.py ../data/gird.sqlite ../inputs-v9 --upgrade-to new.sqlite   build from the locked 0.8 file
  python gird_v9.py new.sqlite ../inputs-v9                                     replay all new files against a v9 file
"""

from adapters import ilo
from extension import Extension, cli

LOCK = "fa13cb06dad302831a4b137efc6454b182051c50b90a3011d430d81680a4d946"


def profile(fam, series):
    return ("labour", "ILO", "C", "primary", "PERCENT", "within_track")


V9 = Extension("v9.json", "v9.sql", LOCK, {"ILO": ilo.read}, profile, earlier_sql=("v8.sql",))

if __name__ == "__main__":
    cli(V9, __doc__)
