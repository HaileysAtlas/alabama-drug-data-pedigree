"""Three pedigree-weighted demand surfaces and their allocations (Paper 3, Draft 18).

Pedigrees (same framework, PC scored against each pedigree's target):
  Health   - drug use and health harm (treatment-facility narrative): deaths, EMS, ED, poison center, insured overdoses, SUD treatment
  Enforce  - drug activity (task-force narrative): 2019 drug arrests, 2020 NIBRS drug/narcotic offenses
  Prevalence - overall drug prevalence: all eight sources
Source weight w_s = (P/4) * mean(GC, GI, TS, DC, PC_target)/4   (P = trust; the rest = fitness for the target).
Completeness is county-specific: a suppressed or unreported value removes that source for that county only.
NIBRS 2020 values are used only where the county's 2020 NIBRS volume reached at least 50% of its 2023 volume.
Each source's rate per 100,000 is standardized by its range across reporting counties: z = (r - min) / (max - min).
County score S_i = sum_s w_s a_is z_is / sum_s w_s a_is (0-1); county confidence C_i = sum_s w_s a_is / sum_s w_s.
MCLP demand = S_i (Magliocca); sensitivity: S_i * population.

Inputs: results/Alabama_County_Join_2019.csv, Pedigree_Rescored_GC_GI.csv, NIBRS2020_Completeness_County.csv, Alabama_County_OD_DriveTime.csv
Outputs: results/Pedigree_Lens_County.csv, Pedigree_Lens_Source_Weights.csv, Pedigree_Lens_Allocation.xlsx
Sensitivity (Draft 19): NCHS modeled 2019 overdose mortality (all 67 counties) in place of observed deaths, same weight.
"""
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
import gurobipy as gp
from gurobipy import GRB

ROOT = Path(__file__).resolve().parent.parent; RES = ROOT / 'results'
cty = pd.read_csv(RES / 'Alabama_County_Join_2019.csv')
nib = pd.read_csv(RES / 'NIBRS2020_Completeness_County.csv').set_index('GEOID')
S = pd.read_csv(RES / 'Pedigree_Rescored_GC_GI.csv').set_index('Profile')
NIB_MIN = 0.5
cty['NIB_N'] = cty.GEOID.map(nib.NIB_OFF).where(cty.GEOID.map(nib.COMPLETENESS_2020) >= NIB_MIN)

# source: (count field, pedigree profile, PC for health target, PC for enforcement target, PC for prevalence target, TS override for 2019 use)
SRC = {
    'Overdose deaths':         ('DTH_N', 'H01', 4, None, 3, None),
    'EMS overdose incidents':  ('EMS_N', 'H02', 3, None, 3, None),
    'ED overdose visits':      ('ER_N',  'H03', 3, None, 3, None),
    'Poison center exposures': ('APIC_N', 'H04', 2, None, 2, None),
    'Insured overdoses':       ('HOD_N', 'H05', 3, None, 3, None),
    'SUD treatment':           ('SUD_N', 'S03', 3, None, 3, None),
    'Drug arrests':            ('ARR_ALL', 'E01-C2', None, 2, 2, None),
    'NIBRS drug offenses':     ('NIB_N', 'N01-C2', None, 2, 2, 2),   # 2020 file used for 2019: TS 2 (adjacent year)
}
LENS = {'Health': 2, 'Enforcement': 3, 'Prevalence': 4}

def weight(s, k):
    col, pr, *pcs, ts = SRC[s]; pc = pcs[LENS[k] - 2]
    if pc is None: return None
    r = S.loc[pr]; tsv = ts if ts is not None else r.TS
    return (r.P / 4) * np.mean([r.GC, r.GI, tsv, r.DC, pc]) / 4

W = {k: {s: weight(s, k) for s in SRC if weight(s, k) is not None} for k in LENS}
pop = cty.POP2019.astype(float).values
Z = pd.DataFrame(index=cty.COUNTY)
for s, (col, *_) in SRC.items():
    rate = cty[col].astype(float) / pop * 1e5
    Z[s] = ((rate - rate.min()) / (rate.max() - rate.min())).values
A = Z.notna().astype(float)

def score(wts, Zm=Z):
    cols = list(wts); wv = np.array([wts[c] for c in cols]); a = A[cols].values
    num = (np.where(a > 0, Zm[cols].values, 0) * wv).sum(axis=1); den = (a * wv).sum(axis=1)
    sc = np.where(den > 0, num / np.where(den > 0, den, 1), 0.0)
    return pd.Series(sc, index=Z.index), pd.Series(den / wv.sum(), index=Z.index)

out = pd.DataFrame({'GEOID': cty.GEOID, 'COUNTY': cty.COUNTY, 'POP2019': pop})
for k in LENS:
    sc, cf = score(W[k])
    out[f'{k.upper()}_SCORE'] = sc.values; out[f'{k.upper()}_CONF'] = cf.values
    out[f'{k.upper()}_NSRC'] = A[list(W[k])].sum(axis=1).values.astype(int)
    out[f'{k.upper()}_RANK'] = sc.rank(ascending=False, method='first').astype(int).values
out.to_csv(RES / 'Pedigree_Lens_County.csv', index=False)
wt = pd.DataFrame(W).round(3); wt['Counties with values'] = A.sum().astype(int); wt.to_csv(RES / 'Pedigree_Lens_Source_Weights.csv')
print(wt.to_string())
for k in LENS:
    print(k, 'top10:', ', '.join(out.nsmallest(10, f'{k.upper()}_RANK').COUNTY), '| conf median', round(out[f'{k.upper()}_CONF'].median(), 2),
          '| conf<0.5:', int((out[f'{k.upper()}_CONF'] < 0.5).sum()))
for a, b in [('HEALTH', 'ENFORCEMENT'), ('HEALTH', 'PREVALENCE'), ('ENFORCEMENT', 'PREVALENCE')]:
    t1 = set(out.nsmallest(10, a + '_RANK').COUNTY); t2 = set(out.nsmallest(10, b + '_RANK').COUNTY)
    print(f'{a} vs {b}: rho = {stats.spearmanr(out[a + "_SCORE"], out[b + "_SCORE"])[0]:.2f}, top-10 shared = {len(t1 & t2)}')

# ---- sensitivity: alternative weights and standardization
LR = pd.DataFrame(index=Z.index)
for s, (col, *_) in SRC.items():
    v = cty[col].astype(float); ok = v.notna(); st = v[ok].sum() / pop[ok.values].sum()
    LR[s] = np.where(ok, np.log((v + 0.5) / pop / st), np.nan)
sens = []
for k in LENS:
    base = out[f'{k.upper()}_SCORE']; top = set(out.nsmallest(10, f'{k.upper()}_RANK').COUNTY)
    var = {'Equal weights': ({s: 1 for s in W[k]}, Z), 'Mean of six scores (Draft 17 rule)': ({s: np.mean([S.loc[SRC[s][1], d] for d in ['P', 'GC', 'GI', 'DC']] + [SRC[s][5] or S.loc[SRC[s][1], 'TS'], SRC[s][LENS[k]]]) / 4 for s in W[k]}, Z),
           'Log ratio instead of range': (W[k], LR), 'Rank (percentile) instead of range': (W[k], Z.rank(pct=True))}
    if len(W[k]) > 2: var.update({'Leave out: ' + s: ({t: W[k][t] for t in W[k] if t != s}, Z) for s in W[k]})
    for nm, (wts, Zm) in var.items():
        sc, _ = score(wts, Zm); rk = sc.rank(ascending=False, method='first')
        sens.append({'Pedigree': k, 'Variant': nm, 'Spearman with main': round(stats.spearmanr(sc, base)[0], 3), 'Top-10 shared': len(top & set(rk[rk <= 10].index))})
SENS = pd.DataFrame(sens); print(SENS.to_string(index=False))

# ---- MCLP on drive times between county population centers
od = pd.read_csv(RES / 'Alabama_County_OD_DriveTime.csv'); geo = cty.GEOID.astype(int).tolist(); n = len(geo); idx = {g: i for i, g in enumerate(geo)}
for c in ('Origin_GEOID', 'Dest_GEOID'):
    od[c] = od[c].astype(str).str.extract(r'(\d+)')[0].astype(int); od[c] = np.where(od[c] < 1000, od[c] + 1000, od[c])
M = np.full((n, n), np.nan)
for o, d, t in od[['Origin_GEOID', 'Dest_GEOID', 'Total_Minutes']].itertuples(index=False):
    if o in idx and d in idx: M[idx[o], idx[d]] = t
np.fill_diagonal(M, np.where(np.isnan(np.diag(M)), 0, np.diag(M))); M = np.fmin(M, M.T)

def mclp(w, T, p):
    cov = M <= T; m = gp.Model(); m.Params.OutputFlag = 0; m.Params.MIPGap = 0
    x = m.addVars(n, vtype=GRB.BINARY); y = m.addVars(n, vtype=GRB.BINARY)
    for i in range(n): m.addConstr(y[i] <= gp.quicksum(x[j] for j in np.flatnonzero(cov[i])))
    m.addConstr(x.sum() == p); m.setObjective(gp.quicksum(w[i] * y[i] for i in range(n)), GRB.MAXIMIZE); m.optimize()
    assert m.Status == GRB.OPTIMAL
    return [j for j in range(n) if x[j].X > 0.5]
cs = lambda w, sel, T: 100 * w[(M[:, sel] <= T).any(axis=1)].sum() / w.sum()

def run(LW, tag):
    rows, cross = [], []
    for T in (30, 45, 60):
        for p in (1, 2, 3, 5, 7, 10, 15):
            sels = {}
            for L, w in LW.items():
                sel = mclp(w, T, p); sels[L] = set(sel)
                rows.append({'Demand': tag, 'T (min)': T, 'p': p, 'Lens': L, 'Coverage (%)': round(cs(w, sel, T), 2),
                             'Selected counties': '; '.join(sorted(cty.COUNTY.iloc[sel]))})
                for E, w2 in LW.items():
                    cross.append({'Demand': tag, 'T (min)': T, 'p': p, 'Optimized for': L, 'Evaluated on': E, 'Coverage (%)': cs(w2, sel, T)})
            for a, b in [('Health', 'Enforcement'), ('Health', 'Prevalence'), ('Enforcement', 'Prevalence')]:
                rows[-1].setdefault('_', None)
                rows.append({'Demand': tag, 'T (min)': T, 'p': p, 'Lens': f'Shared sites: {a} & {b}', 'Coverage (%)': np.nan,
                             'Selected counties': len(sels[a] & sels[b])})
    MC, CR = pd.DataFrame(rows).drop(columns='_', errors='ignore'), pd.DataFrame(cross)
    opt = CR[CR['Optimized for'] == CR['Evaluated on']].set_index(['T (min)', 'p', 'Evaluated on'])['Coverage (%)']
    CR['Loss vs optimum (pp)'] = [opt[(t, p, e)] - c for t, p, e, c in zip(CR['T (min)'], CR.p, CR['Evaluated on'], CR['Coverage (%)'])]
    off = CR[CR['Optimized for'] != CR['Evaluated on']]
    summ = off.groupby(['Optimized for', 'Evaluated on'])['Loss vs optimum (pp)'].agg(['median', 'max']).round(1).reset_index()
    worst = off.groupby(['T (min)', 'p', 'Optimized for'])['Loss vs optimum (pp)'].max().groupby('Optimized for').agg(['median', 'max']).round(1).reset_index()
    return MC, CR, summ, worst

LW = {k: out[f'{k.upper()}_SCORE'].values for k in LENS}
LWP = {k: out[f'{k.upper()}_SCORE'].values * pop for k in LENS}
MC, CR, SUMM, WORST = run(LW, 'Pedigree score')
MCp, CRp, SUMMp, WORSTp = run(LWP, 'Pedigree score x population')
print(SUMM.to_string(index=False)); print(WORST.to_string(index=False))
print('pop-weighted sensitivity'); print(WORSTp.to_string(index=False))
sh = MC[MC.Lens.str.startswith('Shared')]
print(sh.groupby('Lens')['Selected counties'].agg(['median', 'min', 'max']))
with pd.ExcelWriter(RES / 'Pedigree_Lens_Allocation.xlsx') as xw:
    out.to_excel(xw, sheet_name='County_Scores', index=False); wt.to_excel(xw, sheet_name='Source_Weights')
    SENS.to_excel(xw, sheet_name='Sensitivity', index=False)
    MC.to_excel(xw, sheet_name='MCLP', index=False); CR.to_excel(xw, sheet_name='Cross_Lens', index=False)
    SUMM.to_excel(xw, sheet_name='Loss_Summary', index=False); WORST.to_excel(xw, sheet_name='Worst_Case_Loss', index=False)
    MCp.to_excel(xw, sheet_name='MCLP_PopWeighted', index=False); SUMMp.to_excel(xw, sheet_name='Loss_Summary_PopWeighted', index=False)
    WORSTp.to_excel(xw, sheet_name='Worst_Case_PopWeighted', index=False)

# ---- confidence: county characteristics and treatment access (21 OTPs in 15 counties; ADMH 2019 directory, D. White review)
otp = pd.read_csv(ROOT / 'data/facilities/OTP_Geocoded.csv', dtype={'County GEOID': str})
otp_cty = set(otp.loc[otp.ADMH_2019, 'County GEOID'].astype(int)); has_otp = np.array([g in otp_cty for g in geo])
near = np.nanmin(M[:, has_otp], axis=1)
acc = []
def partial(x, y, z):
    rx = stats.rankdata(x); ry = stats.rankdata(y); rz = stats.rankdata(z)
    ex = rx - np.polyval(np.polyfit(rz, rx, 1), rz); ey = ry - np.polyval(np.polyfit(rz, ry, 1), rz)
    return stats.pearsonr(ex, ey)[0]
for k in LENS:
    c = out[f'{k.upper()}_CONF'].values; low = c < 0.5
    row = {'Pedigree': k, 'Median confidence': round(np.median(c), 2), 'Counties below 0.50': int(low.sum()),
           'Low-confidence counties with an OTP': int((low & has_otp).sum()), 'Other counties with an OTP': int((~low & has_otp).sum()),
           'Median minutes to nearest OTP county, low': round(np.median(near[low]), 1) if low.any() else np.nan,
           'Median minutes to nearest OTP county, other': round(np.median(near[~low]), 1),
           'Mann-Whitney p': round(stats.mannwhitneyu(near[low], near[~low]).pvalue, 3) if low.sum() > 1 else np.nan,
           'Mean % Black, low': round(cty.PCT_BLACK[low].mean(), 1) if low.any() else np.nan, 'Mean % Black, other': round(cty.PCT_BLACK[~low].mean(), 1)}
    for v in ['POP2019', 'PCT_POV', 'NCHS_CODE', 'PCT_BLACK']:
        row[f'rho {v}'] = round(stats.spearmanr(c, cty[v])[0], 2)
        if v != 'POP2019': row[f'partial rho {v} | log pop'] = round(partial(c, cty[v].values, np.log(pop)), 2)
    acc.append(row)
ACC = pd.DataFrame(acc); print(ACC.T.to_string())
print('OTP counties:', len(otp_cty), '| nonmetropolitan OTP counties:', int((has_otp & (cty.NCHS_CODE.values >= 5)).sum()))
with pd.ExcelWriter(RES / 'Pedigree_Lens_Allocation.xlsx', mode='a', engine='openpyxl') as xw:
    ACC.to_excel(xw, sheet_name='Confidence_Access', index=False)

# ---- sensitivity: NCHS modeled overdose mortality (67 counties) in place of observed deaths, same weight (Draft 19)
mod = pd.read_csv(ROOT / 'data/cdr_county_2019/NCHS_Modeled_Overdose_Mortality_2019.csv', dtype={'GEOID': str})
mrate = cty.GEOID.astype(int).map(dict(zip(mod.GEOID.astype(int), mod.Modeled_rate))).astype(float)
assert mrate.notna().all()
Zm = Z.copy(); Zm['Overdose deaths'] = ((mrate - mrate.min()) / (mrate.max() - mrate.min())).values
A_obs = A.copy(); A['Overdose deaths'] = 1.0           # modeled estimates exist for every county
modrows, LWm = [], {}
for k in LENS:
    sc, cf = score(W[k], Zm); LWm[k] = sc.values
    base = out[f'{k.upper()}_SCORE']; rk = sc.rank(ascending=False, method='first')
    t_main = set(out.nsmallest(10, f'{k.upper()}_RANK').COUNTY); t_mod = set(rk[rk <= 10].index)
    modrows.append({'Pedigree': k, 'Spearman with main': round(stats.spearmanr(sc, base)[0], 3), 'Top-10 shared': len(t_main & t_mod),
                    'Top 10 (modeled deaths)': ', '.join(rk.sort_values().index[:10]), 'Entering top 10': ', '.join(sorted(t_mod - t_main)),
                    'Leaving top 10': ', '.join(sorted(t_main - t_mod)), 'Median confidence (modeled)': round(float(np.median(cf)), 2),
                    'Counties below 0.50 (modeled)': int((cf < 0.5).sum())})
    out[f'{k.upper()}_SCORE_MODELED'] = sc.values; out[f'{k.upper()}_CONF_MODELED'] = cf.values
A = A_obs
MODS = pd.DataFrame(modrows); print(MODS.T.to_string())
MCm, CRm, SUMMm, WORSTm = run(LWm, 'Pedigree score, modeled deaths')
key = ['T (min)', 'p', 'Lens']
a_ = MC[~MC.Lens.str.startswith('Shared')].set_index(key)['Selected counties']; b_ = MCm[~MCm.Lens.str.startswith('Shared')].set_index(key)['Selected counties']
SITE = pd.DataFrame({'Main': a_, 'Modeled deaths': b_}).reset_index()
SITE['Shared sites'] = [len(set(x.split('; ')) & set(y.split('; '))) for x, y in zip(SITE.Main, SITE['Modeled deaths'])]
SITE['Same sites'] = SITE.Main == SITE['Modeled deaths']
# how well the main allocation serves the modeled-death surface (loss vs. its own optimum)
lossm = []
for (T, p, L), sel in a_.items():
    selj = [cty.COUNTY.tolist().index(c) for c in sel.split('; ')]
    optm = MCm[(MCm['T (min)'] == T) & (MCm.p == p) & (MCm.Lens == L)]['Coverage (%)'].iloc[0]
    lossm.append({'T (min)': T, 'p': p, 'Lens': L, 'Loss on modeled surface (pp)': round(optm - cs(LWm[L], selj, T), 2)})
LOSSM = pd.DataFrame(lossm)
print(SITE.groupby('Lens')[['Shared sites', 'Same sites']].agg(['mean', 'sum']).round(2).to_string())
print(LOSSM.groupby('Lens')['Loss on modeled surface (pp)'].agg(['median', 'max']).round(1).to_string())
print(SITE[(SITE['T (min)'] == 45) & (SITE.p == 7)].to_string(index=False))
print(WORSTm.to_string(index=False))
with pd.ExcelWriter(RES / 'Pedigree_Lens_Allocation.xlsx', mode='a', engine='openpyxl') as xw:
    MODS.to_excel(xw, sheet_name='Modeled_Deaths', index=False); SITE.to_excel(xw, sheet_name='Modeled_Deaths_Sites', index=False)
    LOSSM.to_excel(xw, sheet_name='Modeled_Deaths_Loss', index=False); WORSTm.to_excel(xw, sheet_name='Modeled_Deaths_WorstCase', index=False)
out.to_csv(RES / 'Pedigree_Lens_County.csv', index=False)
