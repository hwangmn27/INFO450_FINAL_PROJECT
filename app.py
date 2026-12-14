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
    "using scheduled departures from August 2025 through July 2026. Use the filters below to "
    "narrow the airports and date range; the table and charts update to match."
)

# ---------------------------------------------------------------------------
# Widgets
# ---------------------------------------------------------------------------
st.header("Filters")

airport_list = sorted(df["Origin"].unique())
selected_airports = st.multiselect(
    "Departure airport", airport_list, default=airport_list
)

earliest_date = df["FlightDate"].min().date()
latest_date = df["FlightDate"].max().date()
date_range = st.slider(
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
st.header("Reliability by Airport")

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
st.table(summary_table)

# ---------------------------------------------------------------------------
# Charts, side by side so each one is smaller
# ---------------------------------------------------------------------------
chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    # On-time % and cancellation % by airport, as two subplots rather than
    # one shared axis, because the two measures are on very different
    # scales -- on-time is roughly 75-80% and cancellation is roughly 2%,
    # so on a shared axis the cancellation bars would be too small to read.
    st.header("On-Time % and Cancellation Rate by Airport")

    fig1, (ax1, ax2) = plt.subplots(1, 2, figsize=(6, 3))

    ax1.bar(summary_table["Origin"], summary_table["On-Time %"])
    ax1.set_title("On-Time %")
    ax1.set_ylim(0, 100)

    ax2.bar(summary_table["Origin"], summary_table["Cancellation %"])
    ax2.set_title("Cancellation %")

    fig1.tight_layout()
    st.pyplot(fig1)

with chart_col2:
    # Daily average arrival delay, with a 7-day rolling average
    st.header("Daily Average Arrival Delay")

    if len(completed) == 0:
        st.info("No completed flights in this selection to chart.")
    else:
        daily_avg = completed.groupby("FlightDate")["ArrDelay"].mean()
        daily_avg = daily_avg.sort_index()
        rolling_avg = daily_avg.rolling(window=7, min_periods=1).mean()

        fig3, ax3 = plt.subplots(figsize=(6, 3))
        ax3.plot(daily_avg.index, daily_avg.values, label="Daily average")
        ax3.plot(rolling_avg.index, rolling_avg.values, label="7-day rolling average")
        ax3.axhline(0, color="black", linewidth=0.5)
        ax3.set_xlabel("Flight date")
        ax3.set_ylabel("Average arrival delay (min)")
        ax3.legend()
        fig3.autofmt_xdate()
        st.pyplot(fig3)

st.caption(
    "On-time arrival percentage and mean arrival delay are computed over completed flights only "
    "(Cancelled = 0 and Diverted = 0), per the project's standard definitions. Cancellation and "
    "diversion rates are computed over all scheduled flights in the current filter."
)
