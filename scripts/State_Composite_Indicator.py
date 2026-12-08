"""Pedigree-weighted composite indicator, county confidence, sensitivity variants and MCLP comparison (Paper 3, Draft 16).

Inputs: results/Alabama_County_Join_2019.csv, results/Pedigree_Rescored_GC_GI.csv, results/Alabama_County_OD_DriveTime.csv
Outputs: results/Composite_Indicator_County.csv, Composite_Indicator_Sensitivity.csv, Composite_Indicator_Source_Weights.csv, Composite_Lens_Allocation.xlsx
Method: each source's county rate is a log ratio to the statewide rate of reporting counties; sources are weighted by the mean of
their six source-level pedigree scores (P, GC, GI, TS, DC, and PC for the target 'recorded drug-related harm and activity') / 4; completeness is
applied county by county (suppressed or missing = left out, not zero). Confidence = share of total source weight observed in a county.
"""
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
import gurobipy as gp
from gurobipy import GRB
ROOT = Path(__file__).resolve().parent.parent; RES = ROOT / 'results'
cty = pd.read_csv(RES / 'Alabama_County_Join_2019.csv'); S = pd.read_csv(RES / 'Pedigree_Rescored_GC_GI.csv').set_index('Profile')
SRC = {'Drug arrests': ('ARR_ALL', 'E01-C2', 2), 'Overdose deaths': ('DTH_N', 'H01', 4), 'EMS overdose incidents': ('EMS_N', 'H02', 3),
       'ED overdose visits': ('ER_N', 'H03', 3), 'Poison center exposures': ('APIC_N', 'H04', 2), 'Insured overdoses': ('HOD_N', 'H05', 3),
       'SUD treatment': ('SUD_N', 'S03', 2)}   # name: (count field, profile supplying P/GC/GI/TS/DC, PC for recorded drug-related harm and activity)
W = {s: np.mean([S.loc[pr, d] for d in ['P', 'GC', 'GI', 'TS', 'DC']] + [pc]) / 4 for s, (col, pr, pc) in SRC.items()}
pop = cty.POP2019.astype(float).values
X = pd.DataFrame(index=cty.COUNTY)
for s, (col, pr, pc) in SRC.items():
    v = cty[col].astype(float); ok = v.notna(); state = v[ok].sum() / pop[ok.values].sum()
    X[s] = np.where(ok, np.log((v + 0.5) / pop / state), np.nan)
A = X.notna().astype(float)
def combine(wts, cols=None):
    cols = cols or list(wts); wv = np.array([wts[c] for c in cols]); a = A[cols].values
    lrr = (np.where(a > 0, X[cols].values, 0) * wv).sum(axis=1) / (a * wv).sum(axis=1)
    return pd.Series(lrr, index=X.index), pd.Series((a * wv).sum(axis=1) / wv.sum(), index=X.index)
LRR, CONF = combine(W)
out = pd.DataFrame({'GEOID': cty.GEOID, 'COUNTY': cty.COUNTY, 'POP2019': pop, 'LOG_RR': LRR.values, 'RR': np.exp(LRR.values),
                    'COMPOSITE_DEMAND': pop * np.exp(LRR.values), 'CONFIDENCE': CONF.values, 'N_SOURCES': A.sum(axis=1).values})
for s in SRC: out['HAS_' + SRC[s][0]] = A[s].values.astype(int)
out['RANK'] = out.RR.rank(ascending=False, method='first').astype(int)
out.to_csv(RES / 'Composite_Indicator_County.csv', index=False)
pd.DataFrame({'weight': W}).to_csv(RES / 'Composite_Indicator_Source_Weights.csv')
top = set(out.nsmallest(10, 'RANK').COUNTY); rows = []
var = {'Pedigree weights (main)': (W, None), 'Equal weights': ({s: 1 for s in SRC}, None), 'Phenomenon correspondence only': ({s: SRC[s][2] / 4 for s in SRC}, None),
       'Without arrests': (W, [s for s in SRC if s != 'Drug arrests']), 'Tier 1-2 sources only': (W, ['EMS overdose incidents', 'ED overdose visits', 'SUD treatment'])}
var.update({'Leave out: ' + s: (W, [t for t in SRC if t != s]) for s in SRC})
for k, (wts, cols) in var.items():
    l, _ = combine(wts, cols); rk = l.rank(ascending=False, method='first')
    rows.append({'Variant': k, 'Spearman with main': round(stats.spearmanr(l, LRR)[0], 3), 'Top-10 shared with main': len(top & set(rk[rk <= 10].index))})
pd.DataFrame(rows).to_csv(RES / 'Composite_Indicator_Sensitivity.csv', index=False)
for v in ['PCT_BLACK', 'PCT_POV', 'NCHS_CODE', 'POP2019']:
    r, p = stats.spearmanr(CONF, cty[v]); print(f'confidence vs {v}: rho = {r:.2f}, p = {p:.3f}')
# ---- MCLP: combined vs single-source lenses
od = pd.read_csv(RES / 'Alabama_County_OD_DriveTime.csv'); geo = cty.GEOID.astype(int).tolist(); n = len(geo); idx = {g: i for i, g in enumerate(geo)}
for c in ('Origin_GEOID', 'Dest_GEOID'):
    od[c] = od[c].astype(str).str.extract(r'(\d+)')[0].astype(int); od[c] = np.where(od[c] < 1000, od[c] + 1000, od[c])
M = np.full((n, n), np.nan)
for o, d, t in od[['Origin_GEOID', 'Dest_GEOID', 'Total_Minutes']].itertuples(index=False):
    if o in idx and d in idx: M[idx[o], idx[d]] = t
np.fill_diagonal(M, np.where(np.isnan(np.diag(M)), 0, np.diag(M))); M = np.fmin(M, M.T)
LW = {'Enforcement (arrests)': cty.ARR_ALL.fillna(0).values.astype(float), 'Health (ED visits)': cty.ER_N.fillna(0).values.astype(float),
      'Health (SUD treatment)': cty.SUD_N.fillna(0).values.astype(float), 'Composite (pedigree-weighted)': out.COMPOSITE_DEMAND.values}
def mclp(w, T, p):
    cov = M <= T; m = gp.Model(); m.Params.OutputFlag = 0; m.Params.MIPGap = 0
    x = m.addVars(n, vtype=GRB.BINARY); y = m.addVars(n, vtype=GRB.BINARY)
    for i in range(n): m.addConstr(y[i] <= gp.quicksum(x[j] for j in np.flatnonzero(cov[i])))
    m.addConstr(x.sum() == p); m.setObjective(gp.quicksum(w[i] * y[i] for i in range(n)), GRB.MAXIMIZE); m.optimize()
    return [j for j in range(n) if x[j].X > 0.5]
cs = lambda w, sel, T: 100 * w[(M[:, sel] <= T).any(axis=1)].sum() / w.sum()
lowc = (out.CONFIDENCE < 0.5).values; rows, cross = [], []
for T in (30, 45, 60):
    for p in (1, 2, 3, 5, 7, 10, 13):
        for L, w in LW.items():
            sel = mclp(w, T, p); cm = (M[:, sel] <= T).any(axis=1)
            rows.append({'T (min)': T, 'p': p, 'Lens': L, 'Coverage (%)': cs(w, sel, T), 'Selected counties': '; '.join(sorted(cty.COUNTY.iloc[sel])), 'Low-confidence counties covered': int((cm & lowc).sum())})
            for E, w2 in LW.items(): cross.append({'T (min)': T, 'p': p, 'Optimized for': L, 'Evaluated on': E, 'Coverage (%)': cs(w2, sel, T)})
MC, CR = pd.DataFrame(rows), pd.DataFrame(cross)
opt = CR[CR['Optimized for'] == CR['Evaluated on']].set_index(['T (min)', 'p', 'Evaluated on'])['Coverage (%)']
CR['Loss vs optimum (pp)'] = [opt[(t, p, e)] - c for t, p, e, c in zip(CR['T (min)'], CR.p, CR['Evaluated on'], CR['Coverage (%)'])]
off = CR[CR['Optimized for'] != CR['Evaluated on']]
summ = off.groupby(['Optimized for', 'Evaluated on'])['Loss vs optimum (pp)'].agg(['median', 'max']).round(1)
with pd.ExcelWriter(RES / 'Composite_Lens_Allocation.xlsx') as xw:
    MC.to_excel(xw, sheet_name='MCLP', index=False); CR.to_excel(xw, sheet_name='Cross_Lens', index=False); summ.reset_index().to_excel(xw, sheet_name='Loss_Summary', index=False)
print(summ.to_string())
