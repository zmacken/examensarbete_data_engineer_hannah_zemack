-- ============================================================
-- MARTS: fct_flight_summary
--
-- Vad gör den här filen?
--   Sammanfattar varje flight på EN rad:
--   hur många gånger vi såg den, slutläget, och hur många gånger
--   olika saker ändrades under tiden.
--
--   En rad = en flight (flight_id + datum + flygplats + riktning).
--   Bra för att jämföra flighter med varandra, t.ex.
--   "vilka flygbolag byter gate oftast?"
-- ============================================================

with flights as (

    select * from {{ ref('fct_flights') }}

),

changes as (

    select * from {{ ref('fct_flight_changes') }}

),

-- ---------- Del 1: fakta om varje flight ----------
flight_facts as (

    select
        flight_id,
        departure_date,
        airport_iata,
        direction,

        -- any_value = ta valfritt värde, de är ändå samma för hela flighten
        any_value(airline_name)                     as airline_name,

        count(*)                                    as number_of_fetches,     -- hur många gånger vi såg flighten
        min(fetched_at)                             as first_seen,            -- första hämtningen
        max(fetched_at)                             as last_seen,             -- senaste hämtningen

        -- max_by(x, fetched_at) = värdet på x vid den SENASTE hämtningen
        max_by(scheduled_time, fetched_at)          as scheduled_time,
        max_by(status, fetched_at)                  as final_status,
        max_by(delay_minutes, fetched_at)           as final_delay_minutes,
        max_by(is_cancelled, fetched_at)            as is_cancelled

    from flights
    group by flight_id, departure_date, airport_iata, direction

),

-- ---------- Del 2: räkna förändringar per flight ----------
change_counts as (

    select
        flight_id,
        departure_date,
        airport_iata,
        direction,

        -- count(*) filter (where ...) = räkna bara raderna som uppfyller villkoret.
        -- Vi räknar bara 'ändrad', alltså riktiga byten, inte när ett fält fylls i första gången.
        count(*) filter (where change_type = 'ändrad')                                              as total_changes,
        count(*) filter (where change_type = 'ändrad' and field_name = 'gate')                      as gate_changes,
        count(*) filter (where change_type = 'ändrad' and field_name = 'aircraft_registration')     as aircraft_changes,
        count(*) filter (where change_type = 'ändrad' and field_name = 'baggage_claim_unit')        as baggage_claim_changes,
        count(*) filter (where change_type = 'ändrad' and field_name = 'estimated_time')            as estimated_time_changes,
        count(*) filter (where change_type = 'ändrad'
                           and field_name in ('check_in_desk_from', 'check_in_desk_to'))           as check_in_desk_changes,

        -- När blev gaten känd? (antal dagar före flighten: 1 = dagen innan, 0 = samma dag)
        max(days_before_departure) filter (where change_type = 'tillagd' and field_name = 'gate')   as gate_known_days_before

    from changes
    group by flight_id, departure_date, airport_iata, direction

)

-- ---------- Slå ihop del 1 och del 2 ----------
select
    f.*,

    -- coalesce(x, 0): flighter utan förändringar finns inte i change_counts
    -- och får då tomt (null). coalesce gör om det till 0.
    coalesce(c.total_changes, 0)            as total_changes,
    coalesce(c.gate_changes, 0)             as gate_changes,
    coalesce(c.aircraft_changes, 0)         as aircraft_changes,
    coalesce(c.baggage_claim_changes, 0)    as baggage_claim_changes,
    coalesce(c.estimated_time_changes, 0)   as estimated_time_changes,
    coalesce(c.check_in_desk_changes, 0)    as check_in_desk_changes,
    c.gate_known_days_before,

    -- Enkla ja/nej-kolumner för att lätt kunna filtrera
    coalesce(c.gate_changes, 0) > 0         as had_gate_change,
    coalesce(c.aircraft_changes, 0) > 0     as had_aircraft_change

-- left join = behåll ALLA flighter, även de utan förändringar
from flight_facts f
left join change_counts c
    on  f.flight_id      = c.flight_id
    and f.departure_date = c.departure_date
    and f.airport_iata   = c.airport_iata
    and f.direction      = c.direction
