-- ============================================================
-- Test: exakt en "senaste" rad per flight
--
-- Kolumnen is_latest ska vara true på EXAKT en rad per flight.
-- Om en flight har noll eller flera "senaste" rader blir
-- filtret "where is_latest" fel i analyser.
-- ============================================================

select
    flight_id,
    departure_date,
    airport_iata,
    direction,
    count(*) as antal_senaste        -- hur många rader som är markerade som senaste

from {{ ref('int_flights_snapshots') }}

where is_latest                       -- titta bara på rader markerade som senaste

group by flight_id, departure_date, airport_iata, direction

having count(*) <> 1                  -- <> betyder "inte lika med", så allt utom 1 är fel