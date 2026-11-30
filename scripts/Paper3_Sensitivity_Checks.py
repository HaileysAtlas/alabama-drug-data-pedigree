import pandas as pd, numpy as np, geopandas as gpd, openpyxl
from scipy import stats
U=''
SP='scripts/maps/'
d=pd.read_csv('results/Alabama_County_Join_2019.csv',dtype={'GEOID':str})
out={}
# ---------- 1. loss distribution
cl=pd.DataFrame(list(openpyxl.load_workbook('results/State_Lens_Allocation_Results.xlsx',read_only=True)['Cross_Lens'].iter_rows(values_only=True))[1:],
   columns=['form','sup','T','p','opt','eval','cov'])
print(cl.opt.unique(), cl.form.unique(), cl.sup.unique())
def losses(form,a,b):
    s=cl[(cl.form==form)&(cl.sup=='zero')]
    own=s[(s.opt==b)&(s['eval']==b)].set_index(['T','p'])['cov']; oth=s[(s.opt==a)&(s['eval']==b)].set_index(['T','p'])['cov']
    return (own-oth)
E,H,S='Enforcement (arrests)','Health (ER visits)','Health (SUD treatment)'
for form in ['count','rate']:
    L1=losses(form,E,H); L2=losses(form,H,E); L=pd.concat([L1,L2])
    L3=pd.concat([losses(form,E,S),losses(form,S,E)])
    print(form,'E<->H n',len(L),'median %.1f'%L.median(),'IQR %.1f-%.1f'%(L.quantile(.25),L.quantile(.75)),'max %.1f'%L.max(),'>5:',(L>5).sum(),'>=1:',(L>=1).sum(), 'zero(<0.05):',(L<0.05).sum())
    print('   E<->S median %.1f max %.1f >5: %d of %d'%(L3.median(),L3.max(),(L3>5).sum(),len(L3)))
    print('   p7 T45: ER loss of enf alloc %.1f ; arrest loss of ER alloc %.1f'%(L1.loc[(45,7)],L2.loc[(45,7)]))
    for T in (30,45,60):
        x=pd.concat([L1.xs(T,level=0),L2.xs(T,level=0)]); print('   T',T,'median %.1f max %.1f'%(x.median(),x.max()))
# rate-based own coverage p7 T45
m=pd.DataFrame(list(openpyxl.load_workbook('results/State_Lens_Allocation_Results.xlsx',read_only=True)['MCLP'].iter_rows(values_only=True))[1:],
   columns=['form','sup','T','lens','p','cov','ncov','sel','div','solver'])
print(m[(m.form=='rate')&(m.sup=='zero')&(m['T']==45)&(m.p==7)][['lens','cov','sel']].to_string())
ov=pd.DataFrame(list(openpyxl.load_workbook('results/State_Lens_Allocation_Results.xlsx',read_only=True)['Overlap'].iter_rows(values_only=True))[1:],columns=['form','sup','T','p','E','H','sh','J'])
for form in ['count','rate']:
    s=ov[(ov.form==form)&(ov.sup=='zero')]; print(form,'Jaccard<0.5:',(s.J<0.5).sum(),'of',len(s),'J==1:',(s.J==1).sum(),'median',s.J.median())
# ---------- 2. EB smoothing of lens rankings
k=d[['COUNTY','POP2019','ARR_ALL','ER_N','SUD_N','ARR_R100K','ER_R100K','SUD_R100K']].dropna(subset=['ARR_R100K','ER_R100K','SUD_R100K']).copy()
print('n lens counties',len(k))
def eb(y,n):
    r=y/n; R=y.sum()/n.sum(); nb=n.mean()
    s2=(n*(r-R)**2).sum()/n.sum()-R/nb; s2=max(s2,0)
    w=s2/(s2+R/n); return (w*r+(1-w)*R)*1e5, w
k['ARR_EB'],k['wA']=eb(k.ARR_ALL,k.POP2019); k['ER_EB'],k['wE']=eb(k.ER_N,k.POP2019); k['SUD_EB'],k['wS']=eb(k.SUD_N,k.POP2019)
top=lambda c: set(k.nlargest(10,c).COUNTY)
jac=lambda a,b: len(a&b)/len(a|b)
rawA,rawE,rawS=top('ARR_R100K'),top('ER_R100K'),top('SUD_R100K'); ebA,ebE,ebS=top('ARR_EB'),top('ER_EB'),top('SUD_EB')
print('raw top10 A',sorted(rawA)); print('raw top10 E',sorted(rawE))
print('EB  top10 A',sorted(ebA)); print('EB  top10 E',sorted(ebE))
print('raw J(A,E) %.2f shared %d ; EB J(A,E) %.2f shared %d'%(jac(rawA,rawE),len(rawA&rawE),jac(ebA,ebE),len(ebA&ebE)))
print('raw J(A,S) %.2f ; EB J(A,S) %.2f shared %d'%(jac(rawA,rawS),jac(ebA,ebS),len(ebA&ebS)))
print('stability: A kept %d/10, E kept %d/10, S kept %d/10'%(len(rawA&ebA),len(rawE&ebE),len(rawS&ebS)))
print('rho EB A vs E %.2f'%stats.spearmanr(k.ARR_EB,k.ER_EB)[0], 'raw %.2f'%stats.spearmanr(k.ARR_R100K,k.ER_R100K)[0])
print('weights A min %.2f med %.2f; E min %.2f med %.2f'%(k.wA.min(),k.wA.median(),k.wE.min(),k.wE.median()))
for c in ['Tallapoosa','Colbert','Lauderdale']:
    kk=k.set_index('COUNTY'); print(c,'rawA rank',int(kk.ARR_R100K.rank(ascending=False)[c]),'ebA',int(kk.ARR_EB.rank(ascending=False)[c]),'rawE',int(kk.ER_R100K.rank(ascending=False)[c]),'ebE',int(kk.ER_EB.rank(ascending=False)[c]))
# ---------- 3. spatial dependence
import libpysal, esda, spreg
co=gpd.read_file('scripts/maps/geo/counties.json'); co=co[co.STATE=='01'].copy(); co['GEOID']=co.STATE+co.COUNTY
g=co[['GEOID','geometry']].merge(d,on='GEOID')
s=g[['ARR_R100K','ER_R100K']].dropna().index
g2=g.loc[s].copy().reset_index(drop=True)
g2['DIV']=(g2.ARR_R100K.rank(pct=True)-g2.ER_R100K.rank(pct=True))*100
print('n',len(g2),'rho DIV-pctBlack %.2f p %.3f'%stats.spearmanr(g2.DIV,g2.PCT_BLACK))
w=libpysal.weights.Queen.from_dataframe(g2,use_index=False); w.transform='r'
for c in ['DIV','PCT_BLACK','ER_R100K','ARR_R100K']:
    mi=esda.Moran(g2[c].values,w,permutations=9999); print('Moran',c,'I=%.3f p_sim=%.4f'%(mi.I,mi.p_sim))
y=g2[['DIV']].values; X=g2[['PCT_BLACK']].values
ols=spreg.OLS(y,X,w=w,spat_diag=True,name_y='DIV',name_x=['PCT_BLACK'])
print('OLS b %.3f p %.3f'%(ols.betas[1][0],ols.t_stat[1][1]))
err=spreg.ML_Error(y,X,w=w,name_y='DIV',name_x=['PCT_BLACK'])
print('SEM b %.3f p %.3f lambda %.3f'%(err.betas[1][0],err.z_stat[1][1],err.betas[-1][0]))
# residual Moran of OLS
r=esda.Moran(ols.u.flatten(),w,permutations=9999); print('OLS resid Moran I=%.3f p=%.4f'%(r.I,r.p_sim))
# rank-based: SEM on ranks
yr=(g2.DIV.rank()).values.reshape(-1,1); Xr=g2.PCT_BLACK.rank().values.reshape(-1,1)
err2=spreg.ML_Error(yr,Xr,w=w); print('SEM ranks b %.3f p %.3f'%(err2.betas[1][0],err2.z_stat[1][1]))
