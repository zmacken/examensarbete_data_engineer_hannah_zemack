# ============================================================
# Byten av gate och flygplan
# Svarar på: hur ofta byts gate och flygplan, och var händer det mest?
# Vi hämtar data två gånger om dagen (kl 10 och 22) och jämför
# hämtningarna. Ett "byte" = något som redan var bestämt fick ett nytt värde.
# ============================================================

import streamlit as st

from charts import bar_chart
from db import FLOWN, airport_name, pct, run_query, where_filters

where, params = where_filters()
p = tuple(params)

st.title("Byten av gate och flygplan")
st.caption("Vi har hämtat flygdata två gånger om dagen, klockan 10 och 22, och "
           "jämfört hämtningarna. Ett byte betyder att något som redan var "
           "bestämt ändrades. Byten som sker mellan två hämtningar och "
           "sedan ändras tillbaka syns inte.")

# Bara flighter som faktiskt gick (inte inställda, borttagna eller framtida)
GICK = f"{FLOWN} and final_status <> 'CAN'"

# ---------- Nyckeltal ----------
kpi = run_query(f"""
    select avg(had_gate_change::int) * 100      as gatebyte,
           avg(had_aircraft_change::int) * 100  as flygplansbyte
    from marts.fct_flight_summary
    where {where} and {GICK}
""", p).iloc[0]

c1, c2 = st.columns(2)
c1.metric("Flighter som bytte gate", pct(kpi.gatebyte))
c2.metric("Flighter som bytte flygplan", pct(kpi.flygplansbyte),
          help="Flygplanet med en viss registrering byttes mot ett annat. "
               "Som resenär märker man det sällan.")

st.divider()

# ---------- Gatebyten per flygplats ----------
gates = run_query(f"""
    select airport_iata, avg(had_gate_change::int) * 100 as andel
    from marts.fct_flight_summary
    where {where} and {GICK}
    group by airport_iata
""", p)
gates["flygplats"] = gates["airport_iata"].map(airport_name)

if len(gates) > 1:
    top = gates.sort_values("andel", ascending=False).iloc[0]
    st.subheader(f"Gaten byts oftast på {top.flygplats}")
    st.caption("Andel flighter som bytte gate minst en gång.")
    bar_chart(gates, "flygplats", "andel", "Flighter med gatebyte (%)", unit=" %")

    # Kolla om de flesta byten på toppflygplatsen går FRÅN samma gate.
    # Då är det troligen en förvald gate som ersätts, inte ett riktigt byte.
    from_gate = run_query("""
        select old_value, count(*) * 1.0 / sum(count(*)) over () as andel
        from marts.fct_flight_changes
        where airport_iata = ? and field_name = 'gate' and change_type = 'ändrad'
        group by old_value
        order by andel desc
        limit 1
    """, (top.airport_iata,))
    if not from_gate.empty and from_gate.andel.iloc[0] >= 0.5:
        st.caption(f"Obs: {from_gate.andel.iloc[0] * 100:.0f} % av bytena på {top.flygplats} "
                   f"går från gate {from_gate.old_value.iloc[0]}. Det kan vara en förvald "
                   "gate som byts mot den riktiga, snarare än ett verkligt byte.")

# ---------- Gatebyten per flygbolag ----------
airlines = run_query(f"""
    select airline_name, avg(had_gate_change::int) * 100 as andel
    from marts.fct_flight_summary
    where {where} and {GICK}
    group by airline_name
    having count(*) >= 50
""", p)

if not airlines.empty:
    top = airlines.sort_values("andel", ascending=False).iloc[0]
    st.subheader(f"{top.airline_name} byter gate oftast")
    st.caption("Andel flighter som bytte gate minst en gång. Bara flygbolag med "
               "minst 50 flighter. Välj en enda flygplats i menyn för en rättvisare "
               "jämförelse, eftersom stora flygplatser byter oftare.")
    bar_chart(airlines, "airline_name", "andel", "Flighter med gatebyte (%)", unit=" %")

# ---------- Vad byts oftast? ----------
# Status och beräknad tid är borttagna: de ändras naturligt för varje
# flight (Planerad -> Avgått) och säger inget om störningar.
FIELDS = {
    "gate": "Gate",
    "aircraft_registration": "Flygplan",
    "baggage_claim_unit": "Bagageband",
    "check_in_desk_from": "Incheckningsdisk",
    "check_in_desk_to": "Incheckningsdisk",   # första och sista disken räknas som en sak
}
fields = run_query(f"""
    select field_name, count(distinct (flight_id, departure_date, airport_iata, direction)) as flighter
    from marts.fct_flight_changes
    where {where} and change_type = 'ändrad'
      and field_name in ({', '.join('?' for _ in FIELDS)})
    group by field_name
""", p + tuple(FIELDS))
fields["vad"] = fields["field_name"].map(FIELDS)
fields = fields.groupby("vad", as_index=False)["flighter"].max()  # incheckning: ta den största

if not fields.empty:
    st.subheader("Vad byts oftast?")
    st.caption("Antal flighter där saken byttes minst en gång. Bagagebanden "
               "byts nästan alltid från band 3 eller 4, så där är det troligen ett "
               "förvalt band som ersätts med det riktiga, inte ett verkligt byte.")
    bar_chart(fields, "vad", "flighter", "Antal flighter", highlight=0)
