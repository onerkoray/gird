"""Reconstruct all SQLite tables from the current release's Parquet package."""

import argparse
import hashlib
import json
import sqlite3
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent
DIMS = "area vintage signature metadata route archive catalog region exclusions quarantine un_reference reference_source release_clock reconciliations".split()


def identity(db):
    out = {}
    for table in [*DIMS, "obs", "quality"]:
        q = (
            "series,m49,yr,vid"
            if table in ("obs", "quality")
            else ",".join(
                str(i + 1)
                for i, _ in enumerate(db.execute("pragma table_info(" + table + ")"))
            )
        )
        h = hashlib.sha256()
        n = 0
        for row in db.execute(f"SELECT * FROM {table} ORDER BY {q}"):
            h.update(
                json.dumps(row, ensure_ascii=False, separators=(",", ":")).encode()
            )
            h.update(b"\n")
            n += 1
        out[table] = dict(rows=n, sha256=h.hexdigest())
    return out


def validate(db):
    expected = json.loads((ROOT / "identity.json").read_text())
    for key, v in identity(db).items():
        if expected.get(key) != v:
            raise ValueError("Logical digest mismatch for " + key)


def insert(db, table, paths):
    names = [row[1] for row in db.execute("pragma table_info(" + table + ")")]
    sql = f"insert into {table} values(" + ",".join("?" * len(names)) + ")"
    for p in paths:
        for batch in pq.ParquetFile(p).iter_batches(20000, columns=names):
            if batch.schema.names != names:
                raise ValueError("Unexpected columns in " + str(p))
            db.executemany(sql, zip(*(col.to_pylist() for col in batch.columns)))


def restore(root, out):
    tmp = out.with_suffix(".partial")
    if tmp.exists() or out.exists() or out == tmp:
        raise FileExistsError("Choose an unused output path")
    db = sqlite3.connect(tmp)
    try:
        db.execute("pragma foreign_keys=on")
        db.execute("pragma cache_size=-160000")
        for part in [
            "docs/base.sql",
            "schema.sql",
            "checkpoint.sql",
            "upgrade.sql",
            "macro.sql",
            "v8.sql",
            "v9.sql",
        ]:
            db.executescript((ROOT / part).read_text(encoding="utf8"))
        db.execute("drop index by_edition")
        for tab in DIMS:
            insert(db, tab, [root / "dimensions" / (tab + ".parquet")])
        insert(db, "obs", sorted((root / "facts").rglob("*.parquet")))
        insert(db, "quality", [root / "dimensions/quality.parquet"])
        db.execute("CREATE INDEX by_edition ON obs(vid,series,yr,m49)")
        db.commit()
        if db.execute("pragma foreign_key_check").fetchone() or db.execute(
            "pragma integrity_check"
        ).fetchone() != ("ok",):
            raise ValueError("Restoration failed")
        validate(db)
    finally:
        db.close()
    tmp.rename(out)
    print("Verified logical identity across all tables.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("parquet", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    restore(a.parquet, a.output)
