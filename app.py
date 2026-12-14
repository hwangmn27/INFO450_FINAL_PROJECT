"""
Cleared for Departure? Flight Delays and Cancellations in the Carolinas
INFO 450 -- Phase 6: Streamlit App

Team members: Max Hwang, Jackson Bowmer, Michael Loar, Netra Trivedi, Sameer Dwivedy

Run from the repository root with:
    streamlit run app.py
"""

import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

st.set_page_config(page_title="Carolinas Flight Reliability", layout="wide")

# ---------------------------------------------------------------------------
# Load the cleaned data
# ---------------------------------------------------------------------------
df = pd.read_csv("data/flights_clean.csv")
df["FlightDate"] = pd.to_datetime(df["FlightDate"])

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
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

airport_list = sorted(df["Origin"].unique())
selected_airports = st.sidebar.multiselect(
    "Departure airport", airport_list, default=airport_list
)

earliest_date = df["FlightDate"].min().date()
latest_date = df["FlightDate"].max().date()
date_range = st.sidebar.slider(
    "Flight date range",
    min_value=earliest_date,
    max_value=latest_date,
    value=(earliest_date, latest_date),
)
start_date = pd.Timestamp(date_range[0])
end_date = pd.Timestamp(date_range[1])

# ---------------------------------------------------------------------------
# Apply filters
# ---------------------------------------------------------------------------
if len(selected_airports) == 0:
    st.warning("Please select at least one airport.")
    st.stop()

scheduled = df[df["Origin"].isin(selected_airports)]
scheduled = scheduled[(scheduled["FlightDate"] >= start_date) & (scheduled["FlightDate"] <= end_date)]

if len(scheduled) == 0:
    st.warning("No flights match the current filters.")
    st.stop()

# Completed flights = not cancelled and not diverted (per the project's Standard Definitions)
completed = scheduled[(scheduled["Cancelled"] == 0) & (scheduled["Diverted"] == 0)]

# ---------------------------------------------------------------------------
# Summary table: one row per airport
# ---------------------------------------------------------------------------
st.subheader("Reliability by Airport")

table_rows = []
for airport in selected_airports:
    airport_scheduled = scheduled[scheduled["Origin"] == airport]
    airport_completed = completed[completed["Origin"] == airport]

    num_scheduled = len(airport_scheduled)
    num_completed = len(airport_completed)

    if num_scheduled == 0:
        continue

    cancel_pct = round(airport_scheduled["Cancelled"].mean() * 100, 2)
    divert_pct = round(airport_scheduled["Diverted"].mean() * 100, 2)

    if num_completed > 0:
        on_time_pct = round((airport_completed["ArrDel15"] == 0).mean() * 100, 2)
        mean_delay = round(airport_completed["ArrDelay"].mean(), 2)
    else:
        on_time_pct = None
        mean_delay = None

    table_rows.append({
        "Origin": airport,
        "Scheduled": num_scheduled,
        "Completed": num_completed,
        "On-Time %": on_time_pct,
        "Cancellation %": cancel_pct,
        "Diversion %": divert_pct,
        "Mean Arrival Delay (min)": mean_delay,
    })

summary_table = pd.DataFrame(table_rows).sort_values("On-Time %", ascending=False)
st.dataframe(summary_table, width="stretch")

# ---------------------------------------------------------------------------
# Chart 1: On-time % and cancellation % by airport (two separate panels,
# since the two metrics are on very different scales)
# ---------------------------------------------------------------------------
col1, col2 = st.columns(2)

with col1:
    st.subheader("On-Time % and Cancellation Rate by Airport")

    fig1, (ax1, ax2) = plt.subplots(1, 2, figsize=(7, 4.5))

    ax1.bar(summary_table["Origin"], summary_table["On-Time %"], color="steelblue")
    ax1.set_title("On-Time %")
    ax1.set_ylim(0, 100)
    ax1.set_ylabel("Percent")

    ax2.bar(summary_table["Origin"], summary_table["Cancellation %"], color="indianred")
    ax2.set_title("Cancellation %")

    fig1.tight_layout()
    st.pyplot(fig1, width="stretch")

# ---------------------------------------------------------------------------
# Chart 2: daily average arrival delay, with a 7-day rolling average
# ---------------------------------------------------------------------------
with col2:
    st.subheader("Daily Average Arrival Delay")

    if len(completed) == 0:
        st.info("No completed flights in this selection to chart.")
    else:
        daily_avg = completed.groupby("FlightDate")["ArrDelay"].mean()
        daily_avg = daily_avg.sort_index()
        rolling_avg = daily_avg.rolling(window=7, min_periods=1).mean()

        fig2, ax3 = plt.subplots(figsize=(6, 4.5))
        ax3.plot(daily_avg.index, daily_avg.values, color="lightgray", label="Daily average")
        ax3.plot(rolling_avg.index, rolling_avg.values, color="darkorange", linewidth=2,
                  label="7-day rolling average")
        ax3.axhline(0, color="black", linewidth=0.5)
        ax3.set_xlabel("Flight date")
        ax3.set_ylabel("Average arrival delay (min)")
        ax3.legend()
        fig2.autofmt_xdate()
        fig2.tight_layout()
        st.pyplot(fig2, width="stretch")

st.caption(
    "On-time arrival percentage and mean arrival delay are computed over completed flights only "
    "(Cancelled = 0 and Diverted = 0), per the project's standard definitions. Cancellation and "
    "diversion rates are computed over all scheduled flights in the current filter."
)
