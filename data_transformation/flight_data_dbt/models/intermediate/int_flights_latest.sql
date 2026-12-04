-- ============================================================
-- STEG 2: INTERMEDIATE
-- Fil: int_flights_latest.sql
--
-- Vad gör den här filen?
--   Vi hämtar data från API:et flera gånger per dag. Därför finns
--   samma flight flera gånger i rådatat.
--
--   Här behåller vi bara den SENASTE raden för varje flight,
--   eftersom den har den mest uppdaterade statusen.
-- ============================================================

with flights as (

    -- ref() hämtar resultatet från modellen i steg 1
    select * from {{ ref('stg_flights') }}

),

numbered as (

    select
        *,
        -- Ge varje rad ett nummer inom samma flight.
        -- Den senaste hämtningen (högst fetched_at) får nummer 1.
        row_number() over (
            partition by flight_id, departure_date, airport_iata, direction
            order by fetched_at desc
        ) as row_num
    from flights

)

-- Behåll bara rad nummer 1 = den senaste versionen av varje flight
select
    flight_id,
    departure_date,
    airport_iata,
    direction,
    airline_name,
    status,
    arrival_scheduled,
    arrival_actual,
    departure_scheduled,
    departure_actual,
    fetched_at
from numbered
where row_num = 1
