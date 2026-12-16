# ============================================================
# Hitta din flight
# Sök på flightnummer eller flygbolag och se allt som hände med
# flighten, eller följ ett flygplan via dess registrering.
# ============================================================

import pandas as pd
import streamlit as st

from db import DIRECTION_NAMES, STATUS_NAMES, airport_name, fmt_date, run_query, where_filters

where, params = where_filters()
p = tuple(params)

st.title("Hitta din flight")

# total_changes i dbt räknar även statusbyten (Planerad -> Avgått), som är
# helt normala. Här räknar vi bara byten som märks för resenären.
BYTEN = ("(gate_changes + aircraft_changes + baggage_claim_changes"
         " + estimated_time_changes + check_in_desk_changes)")

# Svenska namn på fälten i fct_flight_changes
FIELD_NAMES = {
    "status": "Status", "gate": "Gate", "aircraft_registration": "Flygplan",
    "baggage_claim_unit": "Bagageband", "check_in_desk_from": "Incheckningsdisk (första)",
    "check_in_desk_to": "Incheckningsdisk (sista)", "estimated_time": "Beräknad tid",
}


def readable(field: str, value):
    """Gör ett värde läsbart: statuskod -> ord, tidsstämpel -> klockslag."""
    if value is None or value != value:      # None eller NaN
        return None
    if field == "status":
        return STATUS_NAMES.get(value, value)
    if field == "estimated_time":
        return pd.Timestamp(value).strftime("%H:%M")
    return value


def describe_change(r) -> str:
    """En ändring som en vanlig mening, t.ex. 'Gate ändrades från F32 till F36'."""
    field = FIELD_NAMES.get(r.field_name, r.field_name)
    old, new = readable(r.field_name, r.old_value), readable(r.field_name, r.new_value)
    if r.change_type == "tillagd":
        return f"{field} sattes till **{new}**"
    if r.change_type == "borttagen":
        return f"{field} togs bort (var {old})"
    return f"{field} ändrades från {old} till **{new}**"


def show_flight_story(flight):
    """Visar en flights slutläge + allt som ändrades, i tidsordning."""
    st.divider()
    when = pd.Timestamp(flight.scheduled_time)
    st.subheader(f"{flight.flight_id}, {flight.airline_name}")
    st.caption(f"{DIRECTION_NAMES.get(flight.direction)} {airport_name(flight.airport_iata)}, "
               f"{fmt_date(when)} kl {when:%H:%M} enligt tidtabellen")

    delay = flight.final_delay_minutes
    c1, c2, c3 = st.columns(3)
    c1.metric("Status", STATUS_NAMES.get(flight.final_status, flight.final_status))
    c2.metric("Försening", "–" if delay != delay else f"{delay:.0f} min")  # delay != delay = NaN
    c3.metric("Antal byten", int(flight.byten),
              help="Gate, flygplan, bagageband, incheckning eller beräknad tid "
                   "som byttes efter att de redan var bestämda.")

    changes = run_query("""
        select seen_date, fetch_number, field_name, old_value, new_value, change_type
        from marts.fct_flight_changes
        where flight_id = ? and departure_date = ? and airport_iata = ? and direction = ?
        order by seen_date, fetch_number
    """, (flight.flight_id, flight.departure_date, flight.airport_iata, flight.direction))

    if changes.empty:
        st.write("Inget ändrades för den här flighten.")
        return

    st.markdown("**Det här hände**")
    # En rad per dag, med alla ändringar den dagen
    for day, group in changes.groupby("seen_date", sort=True):
        lines = "; ".join(describe_change(r) for r in group.itertuples())
        st.markdown(f"- **{fmt_date(pd.Timestamp(day))}:** {lines}")


tab_flight, tab_plane = st.tabs(["Sök flight", "Följ ett flygplan"])

# ---------- Flik 1: sök flight eller flygbolag ----------
with tab_flight:
    col_search, col_random = st.columns([3, 1], vertical_alignment="bottom")
    term = col_search.text_input("Flightnummer eller flygbolag",
                                 placeholder="t.ex. SK1415 eller Norwegian").strip()
    random_clicked = col_random.button("Visa en slumpad flight med många byten")

    if random_clicked:
        # Hämta ALLA flighter med minst 3 byten (cachas), och slumpa sedan
        # EN av dem i Python. Slumpar man i SQL med random() sparar cachen
        # svaret, och då blir det samma flight varje klick.
        candidates = run_query(f"""
            select *, {BYTEN} as byten from marts.fct_flight_summary
            where {where} and {BYTEN} >= 3
        """, p)
        st.session_state["random_flight"] = candidates.sample(1)

    if term:
        results = run_query(f"""
            select *, {BYTEN} as byten from marts.fct_flight_summary
            where {where} and (flight_id ilike ? or airline_name ilike ?)
            order by scheduled_time desc
            limit 200
        """, p + (f"%{term}%", f"%{term}%"))

        if results.empty:
            st.info("Ingen flight matchade sökningen.")
        else:
            # Tabellen med svenska rubriker och läsbara värden
            table = pd.DataFrame({
                "Flight": results["flight_id"],
                "Flygbolag": results["airline_name"],
                "Typ": results["direction"].map(DIRECTION_NAMES),
                "Flygplats": results["airport_iata"].map(airport_name),
                "Tidtabell": results["scheduled_time"].dt.strftime("%Y-%m-%d %H:%M"),
                "Status": results["final_status"].map(STATUS_NAMES),
                "Försening (min)": results["final_delay_minutes"],
                "Byten": results["byten"],
            })
            st.caption(f"{len(results)} träffar, senaste först (högst 200). "
                       "Klicka på en rad för att se vad som hände.")
            event = st.dataframe(table, hide_index=True, width="stretch",
                                 on_select="rerun", selection_mode="single-row")
            if event.selection.rows:
                show_flight_story(results.iloc[event.selection.rows[0]])

    elif "random_flight" in st.session_state and not st.session_state["random_flight"].empty:
        show_flight_story(st.session_state["random_flight"].iloc[0])

# ---------- Flik 2: följ ett flygplan ----------
with tab_plane:
    st.caption("Varje flygplan har en egen registrering, ungefär som en "
               "registreringsskylt på en bil. Svenska plan börjar med SE.")
    reg = st.text_input("Flygplanets registrering", placeholder="t.ex. SE-MKC")
    # I datan sparas registreringen utan bindestreck (SEMKC), så vi tar bort det
    reg = reg.replace("-", "").strip()

    if reg:
        plane = run_query(f"""
            select aircraft_registration, scheduled_time, flight_id, airline_name,
                   airport_iata, direction, status_swedish
            from marts.fct_flights
            where is_latest and {where} and aircraft_registration ilike ?
            order by scheduled_time desc
            limit 500
        """, p + (f"%{reg}%",))

        if plane.empty:
            st.info("Inget flygplan med den registreringen hittades.")
        else:
            st.caption(f"{len(plane)} flighter med {plane['aircraft_registration'].nunique()} "
                       "flygplan, senaste först (högst 500).")
            st.dataframe(pd.DataFrame({
                "Registrering": plane["aircraft_registration"],
                "Tidtabell": plane["scheduled_time"].dt.strftime("%Y-%m-%d %H:%M"),
                "Flight": plane["flight_id"],
                "Flygbolag": plane["airline_name"],
                "Typ": plane["direction"].map(DIRECTION_NAMES),
                "Flygplats": plane["airport_iata"].map(airport_name),
                "Status": plane["status_swedish"],
            }), hide_index=True, width="stretch")
