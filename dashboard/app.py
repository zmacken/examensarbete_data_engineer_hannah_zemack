# ============================================================
# app.py: startfil för Flygläget
# Kör med:  uv run streamlit run dashboard/app.py
# ============================================================

import streamlit as st

from db import airport_name, run_query

st.set_page_config(
    page_title="Flygläget",
    layout="wide",
)

# ---------- Sidorna i menyn ----------
# Rubrikerna är skrivna som frågor en resenär kan tänkas ha.
pages = [
    st.Page("sidor/oversikt.py", title="Är flygen i tid?", default=True),
    st.Page("sidor/sok.py", title="Hitta din flight"),
    st.Page("sidor/forandringar.py", title="Byten av gate och flygplan"),
    st.Page("sidor/bagage.py", title="Väntan på bagage"),
]
nav = st.navigation(pages)

# ---------- Flygplatsfilter i sidomenyn (gäller alla sidor) ----------
airports = run_query(
    "select distinct airport_iata from marts.fct_flights order by 1"
)["airport_iata"].tolist()

# key= gör att valet sparas i st.session_state["airports"]
# format_func visar "Stockholm Arlanda" i stället för "ARN"
st.sidebar.multiselect("Flygplatser", airports, default=airports,
                       format_func=airport_name, key="airports")

st.sidebar.caption("Data från Swedavias öppna API, hämtad två gånger om dagen.")

if not st.session_state["airports"]:
    st.warning("Välj minst en flygplats i menyn till vänster.")
    st.stop()

# ---------- Namnet överst på varje sida ----------
# Visas ovanför sidans rubrik, som en logga på en webbplats.
# Rosa (lobster pink) så att det syns att det är namnet och inte en rubrik.
st.markdown(
    "<span style='color:#c95d63; font-weight:700; letter-spacing:0.12em;'>FLYGLÄGET</span>"
    "<span style='color:#305252;'> · Hur går det egentligen för flyget i Sverige?</span>",
    unsafe_allow_html=True,
)

# ---------- Kör den sida som är vald ----------
nav.run()
