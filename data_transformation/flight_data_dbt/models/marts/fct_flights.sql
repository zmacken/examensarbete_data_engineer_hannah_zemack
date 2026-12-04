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
--   Ankomster har sina tider i arrival-kolumnerna och avgångar
--   i departure-kolumnerna. Här slår vi ihop dem till EN planerad
--   tid och EN faktisk tid, och räknar ut förseningen i minuter.
-- ============================================================

with flights as (

    -- Hämta resultatet från steg 2
    select * from {{ ref('int_flights_snapshots') }}

),

times as (

    select
        flight_id,
        departure_date,
        airport_iata,
        direction,
        airline_name,
        status,
        fetched_at,      -- när hämtningen gjordes
        fetch_number,    -- vilken hämtning i ordningen
        is_latest,       -- true på senaste hämtningen

        -- Välj rätt tid beroende på om det är en ankomst eller avgång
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

    -- true om flighten är inställd (CAN = Cancelled)
    status = 'CAN' as is_cancelled

from times
