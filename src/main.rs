//! Read-only research client for GIRD snapshots.
use anyhow::{Context, Result, bail, ensure};
use rusqlite::{Connection, OpenFlags, params};
use std::io::Write;
use std::{
    collections::{BTreeMap, BTreeSet},
    env,
    path::PathBuf,
};

const HELP:&str="GIRD 0.9.0
gird [--db PATH] catalog
gird [--db PATH] as-of GCP_FOSSIL_CO2 CHN 2020 2023-11-20
gird [--db PATH] history GCP_FOSSIL_CO2 CHN 2020
gird [--db PATH] explore --domain debt --top-revisions 20 [--series DT.DOD.DECT.CD]
Domains: debt population climate governance welfare health macro education labour energy environment food trade
gird [--db PATH] triangle ngdp_rpch EGY [2020]
gird [--db PATH] compare-producers mortality EGY [2020]
gird [--db PATH] compare-producers population EGY [2015]
gird [--db PATH] compare-producers growth USA [2025]
gird [--db PATH] compare-producers infant TUR [2015]
gird [--db PATH] compare-producers emissions IND [2019]
gird [--db PATH] compare-producers unemployment ZAF [2019]
gird [--db PATH] revisions GEP_GDP WLD 2020
gird [--db PATH] benchmarks
Output is tab-separated. The default database is gird.sqlite beside the executable or in the current directory.";

fn year(s: &str) -> Result<i32> {
    let y = s.parse::<i32>()?;
    ensure!((1900..=2100).contains(&y), "Year outside study window");
    Ok(y)
}
fn limit(s: &str) -> Result<i32> {
    let n = s.parse::<i32>()?;
    ensure!((1..=1000).contains(&n), "Choose a limit from 1 to 1000");
    Ok(n)
}
fn table(db: &Connection, q: &str, p: impl rusqlite::Params) -> Result<()> {
    use rusqlite::types::ValueRef::*;
    let mut st = db.prepare(q)?;
    let n = st.column_count();
    let mut headers = Vec::with_capacity(n);
    for i in 0..n {
        headers.push(st.column_name(i)?);
    }
    writeln!(std::io::stdout().lock(), "{}", headers.join("\t"))?;
    let mut cur = st.query(p)?;
    let mut count = 0;
    while let Some(row) = cur.next()? {
        let mut line = Vec::new();
        for i in 0..n {
            line.push(match row.get_ref(i)? {
                Null => "NA".into(),
                Integer(v) => v.to_string(),
                Real(v) => format!("{v:.9}"),
                Text(v) => String::from_utf8_lossy(v).into_owned(),
                Blob(_) => bail!("Binary output is unsupported"),
            })
        }
        writeln!(std::io::stdout().lock(), "{}", line.join("\t"))?;
        count += 1;
    }
    ensure!(count > 0, "No matching observations");
    Ok(())
}
fn explore(db: &Connection, args: &[String]) -> Result<()> {
    let (mut d, mut k, mut s) = ("", 20, "");
    ensure!(args.len().is_multiple_of(2), "Each option needs a value");
    for pair in args.chunks_exact(2) {
        match pair[0].as_str() {
            "--domain" => d = &pair[1],
            "--series" => s = &pair[1],
            "--top-revisions" => k = limit(&pair[1])?,
            _ => bail!("Unknown option"),
        }
    }
    let first = match d {
        "debt" => "DT.DOD.DECT.CD",
        "population" => "WPP_JAN",
        "climate" => "GCP_FOSSIL_CO2",
        "governance" => "v2x_polyarchy",
        "welfare" => "gini_disp",
        "health" => "U5MR",
        "macro" => "ngdp_rpch",
        "education" => "WDI_SE_PRM_ENRR",
        "labour" => "WDI_SL_UEM_TOTL_ZS",
        "energy" => "WDI_EG_ELC_ACCS_ZS",
        "environment" => "WDI_AG_LND_FRST_ZS",
        "food" => "WDI_SN_ITK_DEFC_ZS",
        "trade" => "WDI_NE_EXP_GNFS_ZS",
        _ => bail!("Unknown domain. See catalog"),
    };
    if s.is_empty() {
        s = first
    }
    table(db,"SELECT a.iso,e.series,c.unit,e.yr,l.label earlier,r.label later,e.old_n/1e9 old_value,e.new_n/1e9 new_value,(e.new_n-e.old_n)/1e9 delta,e.same_signature,e.source_record_changed,e.contextual_metadata_changed
 FROM eligible e JOIN area a USING(m49) JOIN vintage l ON l.id=e.old_id JOIN vintage r ON r.id=e.new_id JOIN catalog c USING(series)
 WHERE e.series=?1 AND c.domain=?2 AND e.old_n!=e.new_n
 ORDER BY abs(e.new_n-e.old_n) DESC,a.iso,e.yr,e.old_id LIMIT ?3",params![s,d,k])
}
fn triangle(db: &Connection, s: &str, iso: &str, y: Option<i32>) -> Result<()> {
    let mut st=db.prepare("SELECT yr,label,nano/1e9 FROM obs o JOIN area USING(m49) JOIN vintage v ON v.id=o.vid WHERE series=?1 AND iso=?2 AND (?3 IS NULL OR yr=?3) ORDER BY (select end_date from release_clock where vid=o.vid), (select seq from route where vid=o.vid),yr")?;
    let mut cur = st.query(params![s, iso, y])?;
    let mut cols = Vec::<String>::new();
    let mut data = BTreeMap::<i32, BTreeMap<String, f64>>::new();
    while let Some(row) = cur.next()? {
        let label = row.get::<_, String>(1)?;
        if cols.last() != Some(&label) {
            cols.push(label.clone())
        }
        data.entry(row.get(0)?)
            .or_default()
            .insert(label, row.get(2)?);
    }
    ensure!(!data.is_empty(), "No cells for this series and area");
    writeln!(
        std::io::stdout().lock(),
        "reference_year\t{}",
        cols.join("\t")
    )?;
    for (yr, r) in data {
        let values = cols
            .iter()
            .map(|c| r.get(c).map_or("NA".into(), |v| format!("{v:.9}")))
            .collect::<Vec<_>>();
        writeln!(std::io::stdout().lock(), "{yr}\t{}", values.join("\t"))?;
    }
    Ok(())
}
fn compare(db: &Connection, kind: &str, iso: &str, y: Option<i32>) -> Result<()> {
    let (a, b, c, t) = match kind {
        "mortality" => ("U5MR", "SH_DYN_MORT", "WPP_U5MR", 2020),
        "population" => ("WPP_MID", "WPP_JAN", "PWT_POP", 2015),
        "growth" => ("ngdp_rpch", "EO_GDPV_ANNPCT", "GEP_GDP", 2025),
        "infant" => ("IMR", "WDI_SP_DYN_IMRT_IN", "IMR", 2015),
        "emissions" => (
            "GCP_FOSSIL_CO2",
            "PRIMAP_HISTCR_CO2",
            "PRIMAP_HISTTP_CO2",
            2019,
        ),
        "unemployment" => ("ILO_UNE_RT_15", "WDI_SL_UEM_TOTL_ZS", "ILO_UNE_RT_15", 2019),
        _ => bail!("Use mortality, population, growth, infant, emissions or unemployment"),
    };
    let mut st=db.prepare("select distinct producer from distribution_check where series in (?1,?2,?3) and iso=?4 and yr=?5")?;
    let groups = st
        .query_map(params![a, b, c, iso, y.unwrap_or(t)], |r| {
            r.get::<_, String>(0)
        })?
        .collect::<rusqlite::Result<BTreeSet<_>>>()?;
    if groups.len() < 2 {
        eprintln!("Single lineage. A redistribution channel is not an independent estimate.")
    } else {
        eprintln!(
            "Publication families may share inputs. Check reference dates before comparing levels."
        )
    }
    table(
        db,
        "SELECT * FROM distribution_check WHERE series IN (?1,?2,?3) AND iso=?4 AND yr=?5 ORDER BY period,label",
        params![a, b, c, iso, y.unwrap_or(t)],
    )
}
fn benchmarks(db: &Connection) -> Result<()> {
    for line in include_str!("../benchmarks/checks.tsv").lines().skip(1) {
        let (case, tail) = line.split_once('\t').context("Missing check")?;
        let (expected, q) = tail.split_once('\t').context("Missing query")?;
        let result = db
            .query_row(q, [], |r| r.get::<_, i64>(0))
            .with_context(|| case.to_string())?;
        ensure!(
            result == expected.parse::<i64>()?,
            "{case} failed: {result} instead of {expected}"
        );
        writeln!(std::io::stdout().lock(), "PASS\t{case}\t{result}")?;
    }
    Ok(())
}
fn date(s: &str) -> Result<&str> {
    ensure!(
        s.len() == 10
            && s.is_ascii()
            && s.bytes().enumerate().all(|(i, b)| if matches!(i, 4 | 7) {
                b == b'-'
            } else {
                b.is_ascii_digit()
            }),
        "Expected YYYY-MM-DD"
    );
    let y = year(&s[0..4])?;
    let m = s[5..7].parse::<u8>()?;
    let d = s[8..10].parse::<u8>()?;
    let leap = (y % 4 == 0 && y % 100 != 0) || y % 400 == 0;
    let days = match m {
        2 if leap => 29,
        2 => 28,
        4 | 6 | 9 | 11 => 30,
        1..=12 => 31,
        _ => 0,
    };
    ensure!(d > 0 && d <= days, "Invalid calendar date");
    Ok(s)
}
fn history(db: &Connection, s: &str, iso: &str, y: i32, asof: Option<&str>) -> Result<()> {
    let q="WITH editions AS (
 SELECT v.id,v.label,v.period,v.url,v.sha256,rc.precision,rc.end_date,r.seq,
 row_number() OVER (order by rc.end_date desc,r.seq desc) as latest
 FROM vintage v JOIN release_clock rc ON rc.vid=v.id JOIN route r ON r.vid=v.id
 WHERE (?4 IS NULL OR rc.end_date<=?4) AND EXISTS (SELECT 1 FROM obs p WHERE p.vid=v.id AND p.series=?1)
 )
 SELECT ?1 series,a.iso,?3 reference_year,v.label,v.period,v.precision,v.end_date eligible_from,
 CASE WHEN o.nano IS NULL THEN 'missing' WHEN q.reason IS NOT NULL THEN q.reason ELSE 'observed' END status,
 o.nano/1e9 value,c.unit,o.lower_raw,o.upper_raw,o.locator,c.producer,c.channel,c.policy,v.sha256,v.url
 FROM editions v JOIN area a ON a.iso=?2 JOIN catalog c ON c.series=?1
 LEFT JOIN obs o ON o.m49=a.m49 AND o.vid=v.id AND o.series=?1 AND o.yr=?3
 LEFT JOIN quality q ON q.vid=v.id AND q.series=?1 AND q.yr=?3 AND q.m49=a.m49
 WHERE ?4 IS NULL OR v.latest=1 ORDER BY v.end_date,v.seq";
    table(db, q, params![s, iso, y, asof])
}

fn run(mut args: Vec<String>) -> Result<()> {
    if args.is_empty() || matches!(args[0].as_str(), "--help" | "-h") {
        writeln!(std::io::stdout().lock(), "{HELP}")?;
        return Ok(());
    }
    let path = if args[0] == "--db" {
        ensure!(args.len() >= 3, "Supply a path and command");
        args.remove(0);
        PathBuf::from(args.remove(0))
    } else {
        let p = env::current_exe()?.with_file_name("gird.sqlite");
        if p.exists() {
            p
        } else {
            PathBuf::from("gird.sqlite")
        }
    };
    let db = Connection::open_with_flags(&path, OpenFlags::SQLITE_OPEN_READ_ONLY)
        .with_context(|| format!("Cannot open {}", path.display()))?;
    ensure!(
        db.query_row("PRAGMA user_version", [], |r| r.get::<_, i32>(0))? == 9,
        "Expected schema 9"
    );
    db.execute_batch("pragma query_only=on; pragma cache_size=-64000;")?;
    match args[0].as_str() {
        "revisions" if args.len()==4 => table(&db,
            "SELECT e.series,a.iso,e.yr,l.label earlier,r.label later,e.old_n/1e9 old_value,e.new_n/1e9 new_value,(e.new_n-e.old_n)/1e9 delta,c.unit,e.decision
             FROM audit_pairs e JOIN area a USING(m49) JOIN catalog c USING(series) JOIN vintage l ON l.id=e.old_id JOIN vintage r ON r.id=e.new_id JOIN route t ON t.vid=e.new_id
             WHERE e.series=?1 AND e.m49=(select m49 from area where iso=?2) AND e.yr=?3 ORDER BY t.track,t.seq",
             params![args[1],args[2].to_ascii_uppercase(),year(&args[3])?]),
        "history" if args.len() == 4 => history(
            &db,
            &args[1],
            &args[2].to_ascii_uppercase(),
            year(&args[3])?,
            None,
        ),
        "as-of" if args.len() == 5 => history(
            &db,
            &args[1],
            &args[2].to_ascii_uppercase(),
            year(&args[3])?,
            Some(date(&args[4])?),
        ),
        "catalog" if args.len() == 1 => {
            table(&db, "select * from catalog order by domain,series", [])
        }
        "explore" => explore(&db, &args[1..]),
        "benchmarks" if args.len() == 1 => benchmarks(&db),
        "triangle" | "compare-producers" if matches!(args.len(), 3 | 4) => {
            let y = args.get(3).map(|s| year(s)).transpose()?;
            let iso = args[2].to_ascii_uppercase();
            if args[0] == "triangle" {
                triangle(&db, &args[1], &iso, y)
            } else {
                compare(&db, &args[1], &iso, y)
            }
        }
        _ => bail!("{HELP}"),
    }
}
fn main() -> Result<()> {
    let r = run(env::args().skip(1).collect());
    if r.as_ref()
        .err()
        .and_then(|e| e.downcast_ref::<std::io::Error>())
        .is_some_and(|e| e.kind() == std::io::ErrorKind::BrokenPipe)
    {
        return Ok(());
    }
    r
}
#[cfg(test)]
mod tests {
    #[test]
    fn calendar_cutoffs() {
        for v in [
            "2021-02-29",
            "2020-11-31",
            "2020-00-01",
            "2024",
            "2024-01-00",
            "2024-12-32",
        ] {
            assert!(date(v).is_err())
        }
        assert_eq!(date("2024-02-29").unwrap(), "2024-02-29");
    }

    use super::*;
    #[test]
    fn limits() {
        assert!(limit("-1").is_err());
        assert!(limit("0").is_err());
        assert!(limit("1001").is_err());
        assert_eq!(limit("20").unwrap(), 20)
    }
    #[test]
    fn dates() {
        assert!(year("2020 OR 1").is_err());
        assert!(year("1899").is_err());
        assert_eq!(year("2020").unwrap(), 2020)
    }
    #[test]
    fn missing_db() {
        assert!(
            run(vec![
                "--db".into(),
                "does-not-exist.sqlite".into(),
                "catalog".into()
            ])
            .is_err()
        )
    }
    #[test]
    fn unknown_option() {
        assert!(
            explore(
                &Connection::open_in_memory().unwrap(),
                &["--oops".into(), "a".into()]
            )
            .is_err()
        )
    }
}
