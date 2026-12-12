CREATE TABLE un_reference(m49 INTEGER REFERENCES area,yr INTEGER,jan_persons INTEGER NOT NULL,u5_nano INTEGER NOT NULL,locator TEXT NOT NULL,PRIMARY KEY(m49,yr)) WITHOUT ROWID, STRICT;
CREATE TABLE reference_source(label TEXT PRIMARY KEY,url TEXT,sha256 TEXT) STRICT;
DROP VIEW distribution_check;
CREATE VIEW distribution_check AS
 SELECT a.iso,o.yr,v.label,v.period,o.nano/1e9 AS value,json_extract(s.flags,'$.Units') AS unit,c.producer,c.channel,o.series
 FROM obs o JOIN area a USING(m49) JOIN catalog c USING(series) JOIN vintage v ON o.vid=v.id JOIN signature s ON o.sig=s.id
 WHERE o.series IN ('U5MR','SH_DYN_MORT','WPP_MID','WPP_JAN','PWT_POP')
 UNION ALL SELECT iso,yr,'WPP-2024-Compact','2024-07',u5_nano/1e9,'PER_1000_LIVE_BIRTHS','UN_WPP','shared_inputs','WPP_U5MR'
 FROM un_reference JOIN area USING(m49);
DROP VIEW changes;
CREATE VIEW changes AS SELECT e.series,a.iso,e.yr,v.label earlier,w.label later,e.old_n/1e9 old_value,
 e.new_n/1e9 new_value,(e.new_n-e.old_n)/1e9 delta,e.metadata_changed,e.aligned,e.revision_context
 FROM eligible e JOIN area a USING(m49) JOIN vintage v ON v.id=old_id JOIN vintage w ON w.id=new_id
 WHERE e.state='revised';
