-- ============================================================
-- Test: en rad per flight och hämtning
--
-- Kontrollerar att dubblettrensningen i int_flights_snapshots fungerar.
-- Samma flight får finnas flera gånger (en gång per hämtning),
-- men ALDRIG två gånger i samma hämtning.
--
-- Frågan letar efter flighter som finns mer än en gång i samma
-- hämtning. Hittas några misslyckas testet.
-- ============================================================

select
    flight_id,
    departure_date,
    airport_iata,
    direction,
    fetched_at,
    count(*) as antal_rader          -- hur många gånger flighten finns i hämtningen

from {{ ref('int_flights_snapshots') }}

group by flight_id, departure_date, airport_iata, direction, fetched_at

having count(*) > 1                   -- behåll bara de som finns mer än en gång = fel