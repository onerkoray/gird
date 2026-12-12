"""Version 8 selection: WDI Database Archives (World Bank source 57) and PRIMAP-hist.

Selection rules are fixed here so that the manifest, the fetcher and the loader agree.
"""

# One WDI edition per year: the latest archive version dated January–July of that year.
# The annual WDI release fell in April until 2009 and in July from 2010.
WDI_ALL_VERSIONS = (
    "200004 200104 200204 200304 200404 200504 200509 200604 200609 200704 200709 200804 200809 200812 "
    "200905 200910 201004 201007 201012 201104 201107 201109 201112 201204 201205 201207 201209 201210 "
    "201212 201304 201307 201310 201312 201404 201405 201407 201409 201411 201412 201501 201503 201504 "
    "201507 201509 201510 201512 201602 201604 201606 201607 201608 201610 201611 201612 201703 201704 "
    "201705 201706 201707 201708 201709 201710 201711 201712 201802 201804 201805 201806 201807 201808 "
    "201809 201810 201811 201901 201903 201904 201906 201909 201910 201912 202002 202003 202004 202005 "
    "202007 202008 202009 202010 202012 202102 202103 202104 202105 202107 202109 202111 202112 202202 "
    "202204 202207 202209 202212 202303 202305 202307 202309 202310 202312 202403 202405 202407 202409 "
    "202410 202411 202412 202501 202503 202504 202506 202507 202510 202512 202601 202602 202604 202607 "
    "202610 202611"
).split()


def annual(versions):
    out = []
    for year in sorted({v[:4] for v in versions}):
        early = [v for v in versions if v[:4] == year and int(v[4:]) <= 7]
        out.append(max(early) if early else min(v for v in versions if v[:4] == year))
    return out


WDI_VERSIONS = annual(WDI_ALL_VERSIONS)

# code: (domain, upstream producer, mechanism, channel, policy, unit)
# channel 'compilation': WDI is the only GIRD route to this producer; editions are compared.
# channel 'redistribution': GIRD already follows the producer directly; kept for lineage only.
WDI = {
    "SE.PRM.ENRR": ("education", "UNESCO_UIS", "A", "compilation", "within_track", "PERCENT_GROSS"),
    "SE.ADT.LITR.ZS": ("education", "UNESCO_UIS", "B", "compilation", "within_track", "PERCENT"),
    "SE.XPD.TOTL.GD.ZS": ("education", "UNESCO_UIS", "A", "compilation", "within_track", "PERCENT_GDP"),
    "SL.UEM.TOTL.ZS": ("labour", "ILO", "C", "compilation", "within_track", "PERCENT"),
    "SL.TLF.CACT.ZS": ("labour", "ILO", "C", "compilation", "within_track", "PERCENT"),
    "SP.DYN.LE00.IN": ("health", "UN_WPP", "C", "compilation", "within_track", "YEARS"),
    "SH.STA.MMRT": ("health", "UN_MMEIG", "C", "compilation", "within_track", "PER_100000_LIVE_BIRTHS"),
    "SP.DYN.IMRT.IN": ("health", "UN_IGME", "C", "redistribution", "distribution_only", "PER_1000_LIVE_BIRTHS"),
    "EG.ELC.ACCS.ZS": ("energy", "WB_SE4ALL", "B", "compilation", "within_track", "PERCENT"),
    "EG.USE.PCAP.KG.OE": ("energy", "IEA", "A", "compilation", "within_track", "KG_OIL_EQUIVALENT"),
    "AG.LND.FRST.ZS": ("environment", "FAO", "A", "compilation", "within_track", "PERCENT"),
    "EN.ATM.CO2E.PC": ("climate", "CDIAC_CLIMATEWATCH", "D", "compilation", "within_track", "TONNES_PER_CAPITA"),
    "SN.ITK.DEFC.ZS": ("food", "FAO", "C", "compilation", "within_track", "PERCENT"),
    "NY.GDP.MKTP.KD.ZG": ("macro", "WB_WDI", "A", "compilation", "within_track", "PERCENT"),
    "FP.CPI.TOTL.ZG": ("macro", "IMF_IFS", "A", "compilation", "within_track", "PERCENT"),
    "NE.EXP.GNFS.ZS": ("trade", "WB_WDI", "A", "compilation", "within_track", "PERCENT_GDP"),
    "SP.POP.TOTL": ("population", "UN_WPP", "C", "redistribution", "distribution_only", "PERSONS"),
    "SI.POV.GINI": ("welfare", "WB_PIP", "B", "redistribution", "distribution_only", "INDEX"),
}
WDI_SERIES = sorted(WDI)


def gird_series(code):
    return "WDI_" + code.replace(".", "_")


def wdi_url(version, code, page=1):
    return (
        f"https://api.worldbank.org/v2/sources/57/country/all/series/{code}"
        f"/version/{version}/time/all/data?format=json&per_page=50000&page={page}"
    )


# PRIMAP-hist main CSV (rounded, with extrapolation) for every CC BY 4.0 release.
# From 2.7 (September 2025) the licence is CC BY-NC-SA 4.0; those releases are not used.
PRIMAP = [
    {"record": 4479172, "version": "2.2", "doi": "10.5281/zenodo.4479172", "published": "2021-02-09", "file": "PRIMAP-hist_v2.2_19-Jan-2021.csv", "md5": "a3a8c25f7b784fdb85c89fbff29f5fd3"},
    {"record": 5175154, "version": "2.3", "doi": "10.5281/zenodo.5175154", "published": "2021-08-30", "file": "Guetschow-et-al-2021-PRIMAP-hist_v2.3_28_Jul_2021.csv", "md5": "7b29dfb49ca97dcf594bc639767f1e2a"},
    {"record": 5494497, "version": "2.3.1", "doi": "10.5281/zenodo.5494497", "published": "2021-09-22", "file": "Guetschow-et-al-2021-PRIMAP-hist_v2.3.1_20-Sep_2021.csv", "md5": "f4cb55a55e4d5e5dcfb1513b677ae318"},
    {"record": 7179775, "version": "2.4", "doi": "10.5281/zenodo.7179775", "published": "2022-10-17", "file": "Guetschow-et-al-2022-PRIMAP-hist_v2.4_11-Oct-2022.csv", "md5": "502b68fb811fac25af8680e91898c324"},
    {"record": 7585420, "version": "2.4.1", "doi": "10.5281/zenodo.7585420", "published": "2023-02-20", "file": "Guetschow-et-al-2023-PRIMAP-hist_v2.4.1_final_16-Feb-2023.csv", "md5": "220b45725161685f00ba48032f911b28"},
    {"record": 7727475, "version": "2.4.2", "doi": "10.5281/zenodo.7727475", "published": "2023-03-15", "file": "Guetschow-et-al-2023a-PRIMAP-hist_v2.4.2_final_09-Mar-2023.csv", "md5": "4cd6ac6cf2cc53c211f7bbf6e951e3f1"},
    {"record": 10006301, "version": "2.5", "doi": "10.5281/zenodo.10006301", "published": "2023-10-15", "file": "Guetschow_et_al_2023b-PRIMAP-hist_v2.5_final_15-Oct-2023.csv", "md5": "77405ac4eb5e915a7a9bfc25ff84d7c8"},
    {"record": 10705513, "version": "2.5.1", "doi": "10.5281/zenodo.10705513", "published": "2024-02-27", "file": "Guetschow_et_al_2024-PRIMAP-hist_v2.5.1_final_27-Feb-2024.csv", "md5": "7de949e90dfc924c3829aa25d32afe1b"},
    {"record": 13752654, "version": "2.6", "doi": "10.5281/zenodo.13752654", "published": "2024-09-13", "file": "Guetschow_et_al_2024a-PRIMAP-hist_v2.6_final_13-Sep-2024.csv", "md5": "cb58d8d15e3597b5afeef4f1fd096c17"},
    {"record": 15016289, "version": "2.6.1", "doi": "10.5281/zenodo.15016289", "published": "2025-03-13", "file": "Guetschow_et_al_2025-PRIMAP-hist_v2.6.1_final_13-Mar-2025.csv", "md5": "09b9c61629f87e16012222e5b303bc36"},
]
for _r in PRIMAP:
    _r["url"] = f"https://zenodo.org/api/records/{_r['record']}/files/{_r['file']}/content"

# Kyoto gases at national level without LULUCF (category M.0.EL; IPC0 before 2.4 naming)
# under both PRIMAP-hist scenarios: country-reported priority (HISTCR) and third-party priority (HISTTP).
PRIMAP_ENTITIES = {"CO2": "GG", "CH4": "GG", "N2O": "GG"}
PRIMAP_SCENARIOS = ("HISTCR", "HISTTP")
