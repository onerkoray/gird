PRAGMA user_version=9;
DROP VIEW changes;
DROP VIEW audit_pairs;
DROP VIEW eligible;
CREATE VIEW audit_pairs AS
 SELECT x.series,x.m49,x.yr,x.old_id,x.new_id,x.old_n,x.new_n,x.track,
 x.metadata_changed AS source_record_changed,
 CASE WHEN v.family IN ('IDS','PWT','WPP','VDEM','SWIID','UCDP','MPD','EDGAR','GCP','GEP','ICP','OECD','WDI','PRIMAP','ILO') THEN NULL ELSE x.metadata_changed END AS contextual_metadata_changed,
 x.aligned AS same_signature,x.hard_match,x.revision_context,
 CASE WHEN q.reason IS NOT NULL OR r.reason IS NOT NULL THEN 'quality_hold'
 WHEN c.channel='redistribution' THEN 'distribution'
 WHEN c.policy!='within_track' THEN c.policy
 WHEN x.m49<=0 THEN 'special_or_aggregate'
 WHEN x.series='U5MR' AND x.old_id=217 THEN 'archive_gap'
 WHEN x.track IN ('NMR','ND','U5D') AND x.old_id IN (227,247,237) THEN 'archive_gap'
 WHEN x.track IN ('GEP','OECD') AND x.yr>=cast(prev.period as int) THEN 'forecast_or_current'
 WHEN v.family='ILO' AND x.yr>=cast(substr(prev.label,9,4) as int) THEN 'forecast_or_current'
 ELSE x.state END AS decision
 FROM adjacent x JOIN catalog c USING(series) JOIN vintage v ON v.id=x.new_id JOIN vintage prev ON prev.id=x.old_id
 LEFT JOIN quality q ON (q.series,q.m49,q.yr,q.vid)=(x.series,x.m49,x.yr,x.old_id)
 LEFT JOIN quality r ON (r.series,r.m49,r.yr,r.vid)=(x.series,x.m49,x.yr,x.new_id);
CREATE VIEW eligible AS SELECT * FROM audit_pairs WHERE decision IN ('same','revised');
CREATE VIEW changes AS SELECT e.series,a.iso,e.yr,v.label earlier,w.label later,e.old_n/1e9 old_value,e.new_n/1e9 new_value,(e.new_n-e.old_n)/1e9 delta,e.same_signature,e.source_record_changed,e.contextual_metadata_changed,e.revision_context
 FROM eligible e JOIN area a USING(m49) JOIN vintage v ON v.id=old_id JOIN vintage w ON w.id=new_id WHERE e.decision='revised';
DROP VIEW distribution_check;
CREATE VIEW distribution_check AS
 SELECT a.iso,o.yr,v.label,v.period,o.nano/1e9 AS value,json_extract(s.flags,'$.Units') AS unit,c.producer,c.channel,o.series
 FROM obs o JOIN area a USING(m49) JOIN catalog c USING(series) JOIN vintage v ON o.vid=v.id JOIN signature s ON o.sig=s.id
 WHERE o.series IN ('U5MR','SH_DYN_MORT','WPP_MID','WPP_JAN','PWT_POP','ngdp_rpch','EO_GDPV_ANNPCT','GEP_GDP',
 'IMR','WDI_SP_DYN_IMRT_IN','WDI_SP_POP_TOTL','WDI_NY_GDP_MKTP_KD_ZG','GCP_FOSSIL_CO2','PRIMAP_HISTCR_CO2','PRIMAP_HISTTP_CO2',
 'ILO_UNE_RT_15','WDI_SL_UEM_TOTL_ZS','ILO_LFPR_15','WDI_SL_TLF_CACT_ZS')
 UNION ALL SELECT iso,yr,'WPP-2024-Compact','2024-07',u5_nano/1e9,'PER_1000_LIVE_BIRTHS','UN_WPP','shared_inputs','WPP_U5MR'
 FROM un_reference JOIN area USING(m49);
