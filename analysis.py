# Run from the folder holding the dataset CSVs, with queries.sql beside this file.
import duckdb,pandas as pd,numpy as np
from scipy import stats
c=duckdb.connect()
for st in duckdb.extract_statements(open('queries.sql').read()): c.execute(st.query)
o=c.execute('select * from econ').df(); e=pd.read_csv('experiment_assignment.csv'); cu=pd.read_csv('customers.csv')
o['night']=o.period=='night'
def cmp(col,df):
    a=df[df.experiment_group=='free_delivery'][col].dropna(); b=df[df.experiment_group=='control'][col].dropna()
    d=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b))
    print(f'{col:16s} free {a.mean():.4f} ctl {b.mean():.4f} diff {d:.4f} CI [{d-1.96*se:.4f},{d+1.96*se:.4f}] p {stats.ttest_ind(a,b,equal_var=False).pvalue:.2g}')
def users(df,p):
    return df.groupby('customer_id').agg(**{p+'_n':('order_id','size'),p+'_gmv':('gmv','sum'),p+'_cm':('cm_pre_store','sum')})
x=e.merge(cu,on='customer_id')
post=o[o.since_launch]; pre=o[~o.since_launch]
for df,p in [(post[post.night],'night'),(post[~post.night],'day'),(post,'all'),(pre,'pre')]: x=x.join(users(df,p),on='customer_id')
x=x.fillna({k:0 for k in x.columns if k.endswith(('_n','_gmv','_cm'))})
x['conv']=(x.night_n>0).astype(float)
x['cm_ref']=x.all_cm
print('BALANCE'); [cmp(k,x) for k in ['pre_n','pre_gmv']]
x['tenure']=(pd.Timestamp('2026-09-28')-pd.to_datetime(x.signup_date)).dt.days; cmp('tenure',x)
t=pd.crosstab(x.city,x.experiment_group); print(t,'city p',stats.chi2_contingency(t).pvalue,'SRM p',stats.chisquare(x.experiment_group.value_counts()).pvalue)
print('EFFECT'); [cmp(k,x) for k in ['conv','night_n','day_n','all_n','night_gmv','night_cm','day_cm','all_cm']]
n=post[post.night].merge(e,on='customer_id')
cmp('gmv',n); cmp('cm_pre_store',n); cmp('delivery_fee',n); print(n.groupby('experiment_group').delivery_fee.value_counts())
n['wk']=((n.ts-pd.Timestamp('2026-09-28')).dt.days//7)+1
w=n.groupby(['wk','experiment_group']).size().unstack()/x.experiment_group.value_counts(); w['lift']=w.free_delivery/w.control-1; print(w)
# night adopters' daytime orders
x['adopter']=x.conv
print(x.groupby('adopter')[['pre_n','day_n']].mean())
post=post.assign(band=(post.ts.dt.hour//4)*4)
h=post.groupby(['city','band']).agg(n=('order_id','size'),cm=('cm_pre_store','mean'),aov=('gmv','mean')).reset_index()
cost=c.execute('select * from store_cost').df().set_index('city').cost
h['cm_full']=h.cm-np.where(h.band==0,h.city.map(cost)/h.n,0); print(h.round(2).to_string())
pn=post[post.night]; print(pn.promo_code.value_counts(dropna=False), pn.discount.mean(), post[~post.night].discount.mean(), pn.groupby('city').size()/16/56*4)
wk=post.assign(wk=((post.ts-pd.Timestamp('2026-09-28')).dt.days//7)+1).groupby(['wk','period']).size().unstack(); print(wk)
# dashboard data
d=o.merge(e,on='customer_id',how='left')
d['on_time']=(d.delivered_minutes<=d.promised_minutes)
k=[d.store_id,d.ts.dt.date]
night=d.since_launch&(d.ts.dt.hour<4)
size=d[night].groupby(['store_id',d[night].ts.dt.date]).order_id.transform('size')
print('store-nights with orders',d[night].groupby(['store_id',d[night].ts.dt.date]).ngroups)
d['store_cost']=0.0; d.loc[night,'store_cost']=2300/size
d=d[['store_cost','order_id','customer_id','store_id','city','ts','gmv','discount','delivery_fee','refund','cm_pre_store','on_time','experiment_group']]
d.to_parquet('orders_clean.parquet',index=False,compression='zstd')
