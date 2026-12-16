# ============================================================
# db.py
# Gemensam kod för alla sidor:
#   - run_query(): kör SQL mot DuckDB och cachar svaret
#   - where_filters(): bygger WHERE-villkoret från flygplatsfiltret
#   - Översättningar från koder (ARN, LAN ...) till vanlig svenska
# ============================================================

from pathlib import Path

import duckdb
import streamlit as st

# Projektets rotmapp (två nivåer upp från den här filen)
ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "swedavia_pappadator.duckdb"

# ---------- Översättningar till vanlig svenska ----------
AIRPORT_NAMES = {
    "ARN": "Stockholm Arlanda",
    "BMA": "Stockholm Bromma",
    "GOT": "Göteborg Landvetter",
    "KRN": "Kiruna",
    "LLA": "Luleå",
    "MMX": "Malmö",
    "OSD": "Åre Östersund",
    "RNB": "Ronneby",
    "UME": "Umeå",
    "VBY": "Visby",
}

STATUS_NAMES = {
    "LAN": "Landat",
    "ACT": "Avgått",
    "CAN": "Inställd",
    "DEL": "Borttagen från tavlan",
    "SCH": "Planerad",
    "SEQ": "Ny beräknad tid",
}

DIRECTION_NAMES = {"arrivals": "Ankomst", "departures": "Avgång"}

# ---------- Vilka flighter som räknas ----------
# Status DEL betyder "Borttagen" (INTE "Delayed"). De flighterna har aldrig
# flugit enligt datan, och SCH är flighter som inte har gått än.
# För statistik tar vi därför bara med flighter som landat, avgått eller ställts in.
# Används mot fct_flight_summary (kolumnen final_status).
FLOWN = "final_status in ('LAN', 'ACT', 'CAN')"

# En flight räknas som "i tid" om den är högst så här många minuter sen.
# 15 minuter är samma gräns som flygbranschen använder.
ON_TIME_MINUTES = 15


@st.cache_data(ttl=600)  # spara svaret i 10 minuter
def run_query(sql: str, params: tuple = ()):
    """Kör en SQL-fråga och returnera en DataFrame.

    params = värden som ersätter ? i SQL:en, i samma ordning.
    Då kan ingen "lura in" egen SQL via sökrutan (SQL-injektion).
    """
    with duckdb.connect(str(DATA_PATH), read_only=True) as con:
        return con.execute(sql, list(params)).df()


def where_filters():
    """Bygger WHERE-villkor + parametrar från flygplatsfiltret i sidomenyn.

    Returnerar t.ex. ("airport_iata in (?, ?)", ["ARN", "GOT"])
    """
    airports = st.session_state.get("airports", [])
    if not airports:
        return "true", []
    # Ett ? per vald flygplats: "in (?, ?, ?)"
    return f"airport_iata in ({', '.join('?' for _ in airports)})", list(airports)


MONTHS = ["jan", "feb", "mars", "april", "maj", "juni",
          "juli", "aug", "sep", "okt", "nov", "dec"]


def fmt_date(d) -> str:
    """Datum på svenska, t.ex. 3 nov (Python skriver annars månaden på engelska)."""
    return f"{d.day} {MONTHS[d.month - 1]}"


def pct(value: float, decimals: int = 1) -> str:
    """Procent med svenskt decimalkomma, t.ex. 0,6 %."""
    return f"{value:.{decimals}f} %".replace(".", ",")


def airport_name(code: str) -> str:
    """ARN -> Stockholm Arlanda (eller koden om namnet saknas)."""
    return AIRPORT_NAMES.get(code, code)
