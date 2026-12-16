# ============================================================
# Är flygen i tid? (startsidan)
# Svarar på: hur punktliga är flygen, vilka dagar och tider är sämst,
# vilka flygplatser och flygbolag är oftast sena, och hur många
# flighter försvann från tavlan.
# Använder fct_flight_summary (en rad per flight).
# ============================================================

import streamlit as st

from charts import (BASE, HIGHLIGHT, INDIGO, SLATE, bar_chart, donut_chart, heatmap,
                    line_chart_with_peak)
from db import FLOWN, ON_TIME_MINUTES, airport_name, fmt_date, pct, run_query, where_filters

where, params = where_filters()
p = tuple(params)

st.title("Är flygen i tid?")

# ---------- Period ----------
period = run_query(f"""
    select min(cast(scheduled_time as date)) as fran,
           max(cast(scheduled_time as date)) as till
    from marts.fct_flight_summary
    where {where} and {FLOWN}
""", p).iloc[0]

st.caption(
    f"Flighter mellan {fmt_date(period.fran)} och {fmt_date(period.till)} {period.till.year}. "
    f"En flight räknas som i tid om den är högst {ON_TIME_MINUTES} minuter sen, "
    "samma gräns som flygbranschen använder."
)

# ---------- Nyckeltal ----------
# Avgångar och ankomster visas var för sig: ankomsttiden är när planet
# landar, så ankomster ser ofta tidiga ut. Slår man ihop dem tar de
# tidiga ankomsterna ut de sena avgångarna.
kpi = run_query(f"""
    select
        count(*) filter (where final_status in ('LAN', 'ACT'))                         as genomforda,
        avg((final_delay_minutes <= {ON_TIME_MINUTES})::int)
            filter (where direction = 'departures' and final_status = 'ACT') * 100      as avgang_i_tid,
        avg((final_delay_minutes <= {ON_TIME_MINUTES})::int)
            filter (where direction = 'arrivals' and final_status = 'LAN') * 100        as ankomst_i_tid,
        avg((final_status = 'CAN')::int) * 100                                          as installda
    from marts.fct_flight_summary
    where {where} and {FLOWN}
""", p).iloc[0]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Avgångar i tid", f"{kpi.avgang_i_tid:.0f} %")
c2.metric("Ankomster i tid", f"{kpi.ankomst_i_tid:.0f} %")
c3.metric("Inställda", pct(kpi.installda))
c4.metric("Avgångar och ankomster", f"{kpi.genomforda:,.0f}".replace(",", " "),
          help="En inrikesflight räknas två gånger: som avgång på en flygplats "
               "och som ankomst på en annan.")

st.divider()

# Svensk tid oavsett vilken dator appen körs på (viktigt för veckodag och klockslag)
LOCAL = "timezone('Europe/Stockholm', scheduled_time)"

# ---------- Munkdiagram: hur gick det för alla planerade avgångar? ----------
# Här räknas ALLA planerade avgångar, även borttagna. Därför blir andelen
# i tid lägre än i nyckeltalet ovan, som bara räknar avgångar som gick.
outcome = run_query(f"""
    select case when final_status = 'DEL'                        then 'Borttagen från tavlan'
                when final_status = 'CAN'                        then 'Inställd'
                when final_delay_minutes <= {ON_TIME_MINUTES}    then 'I tid'
                else 'Mer än {ON_TIME_MINUTES} min sen' end      as utfall,
           count(*) as antal
    from marts.fct_flight_summary
    where {where} and direction = 'departures' and final_status in ('ACT', 'CAN', 'DEL')
    group by 1
""", p)

if not outcome.empty:
    total = outcome.antal.sum()
    share = lambda name: outcome.loc[outcome.utfall == name, "antal"].sum() / total * 100
    on_time, removed_share = share("I tid"), share("Borttagen från tavlan")

    left, right = st.columns([3, 2], vertical_alignment="center")
    with left:
        st.subheader(f"{on_time:.0f} % av alla planerade avgångar gick i tid")
        st.caption(f"Här räknas alla avgångar som stod i tidtabellen. {removed_share:.0f} % "
                   "försvann från tavlan och flög aldrig. Därför är siffran lägre än "
                   f"de {kpi.avgang_i_tid:.0f} % ovan, som bara gäller avgångar som gick.")
        donut_chart(outcome, "utfall", "antal",
                    order=["I tid", f"Mer än {ON_TIME_MINUTES} min sen", "Inställd",
                           "Borttagen från tavlan"],
                    colors=[BASE, HIGHLIGHT, INDIGO, SLATE],   # sena = rosa, det vi vill visa
                    center_text=f"{on_time:.0f} %")

# ---------- Linjegraf: punktlighet dag för dag ----------
daily = run_query(f"""
    select cast({LOCAL} as date)                                       as dag,
           avg((final_delay_minutes > {ON_TIME_MINUTES})::int) * 100   as andel_sena
    from marts.fct_flight_summary
    where {where} and direction = 'departures' and final_status = 'ACT'
    group by 1
    having count(*) >= 10          -- dagar med väldigt få avgångar ger slumpiga toppar
    order by 1
""", p)

if len(daily) >= 7:
    worst_day = daily.loc[daily.andel_sena.idxmax()]
    st.subheader(f"{fmt_date(worst_day.dag)} var värst: {worst_day.andel_sena:.0f} % "
                 "av avgångarna var sena")
    st.caption(f"Andel avgångar per dag som var mer än {ON_TIME_MINUTES} minuter sena. "
               f"Den streckade linjen är snittet ({daily.andel_sena.mean():.0f} %). "
               "Datan visar inte varför vissa dagar var sämre.")
    line_chart_with_peak(daily, "dag", "andel_sena", "Sena avgångar (%)",
                         peak_label=f"{fmt_date(worst_day.dag)}: {worst_day.andel_sena:.0f} %")

# ---------- Värmekarta: veckodag och tid på dygnet ----------
DAYS = ["Måndag", "Tisdag", "Onsdag", "Torsdag", "Fredag", "Lördag", "Söndag"]
heat = run_query(f"""
    select isodow({LOCAL})                                              as dag_nr,
           (hour({LOCAL}) // 3) * 3                                     as timme,   -- block om 3 timmar
           avg((final_delay_minutes > {ON_TIME_MINUTES})::int) * 100    as andel_sena
    from marts.fct_flight_summary
    where {where} and direction = 'departures' and final_status = 'ACT'
      and hour({LOCAL}) >= 6       -- nattens fåtal avgångar ger slumpiga rutor
    group by 1, 2
    having count(*) >= 20
""", p)

if len(heat) >= 10:
    heat["dag"] = heat.dag_nr.map(lambda d: DAYS[d - 1])
    heat["tid"] = heat.timme.map(lambda h: f"{h:02d}–{h + 3:02d}")
    best_cell = heat.loc[heat.andel_sena.idxmin()]
    worst_cell = heat.loc[heat.andel_sena.idxmax()]
    st.subheader(f"Flyg helst {best_cell.dag.lower()} kl {best_cell.tid}, "
                 f"undvik {worst_cell.dag.lower()} kl {worst_cell.tid}")
    st.caption(f"Andel avgångar som var mer än {ON_TIME_MINUTES} minuter sena, per veckodag "
               "och tid på dygnet. Mörkare ruta = fler sena. Tomma rutor har för få avgångar.")
    heatmap(heat, "tid", "dag", "andel_sena", "Avgångstid", y_order=DAYS, unit=" %")

st.divider()

# ---------- Punktlighet per flygplats ----------
airports = run_query(f"""
    select airport_iata,
           avg((final_delay_minutes <= {ON_TIME_MINUTES})::int) * 100 as andel_i_tid
    from marts.fct_flight_summary
    where {where} and direction = 'departures' and final_status = 'ACT'
    group by airport_iata
""", p)
airports["flygplats"] = airports["airport_iata"].map(airport_name)

if len(airports) > 1:
    ranked = airports.sort_values("andel_i_tid", ascending=False)
    best, second = ranked.iloc[0], ranked.iloc[1]
    # Rubriken är själva slutsatsen, så att man inte behöver tolka grafen själv.
    # Är de två bästa lika efter avrundning nämns båda.
    tie = round(best.andel_i_tid) == round(second.andel_i_tid)
    if tie:
        st.subheader(f"{best.flygplats} och {second.flygplats} har störst andel avgångar i tid")
    else:
        st.subheader(f"{best.flygplats} har störst andel avgångar i tid")
    st.caption(f"Andel avgångar som lämnade högst {ON_TIME_MINUTES} minuter efter tidtabellen.")
    bar_chart(airports, "flygplats", "andel_i_tid", "Avgångar i tid (%)", unit=" %",
              highlight=2 if tie else 1)  # rosa på de staplar rubriken nämner

# ---------- Flygbolagen som oftast är sena ----------
# Vi rangordnar på ANDEL sena avgångar i stället för snittförsening.
# Ett snitt kan dras upp av en enda flight som var flera timmar sen.
late = run_query(f"""
    select airline_name,
           count(*)                                                    as avgangar,
           avg((final_delay_minutes > {ON_TIME_MINUTES})::int) * 100   as andel_sena
    from marts.fct_flight_summary
    where {where} and direction = 'departures' and final_status = 'ACT'
    group by airline_name
    having count(*) >= 30          -- minst 30 avgångar, annars avgör slumpen
""", p)

if not late.empty:
    worst = late.sort_values("andel_sena", ascending=False).iloc[0]
    st.subheader(f"{worst.airline_name} är oftast sena: "
                 f"{worst.andel_sena:.0f} % av avgångarna")
    st.caption(f"Andel avgångar som var mer än {ON_TIME_MINUTES} minuter sena. "
               "Bara flygbolag med minst 30 avgångar.")
    bar_chart(late, "airline_name", "andel_sena", "Sena avgångar (%)", unit=" %")

# ---------- Flighter som försvann från tavlan ----------
removed = run_query(f"""
    select airline_name,
           count(*)                                   as flighter,
           avg((final_status = 'DEL')::int) * 100     as andel_borttagna
    from marts.fct_flight_summary
    where {where} and final_status <> 'SCH'          -- SCH = har inte gått än
    group by airline_name
    having count(*) >= 50
       -- minst 20 flighter som faktiskt gick, så att bolag som bara finns
       -- som borttagna rader (troligen felaktiga poster) inte toppar listan
       and count(*) filter (where final_status in ('LAN', 'ACT')) >= 20
""", p)

if not removed.empty:
    top = removed.sort_values("andel_borttagna", ascending=False).iloc[0]
    st.subheader(f"{top.airline_name}: {top.andel_borttagna:.0f} % av flighterna "
                 "försvann från tavlan")
    st.caption("Flighter som stod som borttagna i varje hämtning och aldrig flög. "
               "Datan säger inte varför. Det kan till exempel vara flighter som "
               "ställts in långt i förväg. Bara flygbolag med minst 50 flighter, "
               "varav minst 20 som faktiskt gick.")
    bar_chart(removed, "airline_name", "andel_borttagna",
              "Borttagna flighter (%)", unit=" %")
