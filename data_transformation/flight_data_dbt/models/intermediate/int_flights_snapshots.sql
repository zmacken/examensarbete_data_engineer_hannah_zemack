-- ============================================================
-- STEG 2: INTERMEDIATE
-- Fil: int_flights_snapshots.sql
--
-- Vad gör den här filen?
--   Vi hämtar data från API:et flera gånger per dag. Därför finns
--   samma flight flera gånger, en gång per hämtning (snapshot).
--   ALLA hämtningar och ALLA kolumner behålls, så att man kan jämföra
--   hur t.ex. status, tider, gate och bagage ändras över tid.
--
--   Vi lägger till två hjälpkolumner:
--     fetch_number = vilken hämtning i ordningen (1 = första gången vi såg flighten)
--     is_latest    = true på den senaste hämtningen av flighten
--
--   Det enda vi tar bort är rena dubbletter INOM SAMMA hämtning.
--   (En flight kan dyka upp två gånger i samma hämtning eftersom
--   vi frågar API:et om flera datum som överlappar.)
-- ============================================================

with flights as (

    -- ref() hämtar resultatet från modellen i steg 1
    select * from {{ ref('stg_flights') }}

),

no_duplicates as (

    select
        *,
        -- Numrera raderna inom samma flight OCH samma hämtning.
        -- Finns flighten två gånger i samma hämtning får den andra nummer 2.
        row_number() over (
            partition by flight_id, departure_date, airport_iata, direction, fetched_at
            order by query_date
        ) as duplicate_num
    from flights

)

select
    -- Alla kolumner från steg 1, utom hjälpkolumnen duplicate_num
    * exclude (duplicate_num),

    -- Vilken hämtning i ordningen det här är för flighten (1, 2, 3 ...)
    row_number() over (
        partition by flight_id, departure_date, airport_iata, direction
        order by fetched_at
    ) as fetch_number,

    -- true om det här är den senaste hämtningen av flighten
    fetched_at = max(fetched_at) over (
        partition by flight_id, departure_date, airport_iata, direction
    ) as is_latest

from no_duplicates
where duplicate_num = 1   -- behåll bara en rad per flight och hämtning
