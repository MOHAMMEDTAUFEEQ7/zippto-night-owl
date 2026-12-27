import pandas as pd, streamlit as st, plotly.express as px

NIGHT, DAY, GAIN, LOSS, INK = "#3D348B", "#E9A23B", "#14866D", "#C8443C", "#1B1B3A"
st.set_page_config(page_title="Zippto Night Owl", page_icon="🌙", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;800&display=swap');
h1,h2,h3,p,label,.hero,[data-testid="stMetric"]{font-family:'Manrope',sans-serif}
.hero{background:#1B1B3A;border-radius:14px;padding:28px 32px;margin-bottom:18px}
.hero h1{color:#fff;font-size:2rem;margin:0 0 6px;padding:0}
.hero p{color:#D5D4EE;margin:0;max-width:70ch}
.hero .row{display:flex;gap:40px;flex-wrap:wrap;margin-top:20px}
.hero b{display:block;font-size:1.8rem;font-weight:800}
.hero span{color:#D5D4EE;font-size:.85rem}
.hero .row{margin-top:14px;display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:22px}
.hero b{color:#fff}
.note{background:#E7E8EE;border-radius:12px;padding:18px 24px;margin-bottom:18px;font-family:'Manrope',sans-serif;color:#1B1B3A}
.note h4{margin:0;padding:0;font-size:1.05rem}
.note .row{display:flex;gap:36px;flex-wrap:wrap;margin-top:12px}
.note b{display:block;font-size:1.2rem}
.note span{font-size:.8rem;color:#55566E}
[data-testid="stMetric"]{background:#fff;border:1px solid #E3E4EF;border-radius:10px;padding:12px 14px}
.hero .row{grid-template-columns:repeat(3,1fr)}
.note{padding:28px 32px;border-radius:14px}
.note h4{font-size:1.5rem}
.note .row{display:grid;grid-template-columns:repeat(3,1fr);gap:22px;margin-top:20px}
.note b{font-size:1.5rem}
.note span{font-size:.85rem}
@media(max-width:600px){.hero .row,.note .row{grid-template-columns:1fr}}
</style>""", unsafe_allow_html=True)

@st.cache_data
def load():
    d = pd.read_parquet("orders_clean.parquet")
    d["week"] = (d.ts - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
    h = d.ts.dt.hour // 4 * 4
    d["hour_band"] = h.map(lambda x: f"{x:02d}-{x+4:02d}")
    d["period"] = (d.ts.dt.hour < 4).map({True: "Night", False: "Day"})
    d["margin"] = d.cm_pre_store - d.store_cost
    return d

d = load()
since = d[d.week >= 9]
nm = since[since.period == "Night"].margin.mean()
dm = since[since.period == "Day"].margin.mean()
f = st.sidebar
f.header("Filters")
city = f.multiselect("City", sorted(d.city.unique()), placeholder="All cities")
band = f.multiselect("Hour band", sorted(d.hour_band.unique()), placeholder="All hours")
w1, w2 = f.slider("Week (night launch is week 9)", 1, 16, (9, 16))
grp = f.multiselect("Experiment group", ["free_delivery", "control"], placeholder="Both groups")
x = d[d.week.between(w1, w2)]
if city: x = x[x.city.isin(city)]
if band: x = x[x.hour_band.isin(band)]
if grp: x = x[x.experiment_group.isin(grp)]

def summary(g):
    n = g.groupby("customer_id").size()
    return {"Orders": len(g), "GMV (₹)": g.gmv.sum(), "AOV (₹)": g.gmv.mean(),
            "Margin per order (₹)": g.margin.mean(), "Repeat rate %": 100 * (n >= 2).mean(),
            "On-time %": 100 * g.on_time.mean()}

def table(data, col):
    return pd.DataFrame({k: summary(g) for k, g in data.groupby(col)}).T.round(2)

def show(fig, title):
    fig.update_layout(template="plotly_white", title=dict(text=title, x=0, xref="paper"), height=460,
                      paper_bgcolor="#fff", plot_bgcolor="#fff", font=dict(family="Arial", size=13, color=INK),
                      legend=dict(title_text="", orientation="h", x=1, xanchor="right", y=1.02, yanchor="bottom"),
                      margin=dict(l=90, r=40, t=90, b=90))
    fig.update_xaxes(automargin=True, title_standoff=18)
    fig.update_yaxes(automargin=True, title_standoff=18, gridcolor="#ECEDF5")
    fig.update_traces(cliponaxis=False, selector=dict(type="bar"))
    st.plotly_chart(fig, theme=None)

def money(v):
    return f"{'-' if v < 0 else ''}₹{abs(v):,.2f}"

if x.empty:
    st.info("No orders match these filters. Remove a filter in the sidebar.")
    st.stop()

k = summary(x)
cards = "".join(
    f"<div><b>{v:,.0f}</b><span>{n}</span></div>" if n in ("Orders", "GMV (₹)")
    else f"<div><b>{v:,.2f}</b><span>{n}</span></div>" for n, v in k.items())
st.markdown(f"""<div class="hero"><h1>Zippto Night Owl</h1>
<p>Orders for the weeks and filters selected in the sidebar.</p>
<div class="row">{cards}</div></div>""", unsafe_allow_html=True)

st.markdown(f"""<div class="note"><h4>Night delivery is losing money</h4>
<div>Suggested: end free night delivery, then trial paid nights with fewer stores where demand is low.</div>
<div class="row">
<div><b>{money(nm)}</b><span>margin per night order since launch</span></div>
<div><b>{money(dm)}</b><span>margin per day order since launch</span></div>
<div><b>37% to 0%</b><span>free-delivery lift, week 1 to week 8</span></div>
</div></div>""", unsafe_allow_html=True)

over, test, sim, drill = [st.container() for _ in range(4)]  # one long page

with over:
    if True:
        a, b = st.container(), st.container()
        with a:
            m = x.groupby(["city", "period"]).margin.mean().reset_index()
            show(px.bar(m, x="city", y="margin", color="period", barmode="group", text_auto=".0f",
                        color_discrete_map={"Night": NIGHT, "Day": DAY}), "Margin per order by city (₹)")
        with b:
            m = x.groupby("hour_band").margin.mean().reset_index()
            fig = px.bar(m, x="hour_band", y="margin", text_auto=".0f")
            fig.update_traces(marker_color=[LOSS if v < 0 else GAIN for v in m.margin])
            show(fig, "Margin per order by hour (₹)")
        m = x.groupby(["week", "period"]).size().reset_index(name="orders")
        show(px.line(m, x="week", y="orders", color="period", markers=True,
                     color_discrete_map={"Night": NIGHT, "Day": DAY}), "Orders per week")
        st.caption("Margin excludes refunds and includes night store cost. Repeat rate is customers with 2+ orders within the filters.")

        st.header("Compare one number across week, hour and city")
        labels = list(summary(x))
        metric = st.selectbox("Choose the number to show in the three charts below", labels)
        for title, col, color in [("week", "week", NIGHT), ("hour band", "hour_band", DAY), ("city", "city", GAIN)]:
            t = table(x, col)
            fig = px.bar(t, x=t.index.astype(str), y=metric)
            fig.update_traces(marker_color=color)
            fig.update_xaxes(title=title)
            show(fig, f"{metric} by {title}")
            st.dataframe(t)

with test:
    st.header("Free-delivery test")
    n = since[since.period == "Night"]
    w = n.groupby(["week", "experiment_group"]).size().unstack()
    free, ctl = w.free_delivery / 21098, w.control / 20902  # assigned users per group
    lift = pd.DataFrame({"week": w.index - 8, "lift": 100 * (free / ctl - 1)})
    fig = px.line(lift, x="week", y="lift", markers=True)
    fig.update_traces(line_color=NIGHT, line_width=4, marker_size=10)
    show(fig, "Free delivery: extra night orders per user, by week since launch (%)")
    st.write("The extra orders faded away. Free delivery did not raise conversion or order value, "
             "and total margin per user was ₹7.47 lower (95% CI ₹1.16 to ₹13.77). This section ignores the sidebar filters.")

with sim:
    st.header("Break-even simulator")
    st.write("A scenario, not a forecast. It starts from paid-delivery behaviour over 8 weeks. "
             "The effect of a new fee or fewer stores on demand was not tested.")
    night = since[since.period == "Night"]
    paid = night[night.experiment_group == "control"]
    scale = (len(paid) / 20902) / (len(night) / 42000)
    a, b = st.columns(2)
    fee = a.slider("Night delivery fee (₹)", 0, 60, 25)
    keep = b.slider("Demand retained (%)", 50, 110, 100) / 100
    rows, cols = [], st.columns(4)
    for col, (c, g) in zip(cols, night.groupby("city")):
        stores = col.slider(f"{c} night stores", 0, 4, 4)
        orders = len(g) * scale * keep if stores else 0
        unit = paid[paid.city == c].cm_pre_store.mean() + fee - 25
        rows.append({"city": c, "margin": orders * unit - stores * 2300 * 56})
    t = pd.DataFrame(rows)
    total = t.margin.sum()
    st.metric("Total night margin over 8 weeks", f"{'-' if total < 0 else ''}₹{abs(total):,.0f}")
    fig = px.bar(t, x="city", y="margin", text_auto=",.0f")
    fig.update_traces(marker_color=[LOSS if v < 0 else GAIN for v in t.margin])
    show(fig, "Night margin by city (₹)")

with drill:
    st.header("Drill down: city, store, orders")
    if x.empty:
        st.info("No orders match these filters.")
    else:
        c = st.selectbox("City", sorted(x.city.unique()))
        xc = x[x.city == c]
        st.dataframe(table(xc, "store_id"))
        s = st.selectbox("Store", sorted(xc.store_id.unique()))
        st.dataframe(xc[xc.store_id == s].sort_values("ts", ascending=False)
                     [["order_id", "ts", "gmv", "discount", "delivery_fee", "refund", "margin", "on_time"]].head(500),
                     hide_index=True)
