# ============================================================
# app.py: startfil
# Kör med:  uv run streamlit run dashboard/app.py
# ============================================================

import streamlit as st
from db import run_query

st.set_page_config(
    page_title="Flygdata från Sveriges största flygplatser",
    layout="wide",
)

# ---------- Sidorna i menyn ----------
pages = [
    st.Page("sidor/oversikt.py", title="Översikt", default=True),
    st.Page("sidor/sok.py", title="Sök flight"),
    st.Page("sidor/forandringar.py", title="Gatebyten & ändringar"),
    st.Page("sidor/bagage.py", title="Bagage"),
]
nav = st.navigation(pages)

# ---------- Filter i sidomenyn (gäller alla sidor) ----------
st.sidebar.header("Filter")

airports = run_query(
    "select distinct airport_iata from marts.fct_flights order by 1"
)["airport_iata"].tolist()

# key= gör att valet sparas i st.session_state["airports"]
st.sidebar.multiselect("Flygplatser", airports, default=airports, key="airports")

st.sidebar.radio(
    "Riktning",
    ["Båda", "arrivals", "departures"],
    format_func={"Båda": "Båda", "arrivals": "Ankomster", "departures": "Avgångar"}.get,
    key="direction",
)

if not st.session_state["airports"]:
    st.warning("Välj minst en flygplats i menyn till vänster.")
    st.stop()

# ---------- Kör den sida som är vald ----------
nav.run()
