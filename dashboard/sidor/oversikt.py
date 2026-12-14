# ============================================================
# Översikt: nyckeltal + vilka flygbolag som är mest försenade
# Använder fct_flight_summary (en rad per flight)
# ============================================================

import streamlit as st
from db import run_query, where_filters

st.title("Översikt")
where, params = where_filters()  # bygger WHERE-villkor från sidomenyns filter

# ---------- Nyckeltal ----------
kpi = run_query(f"""
    select
        count(*)                              as flights,
        avg(final_delay_minutes)              as avg_delay,
        avg(is_cancelled::int) * 100          as pct_cancelled,
        avg(had_gate_change::int) * 100       as pct_gate_change
    from marts.fct_flight_summary
    where {where}
""", tuple(params)).iloc[0]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Flighter totalt i data", f"{kpi.flights:,}".replace(",", " "))
c2.metric("Snittförsening", f"{kpi.avg_delay:.1f} min")
c3.metric("Inställda", f"{kpi.pct_cancelled:.1f} %")
c4.metric("Fick gatebyte", f"{kpi.pct_gate_change:.1f} %")

# ---------- Mest försenade flygbolag ----------
st.subheader("Mest försenade flygbolagen")
st.caption("Top tio flygbolag med minst 20 flighter i data, sorterat på snittförsening.")

delays = run_query(f"""
    select airline_name, count(*) as flighter,
           round(avg(final_delay_minutes), 1) as snittforsening
    from marts.fct_flight_summary
    where {where} and final_delay_minutes is not null
    group by airline_name
    having count(*) >= 20
    order by snittforsening desc
    limit 10
""", tuple(params))

st.bar_chart(delays, x="airline_name", y="snittforsening", horizontal=True)