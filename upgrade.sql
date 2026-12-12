PRAGMA user_version=6;
CREATE TABLE quality(series TEXT,m49 INTEGER,yr INTEGER,vid INTEGER,reason TEXT NOT NULL,PRIMARY KEY(series,m49,yr,vid),FOREIGN KEY(series,m49,yr,vid) REFERENCES obs) STRICT, WITHOUT ROWID;
CREATE TABLE reconciliations(vid INTEGER REFERENCES vintage,check_name TEXT,n INTEGER,max_error REAL,PRIMARY KEY(vid,check_name)) STRICT, WITHOUT ROWID;
CREATE TABLE release_clock(vid INTEGER PRIMARY KEY REFERENCES vintage,precision TEXT,start_date TEXT,end_date TEXT,UNIQUE(vid,end_date)) STRICT;
CREATE VIEW inventory AS SELECT series,vid,count(*) cells,count(distinct m49) areas,min(yr) first_year,max(yr) last_year FROM obs GROUP BY vid,series;
DROP VIEW changes;
DROP VIEW eligible;
CREATE VIEW audit_pairs AS
 SELECT x.series,x.m49,x.yr,x.old_id,x.new_id,x.old_n,x.new_n,x.track,
 x.metadata_changed AS source_record_changed,
 CASE WHEN v.family IN ('IDS','PWT','WPP','VDEM','SWIID','UCDP','MPD','EDGAR','GCP') THEN NULL ELSE x.metadata_changed END AS contextual_metadata_changed,
 x.aligned AS same_signature,x.hard_match,x.revision_context,
 CASE WHEN q.reason IS NOT NULL OR r.reason IS NOT NULL THEN 'quality_hold'
 WHEN c.channel='redistribution' THEN 'distribution'
 WHEN c.policy!='within_track' THEN c.policy
 WHEN x.m49<=0 THEN 'special_or_aggregate'
 WHEN x.series='U5MR' AND x.old_id=217 THEN 'archive_gap'
 WHEN x.track IN ('NMR','ND','U5D') AND x.old_id IN (227,247,237) THEN 'archive_gap'
 ELSE x.state END AS decision
 FROM adjacent x JOIN catalog c USING(series) JOIN vintage v ON v.id=x.new_id
 LEFT JOIN quality q ON (q.series,q.m49,q.yr,q.vid)=(x.series,x.m49,x.yr,x.old_id)
 LEFT JOIN quality r ON (r.series,r.m49,r.yr,r.vid)=(x.series,x.m49,x.yr,x.new_id);
CREATE VIEW eligible AS SELECT * FROM audit_pairs WHERE decision IN ('same','revised');
CREATE VIEW changes AS SELECT e.series,a.iso,e.yr,v.label earlier,w.label later,e.old_n/1e9 old_value,e.new_n/1e9 new_value,(e.new_n-e.old_n)/1e9 delta,e.same_signature,e.source_record_changed,e.contextual_metadata_changed,e.revision_context
 FROM eligible e JOIN area a USING(m49) JOIN vintage v ON v.id=old_id JOIN vintage w ON w.id=new_id WHERE e.decision='revised';
