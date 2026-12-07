import pandas as pd, numpy as np
from scipy.stats import spearmanr
d=pd.read_csv('/home/claude/zipin/AllCrimeData-4-8-26.csv',low_memory=False)
d['yr']=pd.to_datetime(d.ArrestDate,errors='coerce').dt.year
J=pd.read_csv('/mnt/user-data/uploads/Drug_State_Pedigree/Data_Used_Pedigree/Results/Alabama_County_Join_2019.csv')
norm=lambda s: str(s).strip().lower().replace('saint ','st. ').replace('st ','st. ').replace('.','').replace(' county','')
J['k']=J.COUNTY.map(norm)
d['k']=d.County.map(norm)
print('unmatched county names', sorted(set(d.k.dropna())-set(J.k))[:20])
y=d[d.yr==2020]; dr=y[y['Offense Category']=='Drug/Narcotic Offenses']
print('2020 rows',len(y),'drug rows',len(dr)); print(dr.ReportType.value_counts())
print('agencies 2020 any record',y.AgencyName.nunique(),'| agencies w drug records',dr.AgencyName.nunique())
out=J[['GEOID','COUNTY','k','POP2019','ARR_ALL','ARR_R100K','ER_N','ER_R100K','SUD_N','SUD_R100K','NCHS_CODE','PCT_POV','PCT_BLACK']].copy()
for rt,col in [('Incident','NIB_INC'),('Offense','NIB_OFF'),('Arrest','NIB_ARR')]:
    c=dr[dr.ReportType==rt].groupby('k').size(); out[col]=out.k.map(c)
    out[col+'_R100K']=1e5*out[col]/out.POP2019
for col in ['NIB_INC','NIB_OFF','NIB_ARR']:
    print(col,'counties with records',out[col].notna().sum(),'total',int(out[col].sum()))
# all-crime coverage: counties with any 2020 record
anyc=y.groupby('k').size(); out['NIB_ANY']=out.k.map(anyc); print('counties any 2020 record',out.NIB_ANY.notna().sum())
def rho(a,b):
    m=out[a].notna()&out[b].notna(); r=spearmanr(out.loc[m,a],out.loc[m,b]); return round(r.correlation,2), round(r.pvalue,3), int(m.sum())
for a in ['NIB_INC_R100K','NIB_ARR_R100K']:
    for b in ['ARR_R100K','ER_R100K','SUD_R100K']:
        print(a,b,rho(a,b))
print('counts: inc vs arr2019',rho('NIB_INC','ARR_ALL'),'nib arr vs arr2019',rho('NIB_ARR','ARR_ALL'))
# characteristics of counties without incident records
m=out.NIB_INC.isna(); print('no-record counties',m.sum(), 'median pop',out.loc[m,'POP2019'].median(),'vs',out.loc[~m,'POP2019'].median(),'| NCHS median',out.loc[m,'NCHS_CODE'].median(),out.loc[~m,'NCHS_CODE'].median(),'| pov',out.loc[m,'PCT_POV'].median(),out.loc[~m,'PCT_POV'].median(),'| black',out.loc[m,'PCT_BLACK'].median(),out.loc[~m,'PCT_BLACK'].median())
print(sorted(out.loc[m,'COUNTY']))
out.to_csv('NIBRS2020_County.csv',index=False)
