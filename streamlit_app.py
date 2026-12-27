import pandas as pd, streamlit as st
st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    d = pd.read_parquet("orders_clean.parquet")
    d["week"] = (d.ts - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
    h = d.ts.dt.hour // 4 * 4
    d["hour_band"] = h.map(lambda x: f"{x:02d}-{x+4:02d}")
    d["margin"] = d.cm_pre_store - d.store_cost
    return d

d = load()
st.title("Zippto Night Owl")
st.caption("Cleaned, delivered orders. Times in IST. Night is 00:00 to 04:00. Launch was week 9 (28 Sep 2026).")
f = st.sidebar
city = f.multiselect("City", sorted(d.city.unique()))
band = f.multiselect("Hour band", sorted(d.hour_band.unique()))
w1, w2 = f.slider("Week", 1, 16, (9, 16))
grp = f.multiselect("Experiment group (assigned at week 9)", ["free_delivery", "control"])
x = d[d.week.between(w1, w2)]
if city: x = x[x.city.isin(city)]
if band: x = x[x.hour_band.isin(band)]
if grp: x = x[x.experiment_group.isin(grp)]
if x.empty:
    st.info("No orders match these filters.")
    st.stop()

def summary(g):
    per_cust = g.groupby("customer_id").size()
    return {"Orders": len(g), "GMV (INR)": g.gmv.sum(), "AOV (INR)": g.gmv.mean(),
            "Margin/order (INR)": g.margin.mean(), "Repeat rate %": 100 * (per_cust >= 2).mean(),
            "On-time %": 100 * g.on_time.mean()}

for col, (name, v) in zip(st.columns(6), summary(x).items()):
    col.metric(name, f"{v:,.0f}" if name in ("Orders", "GMV (INR)") else f"{v:,.2f}")
st.caption("Margin excludes refunds and includes night store cost. Repeat rate: customers with 2+ orders within the current filters.")

def table(col):
    return pd.DataFrame({k: summary(g) for k, g in x.groupby(col)}).T.round(2)

metric = st.selectbox("Chart metric", list(summary(x)))
for title, col in [("By week", "week"), ("By hour band", "hour_band"), ("By city", "city")]:
    st.subheader(title)
    t = table(col)
    st.bar_chart(t[metric])
    st.dataframe(t)

st.subheader("Drill down: city to store to orders")
c = st.selectbox("Choose a city", sorted(x.city.unique()))
xc = x[x.city == c]
x_all, x = x, xc
st.dataframe(table("store_id"))
s = st.selectbox("Choose a store", sorted(xc.store_id.unique()))
st.dataframe(xc[xc.store_id == s].sort_values("ts", ascending=False)
             [["order_id", "ts", "gmv", "discount", "delivery_fee", "refund", "margin", "on_time"]].head(500),
             hide_index=True)
