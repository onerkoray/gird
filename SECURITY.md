# Security policy

Report vulnerabilities in GIRD's code privately to [iletisim@korayoner.dev](mailto:iletisim@korayoner.dev).
Please do not open public issues for them. You will get an answer within
14 days.

The Rust client opens the database read-only and makes no network requests.
The Python acquisition scripts download public files from the publishers
named in docs/SOURCES.md and check each file against its recorded SHA-256
before use. A value that differs from what a publisher printed is a data
error, not a security issue: open a public issue with the series, economy,
year and edition.
