"""Completeness of 2020 NIBRS reporting by county and the association checks reported in Paper 3.

Usage: python scripts/Paper3_NIBRS2020_Completeness.py path/to/AllCrimeData-4-8-26.csv
The ALEA file (AllCrimeData-2020-2025.zip, crime.alabama.gov/nibrs/) is not redistributed here.
COMPLETENESS_2020 = county records of any offense in 2020 / mean of 2022 and 2023 records.
"""
import sys, pandas as pd
from scipy import stats
src = sys.argv[1]
J = pd.read_csv('results/NIBRS2020_County.csv', dtype={'GEOID': str}).set_index('COUNTY')
N = pd.read_csv(src, usecols=['County', 'ArrestDate', 'ReportType', 'Offense Category'], encoding='utf-8-sig', low_memory=False)
N = N[N.County.notna()].copy()
N['County'] = N.County.astype(str).str.strip().str.replace('Saint Clair', 'St. Clair').str.replace('Dekalb', 'DeKalb')
N['yr'] = pd.to_datetime(N.ArrestDate, errors='coerce').dt.year
allc = N.groupby(['County', 'yr']).size().unstack(fill_value=0).reindex(J.index).fillna(0)
drug = N[(N['Offense Category'] == 'Drug/Narcotic Offenses') & (N.ReportType == 'Offense')].groupby(['County', 'yr']).size().unstack(fill_value=0).reindex(J.index).fillna(0)
J['ALL2020'], J['ALL2022'], J['ALL2023'] = allc[2020], allc[2022], allc[2023]
J['COMPLETENESS_2020'] = allc[2020] / allc[[2022, 2023]].mean(axis=1)
J['DRUG2022'], J['DRUG2023'] = drug[2022], drug[2023]
J['D22_R'], J['D23_R'] = 1e5 * J.DRUG2022 / J.POP2019, 1e5 * J.DRUG2023 / J.POP2019
cols = ['GEOID', 'POP2019', 'ALL2020', 'ALL2022', 'ALL2023', 'COMPLETENESS_2020', 'NIB_OFF', 'NIB_OFF_R100K', 'DRUG2022', 'DRUG2023', 'D22_R', 'D23_R', 'ARR_R100K', 'ER_R100K', 'SUD_R100K']
J.reset_index()[['GEOID', 'COUNTY'] + cols[1:]].to_csv('results/NIBRS2020_Completeness_County.csv', index=False)
def rho(a, b, m=None):
    s = (J if m is None else J[m])[[a, b]].dropna(); r, p = stats.spearmanr(s[a], s[b]); return round(r, 2), round(p, 3), len(s)
print('statewide 2020 / 2022-23:', round(allc[2020].sum() / allc[[2022, 2023]].mean(axis=1).sum(), 3), '| counties < 0.5:', int((J.COMPLETENESS_2020 < 0.5).sum()))
m = J.COMPLETENESS_2020 >= 0.5
print('complete counties: 2020 offense vs 2019 arrests', rho('NIB_OFF_R100K', 'ARR_R100K', m), 'vs ED', rho('NIB_OFF_R100K', 'ER_R100K', m), 'vs SUD', rho('NIB_OFF_R100K', 'SUD_R100K', m))
print('2023 drug offense vs 2019 arrests', rho('D23_R', 'ARR_R100K'), 'vs ED', rho('D23_R', 'ER_R100K'), 'vs SUD', rho('D23_R', 'SUD_R100K'))
