PRAGMA user_version=5;
CREATE TABLE catalog(series TEXT PRIMARY KEY,domain TEXT NOT NULL, producer TEXT NOT NULL,mechanism TEXT NOT NULL,channel TEXT NOT NULL,unit TEXT NOT NULL,policy TEXT NOT NULL) STRICT;
CREATE TABLE region(iso TEXT PRIMARY KEY, continent TEXT NOT NULL) STRICT;
CREATE TABLE exclusions(vid INTEGER, series TEXT, source_area TEXT, reason TEXT, n INTEGER) STRICT;
CREATE TABLE quarantine(vid INTEGER, series TEXT, iso TEXT, yr INTEGER, source_value TEXT, locator TEXT) STRICT;
CREATE VIEW panel AS SELECT e.*,c.domain,c.producer,c.mechanism,c.channel,c.policy FROM evidence e JOIN catalog c USING(series);
CREATE VIEW eligible AS
 SELECT x.series,x.m49,x.yr,x.old_id,x.new_id,x.old_n,x.new_n,x.metadata_changed,x.aligned,x.revision_context,x.state
 FROM adjacent x JOIN catalog c USING(series)
 WHERE x.state IN ('same','revised') AND c.policy='within_track' AND c.channel!='redistribution' AND x.m49>0;
CREATE VIEW distribution_check AS
 SELECT e.iso,e.yr,e.label,e.period,e.value,e.unit,e.producer,e.channel,e.series
 FROM panel e WHERE e.series IN ('U5MR','SH_DYN_MORT','WPP_MID','WPP_JAN','PWT_POP');
