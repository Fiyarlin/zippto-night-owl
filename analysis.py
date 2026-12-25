"""Unit economics, experiment readout, habit test and forecast. Run after run.py."""
import numpy as np, pandas as pd
from scipy import stats
o = pd.read_parquet('data/orders_clean.parquet'); sn = pd.read_parquet('data/store_nights.parquet')
a = pd.read_csv('data/experiment_assignment.csv'); cu = pd.read_csv('data/customers.csv', parse_dates=['signup_date'])
o['cm0'] = o.net_revenue - o.rider_cost - o.packaging               # before night store cost
alloc = sn.assign(a=sn.store_cost/sn.n_orders.clip(lower=1))[['store_id','night','a']]
o['night_date'] = o.ts.dt.normalize()
o = o.merge(alloc.rename(columns={'night':'night_date'}).astype({'night_date':o.night_date.dtype}), on=['store_id','night_date'], how='left')
o['cm'] = o.cm0 - np.where(o.is_night & o.since_launch, o.a.fillna(0), 0)
o['band'] = pd.cut(o.hr, [-1,3,9,13,17,21,23], labels=['00-04 night','06-10','10-14','14-18','18-22','22-24'])
p = o[o.since_launch]

print('\n== UNIT ECONOMICS (per order, since launch)')
cols = ['gmv','discount','delivery_fee','net_revenue','rider_cost','packaging','cm0','cm','refund']
for keys in (['band'], ['city','is_night'], ['is_night'], ['is_night','grp']):
    g = p.groupby(keys, observed=True)
    print(pd.concat([g.size().rename('n'), g[cols].mean()], axis=1).round(2).to_string(), '\n')
n = p[p.is_night]; store = sn.store_cost.sum()
print('store cost', store, 'per night order', store/len(n), 'night total CM', n.cm0.sum()-store, 'day total', p[~p.is_night].cm0.sum())
print('if refunds fully deducted: night', (n.cm0-n.refund).sum()/len(n)-store/len(n), 'day', (p[~p.is_night].cm0-p[~p.is_night].refund).mean())
print('break-even orders per store-night', 2300/n.cm0.mean(), 'actual', len(n)/len(sn))
w = p[p.is_night].groupby('week').size(); wc = sn.groupby('week').store_cost.sum()
print(pd.DataFrame({'orders':w,'cm_per_order':(p[p.is_night].groupby('week').cm0.sum()-wc)/w}).round(2))
by = n.groupby('store_id').agg(city=('city','first'), n=('cm0','size'), c=('cm0','sum')); by['per_order']=(by.c-56*2300)/by.n
print(by.sort_values('per_order').round(1).to_string())
for name, fee in [('everyone pays 25', 25.0)]:
    nr = 0.22*(n.gmv-n.discount)+fee-n.rider_cost-n.packaging
    print('mechanical scenario', name, (nr.sum()-store)/len(n))

print('\n== EXPERIMENT')
obs = a.experiment_group.value_counts(); print(obs, 'SRM p', stats.chisquare(obs.values).pvalue)
pre = o[~o.since_launch].groupby('customer_id').agg(pre_orders=('gmv','size'), pre_gmv=('gmv','sum'))
u = a.merge(cu, on='customer_id', how='left').set_index('customer_id').join(pre).fillna({'pre_orders':0,'pre_gmv':0})
u['tenure'] = (pd.Timestamp('2026-09-28')-u.signup_date).dt.days
q = o[o.since_launch]; nq = q[q.is_night]; dq = q[~q.is_night]
u['night_orders'] = nq.groupby('customer_id').size(); u['day_orders'] = dq.groupby('customer_id').size()
u['night_cm'] = nq.groupby('customer_id').cm0.sum(); u['total_cm'] = q.groupby('customer_id').cm0.sum()
u['night_gmv'] = nq.groupby('customer_id').gmv.sum()
u = u.fillna({c:0 for c in ['night_orders','day_orders','night_cm','total_cm','night_gmv']})
u['converted'] = (u.night_orders>0).astype(float); u['orders'] = u.night_orders+u.day_orders
T = u.experiment_group=='free_delivery'
def diff(y, mask=None):
    m = slice(None) if mask is None else mask
    s = u.loc[m]; t = s[s.experiment_group=='free_delivery'][y]; c = s[s.experiment_group=='control'][y]
    d = t.mean()-c.mean(); se = np.sqrt(t.var()/len(t)+c.var()/len(c))
    return dict(metric=y, control=c.mean(), free=t.mean(), diff=d, lo=d-1.96*se, hi=d+1.96*se, lift_pct=100*d/c.mean(), p=stats.ttest_ind(t,c,equal_var=False).pvalue)
print('BALANCE'); print(pd.DataFrame([diff(y) for y in ['pre_orders','pre_gmv','tenure']]).round(4).to_string(index=False))
ct = pd.crosstab(u.city,u.experiment_group); print(ct, 'city p', stats.chi2_contingency(ct)[1])
print('EFFECTS'); res = pd.DataFrame([diff(y) for y in ['converted','night_orders','day_orders','orders','night_cm','total_cm']]); print(res.round(4).to_string(index=False))
def ratio(df, num, den):  # delta-method CI for user-clustered ratio metrics
    def f(s):
        x, y = s[num].values, s[den].values; r = x.sum()/y.sum()
        return r, np.var(x-r*y, ddof=1)/(len(x)*y.mean()**2)
    (rt,vt),(rc,vc) = f(df[df.experiment_group=='free_delivery']), f(df[df.experiment_group=='control']); d=rt-rc; se=np.sqrt(vt+vc)
    print(f'{num}/{den}: control {rc:.2f} free {rt:.2f} diff {d:.2f} [{d-1.96*se:.2f},{d+1.96*se:.2f}] p={2*stats.norm.sf(abs(d/se)):.2g}')
ratio(u,'night_gmv','night_orders'); ratio(u,'night_cm','night_orders')
print('CUPED on night_orders (covariate pre_orders)')
th = np.cov(u.night_orders,u.pre_orders)[0,1]/u.pre_orders.var(); u['night_adj']=u.night_orders-th*(u.pre_orders-u.pre_orders.mean()); print(diff('night_adj'))
extra_orders = res.set_index('metric').loc['night_orders','diff']*T.sum(); extra_cm = res.set_index('metric').loc['night_cm','diff']*T.sum()
print('incremental night orders', extra_orders, 'incremental night CM (free arm)', extra_cm)
print('NOVELTY weekly night orders per user'); n_arm = obs
wk = nq.groupby(['week','grp']).size().unstack(); rows=[]
for week in wk.index:
    u['w'] = nq[nq.week==week].groupby('customer_id').size(); u['w']=u.w.fillna(0); r=diff('w')
    rows.append((str(week)[:10], r['control'], r['free'], r['lift_pct'], 100*r['lo']/r['control'], 100*r['hi']/r['control']))
nov = pd.DataFrame(rows, columns=['week','control','free','lift','lo','hi']); print(nov.round(3).to_string(index=False))
s = stats.linregress(range(len(nov)), nov.lift); print('lift trend pp/week', s.slope, 'p', s.pvalue)
nov.to_csv('report/novelty.csv', index=False); res.to_csv('report/experiment.csv', index=False)

print('\n== HABIT')
u['night_user'] = u.converted==1
u['pre_day_wk'] = u.pre_orders/8; u['post_day_wk'] = u.day_orders/8
h = u.groupby('night_user')[['pre_day_wk','post_day_wk']].mean(); print(h.round(4), 'DiD', (h.post_day_wk-h.pre_day_wk).diff().iloc[-1])
print('ITT day orders', diff('day_orders'))

print('\n== FORECAST (night orders by city, weekday mean x recent level)')
d = n.groupby(['city','night_date']).size().unstack(0).asfreq('D', fill_value=0)
def fc(train, h):
    last = train.iloc[-28:]; prof = last.groupby(last.index.dayofweek).mean()
    idx = pd.date_range(train.index[-1]+pd.Timedelta('1D'), periods=h)
    return pd.DataFrame(prof.loc[idx.dayofweek].values, index=idx, columns=train.columns)
bt = fc(d.iloc[:-14], 14); err = (bt-d.iloc[-14:]).abs().values.sum()/d.iloc[-14:].values.sum()
print('14-day backtest WAPE', err)
f = fc(d, 28); wkf = f.resample('7D').sum().round(); print(wkf); print((d.resample('W-SUN').sum()))
f.round(1).to_csv('report/night_forecast.csv', index_label='date')

print('\n== SCENARIOS (demand at control-arm rate, 25 rupee fee; total per 8 weeks)')
ctl_rate = (obs['control'] and (n.grp=='control').sum()/obs['control'])
k = ctl_rate / (len(n)/len(a)); cm_ctl = n[n.grp=='control'].cm0.mean(); cm_free = n[n.grp!='control'].cm0.mean()
def line(name, orders, cm, cost): print(f'{name}: orders {orders:.0f} per_order {cm-cost/orders:.2f} total {orders*cm-cost:.0f}')
line('actual (half free)', len(n), n.cm0.mean(), store)
line('everyone free', len(n)*(n.grp!="control").sum()/obs["free_delivery"]/(len(n)/len(a)), cm_free, store)
line('everyone pays', len(n)*k, cm_ctl, store)
for c, g in n.groupby('city'):
    for stores_ in (4, 2): line(f'{c} {stores_} stores', len(g)*k, cm_ctl, stores_*56*2300)
