"""Does treatment availability shape the evidence of need? (Paper 3, Draft 19; question raised by D. White)

SUD treatment counts people treated, so a county with few or distant programs can record little treatment
whatever its need. NCHS modeled overdose mortality does not depend on access to treatment and is available
for all 67 counties, so treatment relative to modeled mortality indicates where treatment records fall short.

Steps
  1. Regress log SUD treatment rate (per 100,000) on log NCHS modeled overdose mortality (per 100,000), 67 counties.
  2. Residual > 0: more treatment than modeled mortality predicts; < 0: less.
  3. Relate the residual to drive time from the county's population center to the nearest county with an OTP in the
     ADMH 2019 directory (Spearman; partial Spearman holding log population constant) and to OTP presence (Mann-Whitney).
  4. Flag counties in the top third of modeled mortality and the bottom third of the residual.

Inputs: results/Alabama_County_Join_2019.csv, Pedigree_Lens_County.csv, Alabama_County_OD_DriveTime.csv,
        data/cdr_county_2019/NCHS_Modeled_Overdose_Mortality_2019.csv, data/facilities/OTP_Geocoded.csv
Output: results/Service_Access_Underestimation.csv (67 counties) and summary printed
"""
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent; RES = ROOT / 'results'
cty = pd.read_csv(RES / 'Alabama_County_Join_2019.csv'); cty['GEOID'] = cty.GEOID.astype(int)
ped = pd.read_csv(RES / 'Pedigree_Lens_County.csv'); ped['GEOID'] = ped.GEOID.astype(int)
mod = pd.read_csv(ROOT / 'data/cdr_county_2019/NCHS_Modeled_Overdose_Mortality_2019.csv'); mod['GEOID'] = mod.GEOID.astype(int)
otp = pd.read_csv(ROOT / 'data/facilities/OTP_Geocoded.csv', dtype={'County GEOID': str})
otp_cty = set(otp.loc[otp.ADMH_2019, 'County GEOID'].astype(int))

geo = cty.GEOID.tolist(); n = len(geo); idx = {g: i for i, g in enumerate(geo)}
od = pd.read_csv(RES / 'Alabama_County_OD_DriveTime.csv')
for c in ('Origin_GEOID', 'Dest_GEOID'):
    od[c] = od[c].astype(str).str.extract(r'(\d+)')[0].astype(int); od[c] = np.where(od[c] < 1000, od[c] + 1000, od[c])
M = np.full((n, n), np.nan)
for o, d, t in od[['Origin_GEOID', 'Dest_GEOID', 'Total_Minutes']].itertuples(index=False):
    if o in idx and d in idx: M[idx[o], idx[d]] = t
np.fill_diagonal(M, np.where(np.isnan(np.diag(M)), 0, np.diag(M))); M = np.fmin(M, M.T)
has = np.array([g in otp_cty for g in geo])
near = np.nanmin(M[:, has], axis=1)

D = cty[['GEOID', 'COUNTY', 'POP2019', 'SUD_N', 'NCHS_CODE', 'PCT_POV', 'PCT_BLACK', 'DTH_N']].copy()
D = D.merge(mod[['GEOID', 'Modeled_rate', 'Lower95', 'Upper95']], on='GEOID', how='left')
D = D.merge(ped[['GEOID', 'HEALTH_SCORE', 'HEALTH_RANK', 'HEALTH_CONF', 'PREVALENCE_RANK']], on='GEOID', how='left')
assert D.Modeled_rate.notna().all() and len(D) == 67
D['SUD_RATE'] = D.SUD_N / D.POP2019 * 1e5
D['HAS_OTP'] = has; D['MIN_TO_OTP'] = near
x = np.log(D.Modeled_rate.values); y = np.log(D.SUD_RATE.values)
fit = stats.linregress(x, y)
D['SUD_EXPECTED'] = np.exp(fit.intercept + fit.slope * x)
D['RESIDUAL'] = y - (fit.intercept + fit.slope * x)                 # log ratio of observed to expected treatment
D['TREATED_PCT_OF_EXPECTED'] = 100 * np.exp(D.RESIDUAL)
D['MODELED_RANK'] = D.Modeled_rate.rank(ascending=False, method='first').astype(int)

def partial(a, b, z):
    ra, rb, rz = stats.rankdata(a), stats.rankdata(b), stats.rankdata(z)
    ea = ra - np.polyval(np.polyfit(rz, ra, 1), rz); eb = rb - np.polyval(np.polyfit(rz, rb, 1), rz)
    return stats.pearsonr(ea, eb)

r_near = stats.spearmanr(D.RESIDUAL, D.MIN_TO_OTP)
p_near = partial(D.RESIDUAL.values, D.MIN_TO_OTP.values, np.log(D.POP2019.values))
mw = stats.mannwhitneyu(D.RESIDUAL[D.HAS_OTP], D.RESIDUAL[~D.HAS_OTP], alternative='two-sided')
hi_m = D.Modeled_rate >= D.Modeled_rate.quantile(2 / 3); lo_r = D.RESIDUAL <= D.RESIDUAL.quantile(1 / 3)
D['FLAG_UNDERESTIMATED'] = hi_m & lo_r

print(f'log SUD rate = {fit.intercept:.2f} + {fit.slope:.2f} log modeled mortality; r = {fit.rvalue:.2f}, R2 = {fit.rvalue**2:.2f}, p = {fit.pvalue:.4f}, n = {n}')
print(f'Spearman(residual, minutes to nearest OTP county) = {r_near[0]:.2f} (p = {r_near[1]:.3f}); partial | log pop = {p_near[0]:.2f} (p = {p_near[1]:.3f})')
print(f'Median treated % of expected: OTP counties {D.TREATED_PCT_OF_EXPECTED[D.HAS_OTP].median():.0f} (n = {int(D.HAS_OTP.sum())}), '
      f'other {D.TREATED_PCT_OF_EXPECTED[~D.HAS_OTP].median():.0f} (n = {int((~D.HAS_OTP).sum())}); Mann-Whitney p = {mw.pvalue:.3f}')
for lab, msk in [('<= 30 min', D.MIN_TO_OTP <= 30), ('30-60 min', (D.MIN_TO_OTP > 30) & (D.MIN_TO_OTP <= 60)), ('> 60 min', D.MIN_TO_OTP > 60)]:
    print(f'  {lab}: n = {int(msk.sum())}, median treated % of expected = {D.TREATED_PCT_OF_EXPECTED[msk].median():.0f}')
F = D[D.FLAG_UNDERESTIMATED].sort_values('RESIDUAL')
print(f'\nFlagged (top third modeled mortality >= {D.Modeled_rate.quantile(2/3):.1f}; bottom third residual): {len(F)} counties')
print(F[['COUNTY', 'Modeled_rate', 'MODELED_RANK', 'SUD_RATE', 'TREATED_PCT_OF_EXPECTED', 'MIN_TO_OTP', 'HAS_OTP', 'HEALTH_RANK', 'HEALTH_CONF', 'DTH_N']]
      .round(1).to_string(index=False))
print(f'Flagged: median minutes to OTP {F.MIN_TO_OTP.median():.1f} vs all others {D.loc[~D.FLAG_UNDERESTIMATED, "MIN_TO_OTP"].median():.1f}; '
      f'with OTP {int(F.HAS_OTP.sum())} of {len(F)}; median health rank {F.HEALTH_RANK.median():.0f} vs modeled-mortality rank {F.MODELED_RANK.median():.0f}; '
      f'observed deaths suppressed in {int(F.DTH_N.isna().sum())} of {len(F)}')
D.to_csv(RES / 'Service_Access_Underestimation.csv', index=False)
