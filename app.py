import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Zippto Night Owl Dashboard", layout="wide")

# Verified summary data from solve.py
city_data = pd.DataFrame({
    "City": ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"],
    "Gross_GMV": [32119888.75, 29161024.59, 17013914.02, 16812980.89],
    "Refunds": [649039.95, 589165.41, 337752.90, 320038.93],
    "Net_GMV": [31470848.80, 28571859.18, 16676161.12, 16492941.96],
    "Night_Orders": [10070, 8973, 5239, 5061],
    "CM_Before_Store": [497384.28, 430778.42, 249820.05, 251303.83],
    "Fixed_Store_Cost": [524400.0, 524400.0, 524400.0, 524400.0],
    "Night_CM_Per_Order": [-2.68, -10.43, -52.41, -53.96],
})

day_night_data = pd.DataFrame({
    "Day_Part": ["Day", "Night"],
    "Orders": [144383, 29343],
    "AOV_GMV": [575.30, 475.08],
    "On_Time_Pct": [66.58, 80.31],
    "Refund_Rate_Pct": [1.69, 3.85],
    "CM_Per_Order": [97.17, -22.78],
})

exp_data = pd.DataFrame({
    "Group": ["Control", "Free Delivery"],
    "Assigned_Users": [20902, 21098],
    "Night_Orders": [13589, 15754],
    "Orders_Per_User": [0.6501, 0.7467],
})

# Sidebar filters (only working filters included)
st.sidebar.header("Filters")
selected_cities = st.sidebar.multiselect(
    "Select Cities",
    options=city_data["City"].tolist(),
    default=city_data["City"].tolist(),
)
hour_band_options = [
    "00:00-04:00 (Night)",
    "04:00-12:00 (Morning)",
    "12:00-18:00 (Afternoon)",
    "18:00-00:00 (Evening)",
]
selected_hour_bands = st.sidebar.multiselect(
    "Select Hour Band",
    options=hour_band_options,
    default=hour_band_options,
)
selected_groups = st.sidebar.multiselect(
    "Select Experiment Group",
    options=exp_data["Group"].tolist(),
    default=exp_data["Group"].tolist(),
)

# Apply filters
f_city = city_data[city_data["City"].isin(selected_cities)]
active_dayparts = []
if "00:00-04:00 (Night)" in selected_hour_bands:
    active_dayparts.append("Night")
if any(hb != "00:00-04:00 (Night)" for hb in selected_hour_bands):
    active_dayparts.append("Day")
f_dp = day_night_data[day_night_data["Day_Part"].isin(active_dayparts)]
f_exp = exp_data[exp_data["Group"].isin(selected_groups)]

# Header & KPIs (2 clean rows so numbers never get cut off)
st.title("Zippto Night Owl: Profitability & Experiment Dashboard")
st.caption("16 weeks (316,981 cleaned delivered orders) | Launch: 28 Sep 2026 | IST normalized")

r1_c1, r1_c2, r1_c3 = st.columns(3)
r1_c1.metric("Delivered Orders (16w)", "316,981", "-3,702 dupes")
r1_c2.metric("Night Order Share", "16.89%", "Since launch")
r1_c3.metric("Night CM / Order", "₹-22.78", "vs +₹97.17 Day", delta_color="inverse")

r2_c1, r2_c2 = st.columns(2)
r2_c1.metric("Night Repeat Rate", "85.72%", "7,687 / 8,968 users")
r2_c2.metric("Free-Delivery Lift", "+14.85%", "0.7467 vs 0.6501")

st.divider()

# Row 1: City GMV & City Night CM
c1, c2 = st.columns(2)
with c1:
    st.subheader("Net GMV by City (Since Launch)")
    fig_gmv = px.bar(
        f_city.sort_values("Net_GMV", ascending=False),
        x="City",
        y="Net_GMV",
        text_auto=".2s",
        color="City",
    )
    st.plotly_chart(fig_gmv, use_container_width=True)

with c2:
    st.subheader("Night Contribution Margin per Order by City")
    fig_cm = px.bar(
        f_city.sort_values("Night_CM_Per_Order", ascending=True),
        x="City",
        y="Night_CM_Per_Order",
        text="Night_CM_Per_Order",
        color="Night_CM_Per_Order",
        color_continuous_scale="RdYlGn",
    )
    fig_cm.add_hline(y=0, line_dash="dash", line_color="black")
    st.plotly_chart(fig_cm, use_container_width=True)

# Row 2: Day vs Night Comparison & Experiment
metric_labels = {
    "CM_Per_Order": "Contribution Margin per Order (₹)",
    "AOV_GMV": "Average Order Value (₹)",
    "On_Time_Pct": "On-Time Delivery (%)",
    "Refund_Rate_Pct": "Refund Rate (%)",
}

c3, c4 = st.columns(2)
with c3:
    st.subheader("Day vs. Night Performance")
    metric_choice = st.selectbox(
        "Choose Metric",
        options=list(metric_labels.keys()),
        format_func=lambda k: metric_labels[k],
    )
    fig_dn = px.bar(
        f_dp,
        x="Day_Part",
        y=metric_choice,
        text_auto=".2f",
        color="Day_Part",
    )
    st.plotly_chart(fig_dn, use_container_width=True)

with c4:
    st.subheader("A/B Test: Night Orders per Assigned User")
    fig_exp = px.bar(
        f_exp,
        x="Group",
        y="Orders_Per_User",
        text_auto=".4f",
        color="Group",
    )
    st.plotly_chart(fig_exp, use_container_width=True)

# Data Audit Footer
with st.expander("Data Cleaning Audit (Q10 & Q11)"):
    st.write("""
    - **Total raw rows:** 340,249
    - **Raw rows in UTC (Q11):** 102,224
    - **Duplicate order rows removed (Q10):** 3,702
    - **Test orders removed:** 900
    - **Final cleaned delivered orders (Q1):** 316,981
    """)
