"""Portable fact partitions and small relational dimensions with round-trip validation."""

import json
import sqlite3
import sys
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq


def dump(cur, path):
    cols = [v[0] for v in cur.description]
    path.parent.mkdir(exist_ok=True, parents=True)
    n = 0
    with_writer = None
    try:
        while rows := cur.fetchmany(50000):
            t = pa.Table.from_arrays([pa.array(x) for x in zip(*rows)], names=cols)
            if not with_writer:
                with_writer = pq.ParquetWriter(
                    path, t.schema, compression="zstd", compression_level=8
                )
            with_writer.write_table(t)
            n += len(rows)
    finally:
        if with_writer:
            with_writer.close()
    if not n:
        raise ValueError(path)
    pf = pq.ParquetFile(path)
    if pf.metadata.num_rows != n:
        raise ValueError("Row count mismatch")
    return n


def export(db, root):
    root.mkdir(parents=True, exist_ok=False)
    counts = {}
    for name in "vintage area signature metadata catalog route region exclusions quarantine archive un_reference reference_source quality release_clock reconciliations".split():
        counts[name] = dump(
            db.execute("select * from " + name), root / "dimensions" / f"{name}.parquet"
        )
    total = 0
    for s, d, p in db.execute(
        "select series,domain,producer from catalog order by series"
    ):
        q = """select o.*,a.iso,v.label,v.period,v.family,o.nano/1e9 as value,json_extract(t.flags,'$.Units') unit,c.channel,c.mechanism,c.policy,coalesce(q.reason,'') quality_hold
        from obs o join area a using(m49) join vintage v on o.vid=v.id join signature t on o.sig=t.id join catalog c using(series) left join quality q using(series,m49,yr,vid)
        where o.series=? order by o.m49,o.yr,o.vid"""
        path = root / "facts" / f"domain={d}" / f"producer={p}" / (s + ".parquet")
        n = dump(db.execute(q, (s,)), path)
        cur = db.execute(q, (s,))
        for batch in pq.ParquetFile(path).iter_batches(25000):
            expected = cur.fetchmany(batch.num_rows)
            if expected != list(zip(*(b.to_pylist() for b in batch.columns))):
                raise ValueError("Round-trip mismatch: " + s)
        if cur.fetchone():
            raise ValueError(s)
        counts[s] = n
        total += n
        print(s, n, flush=True)
    if total != db.execute("select count(*) from obs").fetchone()[0]:
        raise ValueError(total)
    (root / "counts.json").write_text(json.dumps(counts, indent=2) + "\n")


if __name__ == "__main__":
    export(
        sqlite3.connect(Path(sys.argv[1]).resolve().as_uri() + "?mode=ro", uri=True),
        Path(sys.argv[2]),
    )
