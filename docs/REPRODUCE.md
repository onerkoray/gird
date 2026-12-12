# Reproduction routes

Run commands from the source directory with Python 3.12 and the pinned dependencies. Use a fresh output name. The short route in README.md reconstructs the whole database from the current Parquet archive. No prior release is needed for that route.

## Historical acquisition for version 6

Extract the unmodified GIRD-Data-0.5.0 release next to the source directory. The cold build needs curl and access to the original publishers. The six UCDP event archives are processed locally. No event text, actor names or coordinates enter the panel.

~~~sh
python expand.py ../GIRD-Data-0.5.0/gird.sqlite raw rebuilt.sqlite --fetch
python analysis.py rebuilt.sqlite output/tables
python studies.py rebuilt.sqlite output/tables
python columnar.py rebuilt.sqlite output/parquet
~~~

The expansion uses 23 publisher files for 20 selected releases, including three auxiliary validation files. An offline build omits `--fetch` and supplies the cached files. No checksum is updated automatically. Original links can move or be replaced.

For historical maintenance, build.py reconstructs version 5 from GIRD-Data-0.4.0/research.sqlite and the 52 earlier input files. The exact file hash of the version 5 release is required for expand.py. Storage differences across SQLite builds may prevent interchange. The standalone restore path avoids this constraint.

## Audit the earlier estimates against publisher data

~~~sh
python audit_inputs.py audit_raw --fetch
python audit_sources.py ../data/gird.sqlite audit_raw local-audit.csv
~~~

The audit stages a separate selection of 23 original files. Compare the output against source_audit.csv in this folder. The readers check exact cell membership and numeric error bounds. They use raw worksheet XML for IDS, openpyxl for PWT and Calamine for IGME and WEO, independently of the production readers. JSON and CSV checks use separate logic. Coverage is selective. No external research team has certified this replay.

## Version 7 source replay

Run `python macro.py ../data/gird.sqlite ../inputs` to check all new files and replay the three adapters. The optional route from an original version 6 database uses `python macro.py prior.sqlite ../inputs --upgrade-to new.sqlite`. The SHA-256 check requires the original SQLite bytes. Use restore.py for a standalone rebuild from this release. The combined distribution includes processed history and earlier manifests. It includes raw inputs for the version 7 extension only.

## Version 8

The 0.8 distribution includes the version 8 database, its Parquet mirror, the WDI archive files and the version 7 inputs. PRIMAP-hist files are not redistributed; fetch_v8.py downloads them from Zenodo and checks the publisher's MD5 before v8.json checks the SHA-256.

~~~sh
python gird_v8.py ../data/gird.sqlite ../inputs-v8            # replay the version 8 rows (needs ../inputs-v8/primap)
python macro.py ../data/gird.sqlite ../inputs                 # replay the version 7 rows
python restore.py ../parquet rebuilt.sqlite                   # rebuild from Parquet; identity.json holds the version 8 digests
python verify.py ../data ../parquet
~~~

A cold build of version 8 starts from the locked 0.7 database (docs/identity-0.7.json lists its table digests): `python gird_v8.py GIRD-0.7.0/data/gird.sqlite ../inputs-v8 --upgrade-to new.sqlite`.

## Version 9

~~~sh
python fetch_v9.py ../inputs-v9                                      # ILO snapshots from the DBnomics git archive
python gird_v9.py ../data/gird.sqlite ../inputs-v9                   # replay the version 9 rows
python gird_v9.py GIRD-0.8.0/data/gird.sqlite ../inputs-v9 --upgrade-to new.sqlite
~~~

identity.json now holds the version 9 digests; docs/identity-0.8.json and docs/identity-0.7.json keep the earlier ones.
