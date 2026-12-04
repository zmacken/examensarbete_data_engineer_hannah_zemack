-- ============================================================
-- STEG 1: STAGING
-- Fil: stg_flights.sql
--
-- Vad gör den här filen?
--   Hämtar rådatat från tabellen raw.flights (som dlt har laddat in).
--   ALLA kolumner tas med. De långa kolumnnamnen från dlt
--   (t.ex. baggage__first_bag_utc) får kortare och tydligare namn.
--
--   Vi ändrar INTE själva datat här, vi bara städar upp namnen.
--   Kolumnerna är grupperade efter vad de handlar om.
-- ============================================================

select

    -- ---------- Flighten ----------
    flight_id,                                                  -- flightnummer, t.ex. SK1415
    flight_leg_identifier__flight_departure_date_utc    as departure_date,       -- vilken dag flighten går
    flight_leg_identifier__callsign                     as callsign,             -- anropssignal, t.ex. SAS1415
    flight_leg_identifier__aircraft_registration        as aircraft_registration, -- flygplanets registrering
    flight_leg_identifier__ssr_code                     as ssr_code,             -- transponderkod
    di_indicator,                                               -- D = inrikes, I = utrikes

    -- ---------- Var och när vi hämtade datan ----------
    airport_iata,                                               -- flygplatsen vi frågade API:et om, t.ex. ARN
    direction,                                                  -- 'arrivals' (ankomst) eller 'departures' (avgång)
    query_date,                                                 -- datumet vi frågade API:et om
    fetched_at,                                                 -- när vi hämtade datan

    -- ---------- Rutt ----------
    flight_leg_identifier__departure_airport_iata       as departure_airport_iata,
    flight_leg_identifier__departure_airport_icao       as departure_airport_icao,
    departure_airport_swedish,
    departure_airport_english,
    flight_leg_identifier__arrival_airport_iata         as arrival_airport_iata,
    flight_leg_identifier__arrival_airport_icao         as arrival_airport_icao,
    arrival_airport_swedish,
    arrival_airport_english,

    -- ---------- Flygbolag ----------
    airline_operator__iata                              as airline_iata,
    airline_operator__icao                              as airline_icao,
    airline_operator__name                              as airline_name,

    -- ---------- Status ----------
    location_and_status__flight_leg_status              as status,          -- kod, t.ex. SCH, LAN, CAN
    location_and_status__flight_leg_status_swedish      as status_swedish,
    location_and_status__flight_leg_status_english      as status_english,

    -- ---------- Terminal och gate ----------
    location_and_status__terminal                       as terminal,
    location_and_status__gate                           as gate,
    location_and_status__gate_action                    as gate_action,
    location_and_status__gate_action_swedish            as gate_action_swedish,
    location_and_status__gate_action_english            as gate_action_english,
    location_and_status__gate_open_utc                  as gate_open,
    location_and_status__gate_close_utc                 as gate_close,

    -- ---------- Tider för ankomster (fylls bara i för direction = 'arrivals') ----------
    arrival_time__scheduled_utc                         as arrival_scheduled,
    arrival_time__estimated_utc                         as arrival_estimated,
    arrival_time__actual_utc                            as arrival_actual,

    -- ---------- Tider för avgångar (fylls bara i för direction = 'departures') ----------
    departure_time__scheduled_utc                       as departure_scheduled,
    departure_time__estimated_utc                       as departure_estimated,
    departure_time__actual_utc                          as departure_actual,

    -- ---------- Bagage (för ankomster) ----------
    baggage__baggage_claim_unit                         as baggage_claim_unit,  -- vilket bagageband
    baggage__estimated_first_bag_utc                    as estimated_first_bag,
    baggage__first_bag_utc                              as first_bag,
    baggage__last_bag_utc                               as last_bag,

    -- ---------- Incheckning (för avgångar) ----------
    check_in__check_in_desk_from                        as check_in_desk_from,
    check_in__check_in_desk_to                          as check_in_desk_to,
    check_in__check_in_status                           as check_in_status,
    check_in__check_in_status_swedish                   as check_in_status_swedish,
    check_in__check_in_status_english                   as check_in_status_english,

    -- ---------- dlt:s egna kolumner ----------
    _dlt_id,                                                    -- unik id för raden
    _dlt_load_id                                                -- id för laddningen

-- source() pekar på tabellen som är definierad i models/src/sources.yaml
from {{ source('swedavia_raw', 'flights') }}
