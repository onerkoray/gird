PRAGMA user_version=4;
CREATE TABLE area(m49 INTEGER PRIMARY KEY, iso TEXT UNIQUE NOT NULL CHECK(length(iso)=3), name TEXT NOT NULL,
 geo_type TEXT AS (CASE WHEN m49>0 THEN 'm49_member' WHEN m49<=-100 THEN 'aggregate' ELSE 'special_territory' END) STORED) STRICT;
CREATE TABLE vintage(id INTEGER PRIMARY KEY, family TEXT NOT NULL, label TEXT UNIQUE NOT NULL,
  period TEXT NOT NULL, url TEXT NOT NULL, sha256 TEXT NOT NULL CHECK(length(sha256)=64)) STRICT;
CREATE TABLE signature(id INTEGER PRIMARY KEY, flags TEXT NOT NULL CHECK(json_valid(flags)),
 hard_sig TEXT AS (json_remove(flags,'$.Nature','$.Location','$."Observation Status"')) STORED,
 attr_sig TEXT AS (json_array(json_extract(flags,'$.Nature'),json_extract(flags,'$.Location'),json_extract(flags,'$."Observation Status"'))) STORED,
 loc TEXT AS (json_extract(flags,'$.Location')) STORED) STRICT;
CREATE TABLE metadata(id INTEGER PRIMARY KEY, info TEXT NOT NULL CHECK(json_valid(info))) STRICT;
CREATE TABLE obs(
 series TEXT NOT NULL, m49 INTEGER NOT NULL REFERENCES area, yr INTEGER NOT NULL CHECK(yr BETWEEN 1900 AND 2100),
 vid INTEGER NOT NULL REFERENCES vintage, raw TEXT NOT NULL, nano INTEGER NOT NULL,
 sig INTEGER NOT NULL REFERENCES signature, meta INTEGER NOT NULL REFERENCES metadata,
 locator TEXT NOT NULL, lower_raw TEXT NOT NULL, upper_raw TEXT NOT NULL,
 PRIMARY KEY(series,m49,yr,vid)
) WITHOUT ROWID, STRICT;

CREATE VIEW evidence AS
 SELECT o.series,a.iso,a.name,a.geo_type,o.yr,v.family,v.label,v.period,o.nano/1e9 AS value,
 json_extract(s.flags,'$.Units') AS unit,o.raw,o.lower_raw,o.upper_raw,o.locator,s.flags,m.info,v.url,v.sha256
 FROM obs o JOIN area a USING(m49) JOIN vintage v ON o.vid=v.id
 JOIN signature s ON o.sig=s.id JOIN metadata m ON o.meta=m.id;

CREATE TABLE route(vid INTEGER PRIMARY KEY REFERENCES vintage, track TEXT NOT NULL, seq INTEGER NOT NULL CHECK(seq>0), UNIQUE(track,seq)) STRICT;
CREATE TABLE archive(vid INTEGER REFERENCES vintage, sheet_row INTEGER, first_issued INTEGER NOT NULL,
 iso TEXT NOT NULL, country TEXT NOT NULL, survey TEXT NOT NULL, fieldwork TEXT NOT NULL, method TEXT NOT NULL,
 columns_used TEXT NOT NULL, mpi TEXT NOT NULL, h TEXT NOT NULL, a TEXT NOT NULL, residual_n INTEGER NOT NULL,
 review INTEGER NOT NULL CHECK(review IN(0,1)),PRIMARY KEY(vid,sheet_row)) STRICT, WITHOUT ROWID;
CREATE INDEX by_edition ON obs(vid,series,yr,m49);
CREATE VIEW edges AS
 SELECT l.vid AS old_id,r.vid AS new_id,l.track FROM route l
 JOIN route r ON r.track=l.track AND r.seq=l.seq+1;
-- Adjacency must be explicit. A missing quarterly return never bridges to a later one.
CREATE VIEW matched AS
 SELECT x.series,x.m49,x.yr,x.vid AS old_id,y.vid AS new_id,x.nano AS old_n,y.nano AS new_n,
 x.sig=y.sig AS aligned,x.meta<>y.meta AS metadata_changed,e.track,
 CASE WHEN x.sig=y.sig THEN 1 WHEN sx.hard_sig<>sy.hard_sig THEN 0
      WHEN sx.loc IS sy.loc THEN 1
      WHEN x.series='SH_DYN_NMRT' AND sx.loc IN ('NA','ALLAREA') AND sy.loc IN ('NA','ALLAREA') THEN 1
      ELSE 0 END AS hard_match,
 CASE WHEN sx.attr_sig<>sy.attr_sig THEN json_object('prior',json(sx.attr_sig),'next',json(sy.attr_sig)) END AS revision_context,
 CASE WHEN x.lower_raw NOT IN ('','NA','NaN') AND x.upper_raw NOT IN ('','NA','NaN')
      THEN y.nano/1e9<CAST(x.lower_raw AS REAL) OR y.nano/1e9>CAST(x.upper_raw AS REAL) END AS outside_prior_ui
 FROM edges e JOIN obs x ON x.vid=e.old_id
 JOIN obs y ON y.series=x.series AND y.m49=x.m49 AND y.yr=x.yr AND y.vid=e.new_id
 JOIN signature sx ON x.sig=sx.id JOIN signature sy ON y.sig=sy.id;
CREATE VIEW adjacent AS
 SELECT *, CASE WHEN NOT hard_match THEN 'flags_changed'
      WHEN series='SI_POV_DAY1' AND old_id< -1 THEN 'basis_unknown'
      WHEN track='WEO' AND yr>=1990+(old_id-101)/2 THEN 'forecast_or_current'
      WHEN old_n=new_n THEN 'same' ELSE 'revised' END AS state
 FROM matched;
CREATE VIEW changes AS
 SELECT series,iso,yr,v.label AS earlier,w.label AS later,old_n/1e9 AS old_value,
 new_n/1e9 AS new_value,(new_n-old_n)/1e9 AS delta,metadata_changed,aligned,revision_context,
 abs(new_n-old_n)>=500000000 AS abs_ge_half,
 CASE WHEN old_n<>0 THEN abs(new_n-old_n)*20>=abs(old_n) END AS rel_ge_5pct,outside_prior_ui
 FROM adjacent JOIN area USING(m49) JOIN vintage v ON v.id=old_id JOIN vintage w ON w.id=new_id
 WHERE state='revised';

CREATE VIEW mortality_history AS
 SELECT x.vid AS old_id,y.vid AS new_id,x.series,a.iso,x.yr,x.nano/1e9 AS old_rate,y.nano/1e9 AS new_rate,(y.nano-x.nano)/1e9 AS delta,
 x.lower_raw AS old_low,x.upper_raw AS old_high,y.lower_raw AS new_low,y.upper_raw AS new_high,
 CASE x.series WHEN 'U5MR' THEN 25 ELSE 12 END AS threshold,
 (x.nano>CASE x.series WHEN 'U5MR' THEN 25000000000 ELSE 12000000000 END)
 <> (y.nano>CASE x.series WHEN 'U5MR' THEN 25000000000 ELSE 12000000000 END) AS crossed,
 (CAST(x.upper_raw AS REAL)<CAST(y.lower_raw AS REAL) OR CAST(y.upper_raw AS REAL)<CAST(x.lower_raw AS REAL)) AS disjoint
 FROM edges e JOIN obs x ON x.vid=e.old_id JOIN obs y ON x.series=y.series AND x.m49=y.m49 AND x.yr=y.yr AND y.vid=e.new_id AND x.sig=y.sig
 JOIN area a ON a.m49=x.m49 WHERE x.series IN ('U5MR','NMR');
CREATE VIEW mortality AS SELECT series,iso,yr,old_rate,new_rate,delta,old_low,old_high,new_low,new_high,threshold,crossed,disjoint FROM mortality_history WHERE old_id IN(221,231);

CREATE VIEW poverty AS
 SELECT x.series,a.iso,x.yr,x.vid AS old_id,y.vid AS new_id,json_extract(s.flags,'$.PPP') AS ppp,
 json_extract(s.flags,'$.Line') AS poverty_line,json_extract(s.flags,'$.welfare_type') AS welfare,
 x.nano/1e9 AS old_percent,y.nano/1e9 AS new_percent,(y.nano-x.nano)/1e9 AS delta_pp,
 x.sig=y.sig AS aligned,x.meta<>y.meta AS metadata_changed
 FROM edges e JOIN obs x ON x.vid=e.old_id JOIN obs y ON x.series=y.series AND x.m49=y.m49 AND x.yr=y.yr AND y.vid=e.new_id
 JOIN area a ON x.m49=a.m49 JOIN signature s ON x.sig=s.id
 WHERE e.track IN ('PIP17','PIP21') AND x.series GLOB 'PIP_headcount_*';
CREATE VIEW poverty_endpoints AS
 SELECT x.series,a.iso,x.yr,json_extract(s.flags,'$.PPP') AS ppp,
 json_extract(s.flags,'$.Line') AS poverty_line,json_extract(s.flags,'$.welfare_type') AS welfare,
 x.nano/1e9 AS old_percent,y.nano/1e9 AS new_percent,(y.nano-x.nano)/1e9 AS delta_pp,
 x.sig=y.sig AS aligned,x.meta<>y.meta AS metadata_changed
 FROM obs x JOIN obs y ON x.series=y.series AND x.m49=y.m49 AND x.yr=y.yr AND y.vid=x.vid+2
 JOIN area a ON x.m49=a.m49 JOIN signature s ON x.sig=s.id
 WHERE x.vid IN (201,211) AND x.series GLOB 'PIP_headcount_*';

CREATE VIEW historical_growth AS
 SELECT a.iso,x.yr,x.nano/1e9 AS fall_y1,y.nano/1e9 AS fall_y2,(y.nano-x.nano)/1e9 AS delta_pp,
 ((x.nano<0 AND y.nano>0) OR (x.nano>0 AND y.nano<0)) AS sign_flip,
 min(abs(x.nano),abs(y.nano))>=500000000 AS beyond_half
 FROM obs x JOIN obs y ON x.series=y.series AND x.m49=y.m49 AND x.yr=y.yr AND y.vid=x.vid+2 AND x.sig=y.sig
 JOIN area a ON x.m49=a.m49 WHERE x.series='ngdp_rpch' AND x.vid=102+2*(x.yr+1-1990);

-- Survey replacements are measured separately, even when the fieldwork end year changes.
CREATE VIEW survey_turnover AS
 SELECT v.label AS earlier,w.label AS later,a.iso,x.yr AS end_old,y.yr AS end_new,
 json_extract(s.flags,'$.Survey') AS old_survey,json_extract(t.flags,'$.Survey') AS new_survey,
 json_extract(s.flags,'$.Period') AS old_window,json_extract(t.flags,'$.Period') AS new_window,
 CASE WHEN x.sig<>y.sig THEN 'different_survey_or_period'
      WHEN x.nano<>y.nano THEN 'changed' ELSE 'same' END AS comparison,
 x.nano/1e9 AS old_mpi,y.nano/1e9 AS new_mpi
 FROM edges e JOIN vintage v ON v.id=e.old_id JOIN vintage w ON w.id=e.new_id
 JOIN obs x ON x.vid=v.id AND x.series='MPI_INDEX' JOIN obs y ON y.vid=w.id AND y.series=x.series AND y.m49=x.m49
 JOIN signature s ON s.id=x.sig JOIN signature t ON t.id=y.sig JOIN area a ON a.m49=x.m49 WHERE e.track='MPI';
