-- ============================================================
-- Test: sista väskan kommer efter första väskan
--
-- En rimlighetskontroll av bagagedatan från API:et.
-- Det kan inte stämma att sista väskan kom ut före den första.
--
-- severity = 'warn': felet ligger i API-datan och inte i vår kod,
-- så vi vill få veta det men inte stoppa körningen.
-- ============================================================

{{ config(severity = 'warn') }}

select
    flight_id,
    airport_iata,
    fetched_at,
    first_bag,
    last_bag

from {{ ref('fct_flights') }}

where last_bag < first_bag            -- sista väskan FÖRE första = orimligt