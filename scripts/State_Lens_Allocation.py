# ===================== STATE CELL: Enforcement vs. health lens allocation (Alabama counties, 2019) =====================
# Same models for both lenses: MCLP (primary), minimum-p / LSCP (companion), regional and existing-network comparisons.
# Run in the ArcGIS Pro notebook:  exec(open(r"<this file>", encoding="utf-8").read())
from pathlib import Path
import re
import numpy as np, pandas as pd
import gurobipy as gp
from gurobipy import GRB

BOX = Path(__file__).resolve().parent.parent if "__file__" in globals() else Path(".")   # repository root
OD_CSV = BOX / "results" / "Alabama_County_OD_DriveTime.csv"   # <- your OD Cost Matrix export
JOIN_CSV = BOX / "results" / "Alabama_County_Join_2019.csv"
TF_XLSX = BOX / "data" / "facilities" / "Alabama_2019_NSSATS_and_Task_Force_Divisions.xlsx"
OUT = BOX / "results" / "State_Lens_Allocation_Results.xlsx"

# OD column names (edit if your export differs)
OD_ORIG, OD_DEST, OD_MIN, OD_MILES = "Origin_GEOID", "Dest_GEOID", "Total_Minutes", "Total_Miles"

T_LIST = [30, 45, 60]                 # coverage standards (minutes)
P_LIST = [1, 2, 3, 5, 7, 10, 15]      # 7 = ADETF regional divisions; 15 = counties with an OTP in the ADMH 2019 directory (21 programs)
LENSES = {                            # lens name: (count field, rate field, suppression flag)
    "Enforcement (arrests)":   ("ARR_ALL", "ARR_R100K", "ARR_SUP"),
    "Health (ER visits)":      ("ER_N",    "ER_R100K",  "ER_SUP"),
    "Health (SUD treatment)":  ("SUD_N",   "SUD_R100K", "SUD_SUP"),   # sensitivity lens
}
# Opioid treatment programs in 2019 (D. White review of the 2019 ADMH Level I-O directory and the SAMHSA 2019 survey directory).
# Each county with at least one program is one site of the reference network.
OTP_CSV = BOX / "data" / "facilities" / "OTP_Geocoded.csv"

norm = lambda s: re.sub(r"[^a-z]", "", str(s).lower())

# ---------------- data ----------------
cty = pd.read_csv(JOIN_CSV)
cty["GEOID"] = cty["GEOID"].astype(int)
geo = cty["GEOID"].tolist(); n = len(geo); idx = {g: i for i, g in enumerate(geo)}
name2geo = {norm(c): g for c, g in zip(cty.COUNTY, cty.GEOID)}
assert n == 67, n

od = pd.read_csv(OD_CSV)
for c in (OD_ORIG, OD_DEST):
    od[c] = od[c].astype(str).str.extract(r"(\d+)")[0].astype(int)
    od[c] = np.where(od[c] < 1000, od[c] + 1000, od[c])          # accept 3-digit county FIPS
M = np.full((n, n), np.nan); MI = np.full((n, n), np.nan)
for o, d, t, mi in od[[OD_ORIG, OD_DEST, OD_MIN, OD_MILES]].itertuples(index=False):
    if o in idx and d in idx: M[idx[o], idx[d]] = t; MI[idx[o], idx[d]] = mi
np.fill_diagonal(M, np.where(np.isnan(np.diag(M)), 0.0, np.diag(M))); np.fill_diagonal(MI, np.where(np.isnan(np.diag(MI)), 0.0, np.diag(MI)))
missing = int(np.isnan(M).sum())
if missing:
    M = np.fmin(M, M.T)                                         # fill one-direction gaps with the reverse trip
    assert not np.isnan(M).any(), f"{int(np.isnan(M).sum())} OD pairs still missing"
print(f"Counties: {n} | OD pairs filled from reverse direction: {missing} | max drive time {np.nanmax(M):.0f} min")

tf = pd.read_excel(TF_XLSX, sheet_name="ADETF divisions by county")
region = {name2geo[norm(c)]: r for c, r in zip(tf.County, tf["Regional division"])}
assert len(region) == 67, "ADETF region list does not cover all 67 counties"
otp = pd.read_csv(OTP_CSV, dtype={"County GEOID": str})
ROSTERS = {"ADMH 2019": sorted(set(otp.loc[otp.ADMH_2019, "County GEOID"].astype(int))),
           "SAMHSA 2019": sorted(set(otp.loc[otp.SAMHSA_2019, "County GEOID"].astype(int)))}
# geography check: MedMark (Newton) assigned to Dale County, as filed in the ADMH directory
_dale = otp.loc[otp.ADMH_2019].copy(); _dale.loc[_dale.ID.astype(str) == "04", "County GEOID"] = "01045"
ROSTERS["ADMH 2019, MedMark in Dale"] = sorted(set(_dale["County GEOID"].astype(int)))
otp_geo = ROSTERS["ADMH 2019"]
print(f"ADETF divisions: {sorted(set(region.values()))} | OTP counties: " + "; ".join(f"{k} {len(v)}" for k, v in ROSTERS.items()))


def demand(lens, form, supp):
    """form: 'count' or 'rate'; supp: 'zero' (suppressed = no demand) or 'floor' (smallest published value)."""
    cnt, rate, flag = LENSES[lens]
    v = cty[cnt if form == "count" else rate].astype(float).copy()
    miss = v.isna()
    if supp == "floor":
        v[miss] = v[~miss & (v > 0)].min()
    else:
        v[miss] = 0.0
    return v.to_numpy(), int(miss.sum())


def solve_mclp(w, T, p, fixed_regions=False):
    cov = M <= T                                                  # cov[i, j]: site j covers county i
    m = gp.Model(); m.Params.OutputFlag = 0; m.Params.MIPGap = 0
    x = m.addVars(n, vtype=GRB.BINARY); y = m.addVars(n, vtype=GRB.BINARY)
    for i in range(n):
        m.addConstr(y[i] <= gp.quicksum(x[j] for j in np.flatnonzero(cov[i])))
    if fixed_regions:                                             # one site in each ADETF division
        for r in sorted(set(region.values())):
            m.addConstr(gp.quicksum(x[idx[g]] for g in geo if region[g] == r) == 1)
    else:
        m.addConstr(x.sum() == p)
    m.setObjective(gp.quicksum(w[i] * y[i] for i in range(n)), GRB.MAXIMIZE); m.optimize()
    assert m.Status == GRB.OPTIMAL
    sel = [j for j in range(n) if x[j].X > 0.5]
    return sel, m


def covered_share(w, sel, T):
    c = (M[:, sel] <= T).any(axis=1) if sel else np.zeros(n, bool)
    return 100 * w[c].sum() / w.sum(), int(c.sum())


def lscp(w, T, share=100.0):
    """Minimum number of sites covering at least `share` % of demand (share = 100 -> classic LSCP on positive demand)."""
    cov = M <= T
    m = gp.Model(); m.Params.OutputFlag = 0; m.Params.MIPGap = 0
    x = m.addVars(n, vtype=GRB.BINARY); y = m.addVars(n, vtype=GRB.BINARY)
    for i in range(n):
        m.addConstr(y[i] <= gp.quicksum(x[j] for j in np.flatnonzero(cov[i])))
    m.addConstr(gp.quicksum(w[i] * y[i] for i in range(n)) >= share / 100 * w.sum() - 1e-6)
    m.setObjective(x.sum(), GRB.MINIMIZE); m.optimize()
    assert m.Status == GRB.OPTIMAL
    return int(round(m.ObjVal)), [j for j in range(n) if x[j].X > 0.5]


names = lambda sel: "; ".join(sorted(cty.COUNTY.iloc[j] for j in sel))
rows, cross, lscp_rows, exist_rows, reg_rows = [], [], [], [], []
for form in ("count", "rate"):
    for supp in ("zero", "floor"):
        W = {lens: demand(lens, form, supp)[0] for lens in LENSES}
        for T in T_LIST:
            for lens, w in W.items():
                # --- MCLP over the budget range
                for p in P_LIST:
                    sel, mod = solve_mclp(w, T, p)
                    pct, ncov = covered_share(w, sel, T)
                    rows.append({"Demand form": form, "Suppressed": supp, "T (min)": T, "Lens": lens, "p": p,
                                 "Coverage (%)": pct, "Counties covered": ncov, "Selected counties": names(sel),
                                 "ADETF divisions with a site": len({region[geo[j]] for j in sel}), "Solver": "Gurobi " + ".".join(map(str, gp.gurobi.version()))})
                    # cross-lens: how much of every other lens's demand this allocation covers
                    for other, w2 in W.items():
                        cross.append({"Demand form": form, "Suppressed": supp, "T (min)": T, "p": p, "Optimized for": lens,
                                      "Evaluated on": other, "Coverage (%)": covered_share(w2, sel, T)[0]})
                # --- LSCP / minimum p
                for share in (80, 90, 100):
                    k, sel = lscp(w, T, share)
                    lscp_rows.append({"Demand form": form, "Suppressed": supp, "T (min)": T, "Lens": lens,
                                      "Target coverage (%)": share, "Minimum p": k, "Selected counties": names(sel)})
                # --- existing OTP network vs. optimal with the same number of sites (one row per roster)
                for rname, rgeo in ROSTERS.items():
                    otp_sel = [idx[g] for g in rgeo]
                    opt_sel, _ = solve_mclp(w, T, len(otp_sel))
                    exist_rows.append({"Demand form": form, "Suppressed": supp, "T (min)": T, "Lens": lens, "Roster": rname,
                                       "Sites (counties)": len(otp_sel),
                                       "Existing OTP counties coverage (%)": covered_share(w, otp_sel, T)[0],
                                       "Optimal same-p coverage (%)": covered_share(w, opt_sel, T)[0],
                                       "Optimal same-p counties": names(opt_sel)})
                # --- ADETF structure: one site per division vs. unconstrained p = 7
                reg_sel, _ = solve_mclp(w, T, 7, fixed_regions=True)
                free_sel, _ = solve_mclp(w, T, 7)
                reg_rows.append({"Demand form": form, "Suppressed": supp, "T (min)": T, "Lens": lens,
                                 "One per ADETF division (%)": covered_share(w, reg_sel, T)[0],
                                 "Unconstrained p = 7 (%)": covered_share(w, free_sel, T)[0],
                                 "One-per-division counties": names(reg_sel), "Unconstrained counties": names(free_sel),
                                 "Divisions used (unconstrained)": len({region[geo[j]] for j in free_sel})})
        print(f"done: {form} demand, suppressed = {supp}")

res = pd.DataFrame(rows); cr = pd.DataFrame(cross); ls = pd.DataFrame(lscp_rows); ex = pd.DataFrame(exist_rows); rg = pd.DataFrame(reg_rows)
# overlap between enforcement and ER-visit allocations at the same settings
key = ["Demand form", "Suppressed", "T (min)", "p"]
e = res[res.Lens == "Enforcement (arrests)"].set_index(key)["Selected counties"]
h = res[res.Lens == "Health (ER visits)"].set_index(key)["Selected counties"]
ov = pd.DataFrame({"Enforcement": e, "Health (ER)": h}).reset_index()
ov["Shared"] = [len(set(a.split("; ")) & set(b.split("; "))) for a, b in zip(ov.Enforcement, ov["Health (ER)"])]
ov["Jaccard"] = [len(set(a.split("; ")) & set(b.split("; "))) / len(set(a.split("; ")) | set(b.split("; "))) for a, b in zip(ov.Enforcement, ov["Health (ER)"])]

OUT.parent.mkdir(parents=True, exist_ok=True)
with pd.ExcelWriter(OUT) as xw:
    res.to_excel(xw, sheet_name="MCLP", index=False); cr.to_excel(xw, sheet_name="Cross_Lens", index=False); ov.to_excel(xw, sheet_name="Overlap", index=False)
    ls.to_excel(xw, sheet_name="Min_p_LSCP", index=False); ex.to_excel(xw, sheet_name="Existing_OTP", index=False); rg.to_excel(xw, sheet_name="ADETF_Regions", index=False)
print(f"\n{len(res)} MCLP scenarios solved to optimality with Gurobi {'.'.join(map(str, gp.gurobi.version()))}. Saved: {OUT}")

# ---------------- headline summary (counts, suppressed = zero) ----------------
b = res[(res["Demand form"] == "count") & (res.Suppressed == "zero")]
print("\nMCLP coverage (%), counts, suppressed counties = 0:")
print(b.pivot_table(index=["T (min)", "p"], columns="Lens", values="Coverage (%)").round(1).to_string())
c = cr[(cr["Demand form"] == "count") & (cr.Suppressed == "zero") & (cr.p.isin([7, 15]))]
print("\nCross-lens coverage (%), p = 7 and 15:")
print(c.pivot_table(index=["T (min)", "p", "Optimized for"], columns="Evaluated on", values="Coverage (%)").round(1).to_string())
print("\nOverlap of enforcement and ER-visit allocations (Jaccard), counts, suppressed = 0:")
print(ov[(ov["Demand form"] == "count") & (ov.Suppressed == "zero")].pivot_table(index="p", columns="T (min)", values="Jaccard").round(2).to_string())
