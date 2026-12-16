# ============================================================
# Väntan på bagage
# Svarar på: hur länge får man vänta på första väskan efter landning,
# och skiljer det sig mellan flygplatser och flygbolag?
# Använder fct_flights (senaste hämtningen av varje ankomst).
# ============================================================

import streamlit as st

from charts import bar_chart
from db import airport_name, run_query, where_filters

where, params = where_filters()
p = tuple(params)

st.title("Hur länge väntar du på väskan?")
st.caption("Minuter från att planet landat tills den första väskan kommer ut på "
           "bandet. Vi visar medianen: hälften av flighterna går snabbare och "
           "hälften långsammare. Värden under 0 och över 120 minuter är "
           "borttagna eftersom de troligen är felregistreringar.")

# Gemensamt villkor: landade ankomster med rimlig väntetid
BAGS = f"""
    is_latest and direction = 'arrivals' and status = 'LAN' and {where}
    and minutes_to_first_bag between 0 and 120
"""

# ---------- Per flygplats ----------
airports = run_query(f"""
    select airport_iata,
           median(minutes_to_first_bag) as minuter,
           count(*)                     as flighter
    from marts.fct_flights
    where {BAGS}
    group by airport_iata
    having count(*) >= 10
""", p)
airports["flygplats"] = airports["airport_iata"].map(airport_name)

if len(airports) > 1:
    fastest = airports.sort_values("minuter").iloc[0]
    st.subheader(f"Snabbast bagage på {fastest.flygplats}: "
                 f"{fastest.minuter:.0f} minuter")
    bar_chart(airports, "flygplats", "minuter", "Minuter till första väskan (median)",
              unit=" min", ascending=True)

# Malmö saknar bagagedata i API:et. Säg det i stället för att låta den bara saknas.
if "MMX" in st.session_state.get("airports", []):
    st.caption("Malmö finns inte med: Swedavias API har ingen bagagedata därifrån.")

st.divider()

# ---------- Per flygbolag, inom EN flygplats ----------
# Flygbolag jämförs inom samma flygplats. Annars ser bolag som mest
# flyger till Arlanda (längre väntan) långsamma ut, oavsett bolaget.
st.subheader("Jämför flygbolagen på en flygplats")

options = [a for a in airports["airport_iata"]] if not airports.empty else []
if options:
    left, right = st.columns([2, 1])
    chosen = left.selectbox("Flygplats", options, format_func=airport_name,
                            index=options.index("ARN") if "ARN" in options else 0)
    order = right.radio("Visa", ["Snabbast", "Långsammast"], horizontal=True)

    airlines = run_query(f"""
        select airline_name,
               median(minutes_to_first_bag) as minuter
        from marts.fct_flights
        where {BAGS} and airport_iata = ?
        group by airline_name
        having count(*) >= 10
    """, p + (chosen,))

    word = "snabbaste" if order == "Snabbast" else "långsammaste"
    st.caption(f"De 10 {word} flygbolagen på {airport_name(chosen)}. "
               "Bara flygbolag med minst 10 landningar.")
    bar_chart(airlines, "airline_name", "minuter", "Minuter till första väskan (median)",
              unit=" min", ascending=(order == "Snabbast"))
