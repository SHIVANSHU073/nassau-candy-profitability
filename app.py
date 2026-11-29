"""Nassau Candy Distributor - Product Line Profitability & Margin Performance
Streamlit dashboard (Unified Mentor Project 1).
Modules: Product Profitability Overview | Division Performance Dashboard |
Cost vs Margin Diagnostics | Profit Concentration (Pareto)
Controls: date range, division filter, margin threshold slider, product search.
"""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Nassau Candy Profitability", layout="wide")


@st.cache_data
def load():
    df = pd.read_csv("nassau_clean.csv", parse_dates=["Order Date", "Ship Date"])
    df["Margin"] = df["Gross Profit"] / df["Sales"]
    return df


df = load()

st.title("Nassau Candy Distributor — Profitability Dashboard")
st.caption("Product Line Profitability & Margin Performance Analysis")

# ---- Sidebar controls ----
st.sidebar.header("Filters")
dmin, dmax = df["Order Date"].min(), df["Order Date"].max()
start, end = st.sidebar.date_input("Date range", [dmin, dmax], min_value=dmin, max_value=dmax)
divs = st.sidebar.multiselect("Division", sorted(df["Division"].unique()), default=sorted(df["Division"].unique()))
margin_thr = st.sidebar.slider("Margin threshold % (risk flag below this)", 0, 90, 40)
search = st.sidebar.text_input("Product search", "")

f = df[(df["Order Date"] >= pd.Timestamp(start)) & (df["Order Date"] <= pd.Timestamp(end)) & (df["Division"].isin(divs))]
if search:
    f = f[f["Product Name"].str.contains(search, case=False, na=False)]

total_sales, total_profit = f["Sales"].sum(), f["Gross Profit"].sum()
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Sales", f"${total_sales:,.0f}")
c2.metric("Gross Profit", f"${total_profit:,.0f}")
c3.metric("Overall Margin", f"{(total_profit / total_sales * 100 if total_sales else 0):.1f}%")
c4.metric("Order Lines", f"{len(f):,}")

# ---- Product-level table ----
prod = f.groupby(["Product Name", "Division"], as_index=False).agg(
    Sales=("Sales", "sum"), Profit=("Gross Profit", "sum"), Units=("Units", "sum"), Cost=("Cost", "sum"))
prod["Margin %"] = prod["Profit"] / prod["Sales"] * 100
prod["Profit per Unit"] = np.where(prod["Units"] > 0, prod["Profit"] / prod["Units"], np.nan)
prod["Profit Contribution %"] = prod["Profit"] / total_profit * 100 if total_profit else 0
prod = prod.sort_values("Profit", ascending=False)

tab1, tab2, tab3, tab4 = st.tabs(["Product Profitability Overview", "Division Performance",
                                  "Cost vs Margin Diagnostics", "Profit Concentration (Pareto)"])

with tab1:
    st.subheader("Product margin leaderboard")
    st.dataframe(prod.style.format({"Sales": "${:,.0f}", "Profit": "${:,.0f}", "Cost": "${:,.0f}",
                                    "Margin %": "{:.1f}", "Profit per Unit": "{:.2f}",
                                    "Profit Contribution %": "{:.1f}"}), use_container_width=True)
    fig = px.bar(prod, x="Product Name", y="Profit", color="Division",
                 hover_data=["Margin %"], title="Gross Profit by Product")
    st.plotly_chart(fig, use_container_width=True)
    fig2 = px.bar(prod, x="Product Name", y="Profit Contribution %", color="Division",
                  title="Profit Contribution % by Product")
    st.plotly_chart(fig2, use_container_width=True)

with tab2:
    st.subheader("Division performance")
    dv = f.groupby("Division", as_index=False).agg(Sales=("Sales", "sum"), Profit=("Gross Profit", "sum"))
    dv["Margin %"] = dv["Profit"] / dv["Sales"] * 100
    dv["Revenue Share %"] = dv["Sales"] / total_sales * 100 if total_sales else 0
    dv["Profit Share %"] = dv["Profit"] / total_profit * 100 if total_profit else 0
    st.dataframe(dv.style.format({"Sales": "${:,.0f}", "Profit": "${:,.0f}", "Margin %": "{:.1f}",
                                  "Revenue Share %": "{:.1f}", "Profit Share %": "{:.1f}"}), use_container_width=True)
    melted = dv.melt(id_vars="Division", value_vars=["Sales", "Profit"], var_name="Metric", value_name="Amount")
    st.plotly_chart(px.bar(melted, x="Division", y="Amount", color="Metric", barmode="group",
                           title="Revenue vs Profit by Division"), use_container_width=True)
    st.plotly_chart(px.box(f, x="Division", y=f["Margin"] * 100, title="Margin distribution by Division",
                           labels={"y": "Order-line margin %"}), use_container_width=True)

with tab3:
    st.subheader("Cost vs margin diagnostics")
    fig = px.scatter(f, x="Cost", y="Sales", color="Division", hover_data=["Product Name"],
                     title="Cost vs Sales (each dot = one order line)")
    st.plotly_chart(fig, use_container_width=True)
    st.markdown(f"**Margin risk flags** — products below the {margin_thr}% margin threshold:")
    risk = prod[prod["Margin %"] < margin_thr]
    if len(risk):
        st.dataframe(risk[["Product Name", "Division", "Sales", "Profit", "Margin %"]], use_container_width=True)
        st.warning("Flagged products need repricing, cost renegotiation, or discontinuation review.")
    else:
        st.success("No products below the threshold in the current filter.")

with tab4:
    st.subheader("Profit concentration (Pareto)")
    p = prod.sort_values("Sales", ascending=False).reset_index(drop=True)
    p["Cumulative Revenue %"] = p["Sales"].cumsum() / total_sales * 100 if total_sales else 0
    fig = px.bar(p, x="Product Name", y="Sales", title="Pareto — Sales by product")
    fig.add_scatter(x=p["Product Name"], y=p["Cumulative Revenue %"], mode="lines+markers",
                    name="Cumulative %", yaxis="y2")
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", range=[0, 105], title="Cumulative %"))
    st.plotly_chart(fig, use_container_width=True)
    n80 = int((p["Cumulative Revenue %"] <= 80).sum()) + 1 if len(p) else 0
    st.info(f"**Dependency indicator:** {n80} of {len(p)} products ({(n80 / len(p) * 100 if len(p) else 0):.0f}%) "
            f"generate 80% of revenue in the current filter — high concentration means high dependency risk.")
