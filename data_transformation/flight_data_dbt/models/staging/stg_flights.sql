-- ============================================================
-- STEG 1: STAGING
-- Fil: stg_flights.sql
--
-- Vad gör den här filen?
--   Hämtar rådatat från tabellen raw.flights (som dlt har laddat in)
--   och plockar ut de kolumner vi behöver. De långa kolumnnamnen
--   får kortare och tydligare namn.
--
--   ändrar INTE själva datat här, vi bara städar upp namnen.
-- ============================================================

select
    flight_id,                                          -- flightnummer, t.ex. SK1415
    flight_leg_identifier__flight_departure_date_utc    as departure_date,  -- vilken dag flighten går

    airport_iata,                                       -- flygplatsen vi hämtade datan för, t.ex. ARN
    direction,                                          -- 'arrivals' (ankomst) eller 'departures' (avgång)

    airline_operator__name                              as airline_name,    -- flygbolagets namn
    location_and_status__flight_leg_status              as status,          -- t.ex. SCH, LAN, CAN

    -- Planerad och faktisk tid för ankomster
    arrival_time__scheduled_utc                         as arrival_scheduled,
    arrival_time__actual_utc                            as arrival_actual,

    -- Planerad och faktisk tid för avgångar
    departure_time__scheduled_utc                       as departure_scheduled,
    departure_time__actual_utc                          as departure_actual,

    fetched_at                                          -- när vi hämtade datan från API:et

-- source() pekar på tabellen som är definierad i models/src/sources.yaml
from {{ source('swedavia_raw', 'flights') }}
