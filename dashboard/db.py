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

def where_filters(use_direction: bool = True):
    """Bygger WHERE-villkor + parametrar från sidomenyns filter.

    Returnerar t.ex. ("airport_iata in (?, ?) and direction = ?", ["ARN", "GOT", "arrivals"])
    """
    airports = st.session_state.get("airports", [])
    direction = st.session_state.get("direction", "Båda")

    parts, params = [], []

    if airports:
        # Ett ? per vald flygplats: "in (?, ?, ?)"
        parts.append(f"airport_iata in ({', '.join('?' for _ in airports)})")
        params += airports

    if use_direction and direction != "Båda":
        parts.append("direction = ?")
        params.append(direction)

    # "true" om inga filter är valda, så att SQL:en ändå blir giltig
    return " and ".join(parts) or "true", params