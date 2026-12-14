# ============================================================
# db.py
# Gemensam kod för alla sidor:
#   - run_query(): kör SQL mot DuckDB och cachar svaret
#   - where_filters(): bygger WHERE-villkoret från filtren i sidomenyn
# ============================================================

from pathlib import Path
import duckdb
import streamlit as st

# Projektets rotmapp (två nivåer upp från den här filen)
ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "swedavia_pappadator.duckdb"

@st.cache_data(ttl=600)  # spara svaret i 10 minuter
def run_query(sql: str, params: tuple = ()):
    """Kör en SQL-fråga och returnera en DataFrame.

    params = värden som ersätter ? i SQL:en, i samma ordning.
    Då kan ingen "lura in" egen SQL via sökrutan (SQL-injektion).
    """
    with duckdb.connect(str(DATA_PATH), read_only=True) as con:
        return con.execute(sql, list(params)).df()