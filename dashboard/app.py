from pathlib import Path
import streamlit as st
import duckdb

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "swedavia_pappadator.duckdb"

st.set_page_config(
    page_title="Flygdata från Sveriges flygplatser",
    layout="wide")

#hämta data och cachea den i 10 minuter
@st.cache_data(ttl=600)
def run_query (sql: str):
    with duckdb.connect(str(DATA_PATH), read_only=True) as con:
        return con.sql(sql).df()

st.sidebar.header("Filter")
airports = run_query("select distinct airport_iata from marts.fct_flights order by 1")["airport_iata"].tolist()

selected_airports = st.sidebar.multiselect("Välj flygplatser", airports, default=airports)
selected_direction = st.sidebar.radio("Riktning", ["Båda", "arrivals", "departures"])

if not selected_airports:
    st.warning("Välj minst en flygplats i menyn till vänster.")
    st.stop()

airport_list = ", ".join(f"'{a}'" for a in selected_airports)
where = f"is_latest and airport_iata in ({airport_list})"
if selected_direction != "Båda":
    where += f" and direction = '{selected_direction}'"

