-- ============================================================
-- STEG 3: MARTS
-- Fil: fct_flights.sql
--
-- Vad gör den här filen?
--   Det här är den färdiga tabellen som man gör analyser på.
--   En rad = en flight vid en hämtning. Samma flight finns alltså
--   flera gånger, så att man kan jämföra hur den ändras över tid.
--   Vill man bara ha senaste läget filtrerar man på: where is_latest
--
--   Alla kolumner från steg 2 finns med (bagage, gate, incheckning osv).
--   Dessutom lägger vi till några uträknade kolumner längst till höger.
-- ============================================================

with flights as (

    -- Hämta resultatet från steg 2
    select * from {{ ref('int_flights_snapshots') }}

),

times as (

    select
        *,

        -- Ankomster har sina tider i arrival-kolumnerna och avgångar i
        -- departure-kolumnerna. Här väljer vi rätt beroende på riktning,
        -- så att man har EN planerad och EN faktisk tid att jämföra.
        case
            when direction = 'arrivals' then arrival_scheduled
            else departure_scheduled
        end as scheduled_time,

        case
            when direction = 'arrivals' then arrival_actual
            else departure_actual
        end as actual_time

    from flights

)

select
    *,

    -- Försening i minuter = faktisk tid minus planerad tid.
    -- Blir tom (null) om flighten inte har landat/lyft än.
    date_diff('minute', scheduled_time, actual_time) as delay_minutes,

    -- Minuter från landning till första väskan kom ut på bandet
    date_diff('minute', arrival_actual, first_bag) as minutes_to_first_bag,

    -- Minuter från första till sista väskan
    date_diff('minute', first_bag, last_bag) as baggage_duration_minutes,

    -- true om flighten är inställd (CAN = Cancelled)
    status = 'CAN' as is_cancelled

from times
