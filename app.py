"""
Cleared for Departure? Flight Delays and Cancellations in the Carolinas
INFO 450 -- Phase 6: Streamlit App

Team members: Max Hwang, Jackson Bowmer, Michael Loar, Netra Trivedi, Sameer Dwivedy

Run from the repository root with:
    streamlit run app.py
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

DATA_PATH = "data/flights_clean.csv"


@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["FlightDate"])
    return df


df = load_data(DATA_PATH)

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Carolinas Flight Reliability", layout="wide")

st.title("Cleared for Departure? Flight Delays and Cancellations in the Carolinas")
st.markdown(
    "**Team members:** Max Hwang, Jackson Bowmer, Michael Loar, Netra Trivedi, Sameer Dwivedy"
)
st.write(
    "This app explores reliability at the four Carolinas airports -- CLT, RDU, CHS, and GSP -- "
    "using scheduled departures from August 2025 through July 2026. Use the filters in the "
    "sidebar to narrow the airports and date range; the table and charts below update to match."
)

# ---------------------------------------------------------------------------
# Widgets
# ---------------------------------------------------------------------------
st.sidebar.header("Filters")

all_origins = sorted(df["Origin"].unique())
selected_origins = st.sidebar.multiselect(
    "Departure airport", options=all_origins, default=all_origins
)

min_date = df["FlightDate"].min().date()
max_date = df["FlightDate"].max().date()
date_range = st.sidebar.slider(
    "Flight date range",
    min_value=min_date,
    max_value=max_date,
    value=(min_date, max_date),
)

if not selected_origins:
    st.warning("Select at least one airport in the sidebar to see results.")
    st.stop()

start_date, end_date = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])

scheduled = df[
    df["Origin"].isin(selected_origins) & df["FlightDate"].between(start_date, end_date)
].copy()

if scheduled.empty:
    st.warning("No flights match the current filters. Try widening the date range or airport selection.")
    st.stop()

completed = scheduled[(scheduled["Cancelled"] == 0) & (scheduled["Diverted"] == 0)].copy()
completed["OnTime"] = completed["ArrDel15"].eq(0)

# ---------------------------------------------------------------------------
# Summary table
# ---------------------------------------------------------------------------
st.subheader("Reliability by Airport")

summary = scheduled.groupby("Origin").agg(Scheduled=("Origin", "size"))
summary["Cancellation %"] = (scheduled.groupby("Origin")["Cancelled"].mean() * 100).round(2)
summary["Diversion %"] = (scheduled.groupby("Origin")["Diverted"].mean() * 100).round(2)

if not completed.empty:
    comp_group = completed.groupby("Origin").agg(
        Completed=("OnTime", "size"),
        OnTimePct=("OnTime", "mean"),
        MeanDelay=("ArrDelay", "mean"),
    )
    comp_group = comp_group.rename(
        columns={"OnTimePct": "On-Time %", "MeanDelay": "Mean Arrival Delay (min)"}
    )
    comp_group["On-Time %"] = (comp_group["On-Time %"] * 100).round(2)
    comp_group["Mean Arrival Delay (min)"] = comp_group["Mean Arrival Delay (min)"].round(2)
    summary = summary.join(comp_group)
else:
    summary["Completed"] = 0
    summary["On-Time %"] = np.nan
    summary["Mean Arrival Delay (min)"] = np.nan

summary = summary[
    ["Scheduled", "Completed", "On-Time %", "Cancellation %", "Diversion %", "Mean Arrival Delay (min)"]
]
summary = summary.sort_values("On-Time %", ascending=False)

st.dataframe(summary, width="stretch")

# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------
col1, col2 = st.columns(2)

with col1:
    st.subheader("On-Time % and Cancellation Rate by Airport")
    # On-time % (~76-81%) and cancellation % (~2%) live on very different scales,
    # so they get their own panels rather than sharing one axis -- on one axis the
    # cancellation bars are nearly invisible next to the on-time bars.
    fig1, (ax1a, ax1b) = plt.subplots(1, 2, figsize=(7, 4.5))

    airports = summary.index
    x = np.arange(len(airports))

    bars_a = ax1a.bar(x, summary["On-Time %"], width=0.6, color="#257de0")
    ax1a.set_ylim(0, 100)
    ax1a.set_xticks(x)
    ax1a.set_xticklabels(airports)
    ax1a.set_ylabel("Percent")
    ax1a.set_title("On-Time %")
    ax1a.bar_label(bars_a, fmt="%.1f", padding=2, fontsize=8)

    bars_b = ax1b.bar(x, summary["Cancellation %"], width=0.6, color="#ec4647")
    cancel_max = summary["Cancellation %"].max()
    ax1b.set_ylim(0, cancel_max * 1.3 if pd.notna(cancel_max) and cancel_max > 0 else 1)
    ax1b.set_xticks(x)
    ax1b.set_xticklabels(airports)
    ax1b.set_title("Cancellation %")
    ax1b.bar_label(bars_b, fmt="%.2f", padding=2, fontsize=8)

    fig1.supxlabel("Departure airport")
    fig1.tight_layout()
    st.pyplot(fig1, width="stretch")

with col2:
    st.subheader("Daily Average Arrival Delay")
    if completed.empty:
        st.info("No completed flights in this selection to chart.")
    else:
        daily = (
            completed.set_index("FlightDate")["ArrDelay"]
            .resample("D")
            .mean()
            .asfreq("D")
        )
        rolling = daily.rolling(7, min_periods=1).mean()

        fig2, ax2 = plt.subplots(figsize=(6, 4.5))
        ax2.plot(daily.index, daily.values, color="#bbbbbb", linewidth=0.8, label="Daily average")
        ax2.plot(rolling.index, rolling.values, color="#dd8452", linewidth=2, label="7-day rolling average")
        ax2.axhline(0, color="black", linewidth=0.6)
        ax2.set_xlabel("Flight date")
        ax2.set_ylabel("Average arrival delay (min)")
        ax2.set_title("Daily Average Arrival Delay, with 7-Day Rolling Average")
        ax2.legend()
        fig2.autofmt_xdate()
        fig2.tight_layout()
        st.pyplot(fig2, width="stretch")

st.caption(
    "On-time arrival percentage and mean arrival delay are computed over completed flights only "
    "(Cancelled = 0 and Diverted = 0), per the project's standard definitions. Cancellation and "
    "diversion rates are computed over all scheduled flights in the current filter."
)
