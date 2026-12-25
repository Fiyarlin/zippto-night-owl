import pandas as pd, plotly.express as px, streamlit as st
st.set_page_config(page_title='Zippto Night Owl', layout='wide')

@st.cache_data
def load():
    o = pd.read_parquet('data/orders_clean.parquet'); sn = pd.read_parquet('data/store_nights.parquet')
    o['band'] = pd.cut(o.hr, [-1,3,9,13,17,21,23], labels=['00-04 night','06-10','10-14','14-18','18-22','22-24']).astype(str)
    o['week'] = pd.to_datetime(o.week).dt.strftime('%Y-%m-%d')
    cost = {(r.store_id, pd.Timestamp(r.night)): 2300/r.n_orders for r in sn[sn.n_orders>0].itertuples()}
    keys = zip(o.store_id, o.ts.dt.normalize())
    o['store_cost'] = [cost.get(k, 0) if night else 0 for k, night in zip(keys, o.is_night & o.since_launch)]
    o['margin'] = o.net_revenue - o.rider_cost - o.packaging - o.store_cost
    return o

o = load()
st.title('Zippto Night Owl: do late-night orders make money?')
f = o
with st.sidebar:
    for col, label, default in [('city','City',[]), ('band','Hour band',[]), ('week','Week (Mon)',sorted(o[o.since_launch].week.unique())), ('grp','Experiment group',[])]:
        pick = st.multiselect(label, sorted(o[col].unique()), default=default)
        if pick: f = f[f[col].isin(pick)]
    st.caption('Empty filter = all. Weeks default to post-launch. Margin excludes refunds (cost-sheet definition).')
if f.empty:
    st.warning('No orders match these filters.'); st.stop()

def kpis(g):
    per_user = g.groupby('customer_id').size()
    return pd.Series({'orders': len(g), 'GMV': g.gmv.sum(), 'AOV': g.gmv.mean(), 'margin_per_order': g.margin.mean(),
                      'repeat_%': 100*(per_user>=2).mean(), 'on_time_%': 100*g.on_time.mean()})
k = kpis(f)
for c, (name, val) in zip(st.columns(6), k.items()):
    c.metric(name.replace('_',' '), f'{val:,.0f}' if name in ('orders','GMV') else f'{val:,.1f}')

metric = st.selectbox('Chart metric', list(k.index), index=3)
split = st.radio('Split by', ['city','band','grp'], horizontal=True)
trend = f.groupby(['week',split]).apply(kpis, include_groups=False).reset_index()
st.plotly_chart(px.line(trend, x='week', y=metric, color=split, markers=True), width='stretch')

st.subheader('Drill down')
city = st.selectbox('City', ['All'] + sorted(f.city.unique()))
g, level = f, 'city'
if city != 'All':
    g, level = f[f.city==city], 'store_id'
    store = st.selectbox('Store', ['All'] + sorted(g.store_id.unique()))
    if store != 'All': g, level = g[g.store_id==store], 'hr'
st.dataframe(g.groupby(level).apply(kpis, include_groups=False).round(2), width='stretch')
with st.expander('Order rows (first 500)'):
    st.dataframe(g[['order_id','ts','city','store_id','grp','gmv','discount','delivery_fee','refund','store_cost','margin','on_time']].head(500), hide_index=True)
