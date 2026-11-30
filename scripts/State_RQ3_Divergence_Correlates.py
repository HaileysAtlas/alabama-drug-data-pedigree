import pandas as pd, numpy as np
from scipy import stats
d=pd.read_csv('results/Alabama_County_Join_2019.csv')
print(d.UNEMP_RT.describe().round(2).to_dict()); print(d[['PCT_UNINS','PCT_POV','MED_HHINC','PCT_BLACK','PCT_BAPLUS']].isna().sum().to_dict())
d['LNPOP']=np.log(d.POP2019)
def div(a,b):
    s=d[[a,b]].dropna(); pa=s[a].rank(pct=True); pb=s[b].rank(pct=True); return (pa-pb)*100
d['DIV_ER']=div('ARR_R100K','ER_R100K'); d['DIV_SUDc']=div('ARR_R100K','SUD_R100K')
cov=[('PCT_BLACK','Black population (%)'),('PCT_POV','Poverty rate (%)'),('MED_HHINC','Median household income'),('PCT_UNINS','Uninsured (%)'),('PCT_BAPLUS','Bachelor’s degree or higher (%)'),('LNPOP','Population (log)'),('NCHS_CODE','NCHS urban–rural code')]
rows=[]
for c,lab in cov:
    r=[lab]
    for y in ['ARR_R100K','ER_R100K','DIV_ER','SUD_R100K','DIV_SUDc']:
        s=d[[c,y]].dropna(); rho,p=stats.spearmanr(s[c],s[y]); r+= [rho,p,len(s)]
    rows.append(r)
cols=['cov']+[f'{y}_{k}' for y in ['ARR','ER','DIV','SUD','DIVS'] for k in ['rho','p','n']]
t=pd.DataFrame(rows,columns=cols); pd.set_option('display.width',250); print(t.round(3).to_string())
met=d.NCHS_CODE<=4
for y in ['DIV_ER','DIV_SUDc','ARR_R100K','ER_R100K']:
    a=d.loc[met,y].dropna(); b=d.loc[~met,y].dropna(); u=stats.mannwhitneyu(a,b)
    print(y,'metro med',round(a.median(),1),len(a),'non',round(b.median(),1),len(b),'p',round(u.pvalue,3))
print(d.NCHS_CODE.value_counts().sort_index().to_dict())
# OLS sensitivity
import statsmodels.formula.api as smf
s=d[['DIV_ER','PCT_BLACK','PCT_POV','LNPOP']].dropna()
m=smf.ols('DIV_ER~PCT_BLACK+PCT_POV+LNPOP',s).fit(cov_type='HC3'); print(m.summary().tables[1], m.rsquared, m.nobs)
t.to_csv('rq3_corr.csv',index=False); d[['GEOID','COUNTY','DIV_ER','DIV_SUDc']].to_csv('div.csv',index=False)
