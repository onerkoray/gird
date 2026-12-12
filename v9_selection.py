"""Version 9 selection: ILO modelled estimates (ILOEST), editions kept in the DBnomics git archive.

ILOSTAT publishes only the current edition. DBnomics converts every ILOSTAT update into a git
commit of project 119 (dbnomics-json-data/ilo-json-data); each commit records the dataset name,
which carries the ILO edition label. GIRD takes the last commit of each edition.
"""

GIT = "https://git.nomics.world/api/v4/projects/119"
ARCHIVE = "https://git.nomics.world/dbnomics-json-data/ilo-json-data"

# dataset: (GIRD track, {(sex, age): GIRD series}, unit, age codes accepted for 15+)
ILO = {
    "UNE_2EAP_SEX_AGE_RT": ("ILO_UNE", {("SEX_T", "15+"): "ILO_UNE_RT_15", ("SEX_T", "15-24"): "ILO_UNE_RT_15_24"}, "PERCENT"),
    "EAP_2WAP_SEX_AGE_RT": ("ILO_EAP", {("SEX_T", "15+"): "ILO_LFPR_15"}, "PERCENT"),
    "EMP_2WAP_SEX_AGE_RT": ("ILO_EMP", {("SEX_T", "15+"): "ILO_EPR_15"}, "PERCENT"),
}

# Age codes that name the same group, in order of preference when a file carries several.
AGE_PRIORITY = {
    "15+": ["AGE_YTHADULT_YGE15", "AGE_AGGREGATE_TOTAL", "AGE_10YRBANDS_TOTAL", "AGE_5YRBANDS_TOTAL"],
    "15-24": ["AGE_YTHADULT_Y15-24", "AGE_10YRBANDS_Y15-24"],
}
AGES = {code: group for group, codes in AGE_PRIORITY.items() for code in codes}

MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}


def edition(name):
    """'... ILO modelled estimates, Nov. 2023 (%)' and '..., November 2023 (%)' -> '2023-11'."""
    tail = name.split("modelled estimates,")[-1].strip()
    tail = tail.removesuffix("(%)").strip()
    month, year = tail.replace(".", "").split()
    return f"{int(year):04d}-{MONTHS[month[:3].lower()]:02d}"
