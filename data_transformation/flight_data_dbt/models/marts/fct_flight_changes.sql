-- ============================================================
-- MARTS: fct_flight_changes
--
-- Vad gör den här filen?
--   Jämför varje hämtning av en flight med hämtningen INNAN,
--   och sparar en rad för varje sak som har ändrats.
--
--   En rad = en förändring. Exempel:
--     SK1415 | ARN | gate | 'F32' -> 'F36' | syntes samma dag som flighten
--
--   Fälten som jämförs står i listan tracked_columns nedan.
--   Vill du följa ett nytt fält lägger du bara till det i listan.
--
-- Typer av förändringar (kolumnen change_type):
--   'tillagd'   = fältet var tomt förut och har nu fått ett värde (t.ex. gate har tilldelats)
--   'ändrad'    = fältet hade ett värde och har nu ett annat värde (t.ex. gatebyte)
--   'borttagen' = fältet hade ett värde och är nu tomt
-- ============================================================


-- ---------- Lista över fälten vi vill jämföra ----------
-- "set" nedan är Jinja, dbt:s mallspråk. Det skapar en lista som
-- används längre ner för att slippa skriva samma SQL sju gånger.
{% set tracked_columns = [
    'status',
    'gate',
    'aircraft_registration',
    'baggage_claim_unit',
    'check_in_desk_from',
    'check_in_desk_to',
    'estimated_time'
] %}


with snapshots as (

    -- Alla hämtningar av alla flighter (en rad per flight och hämtning)
    select
        flight_id,
        departure_date,
        airport_iata,
        direction,
        airline_name,
        fetched_at,
        fetch_number,
        scheduled_time,

        -- Fälten vi vill jämföra
        status,
        gate,
        aircraft_registration,
        baggage_claim_unit,
        check_in_desk_from,
        check_in_desk_to,

        -- Beräknad tid: ankomster och avgångar har den i olika kolumner,
        -- så vi slår ihop dem till en, precis som scheduled_time.
        case
            when direction = 'arrivals' then arrival_estimated
            else departure_estimated
        end as estimated_time

    from {{ ref('fct_flights') }}

),

long_format as (

    -- Gör om tabellen från "brett" till "långt" format:
    -- istället för en kolumn per fält får varje fält en egen rad.
    --
    --   Före:  flight | gate | status
    --          SK1415 | F32  | SCH
    --
    --   Efter: flight | field_name | value
    --          SK1415 | gate       | F32
    --          SK1415 | status     | SCH
    --
    -- Då kan alla fält jämföras med samma kod.
    -- Jinja-loopen nedan skriver en "select ... union all" per fält i listan.
    {% for column in tracked_columns %}
    select
        flight_id,
        departure_date,
        airport_iata,
        direction,
        airline_name,
        fetched_at,
        fetch_number,
        scheduled_time,
        '{{ column }}'                  as field_name,   -- namnet på fältet, t.ex. 'gate'
        cast({{ column }} as varchar)   as value         -- värdet som text, så att alla fält får samma typ
    from snapshots
    {% if not loop.last %} union all {% endif %}   -- "union all" mellan varje select, utom efter den sista
    {% endfor %}

),

with_previous as (

    -- lag() hämtar värdet från raden INNAN, alltså föregående hämtning
    -- av samma flight och samma fält.
    select
        *,
        lag(value) over flight_field as previous_value,
        lag(fetched_at) over flight_field as previous_fetched_at
    from long_format

    -- "window" ger ett namn åt partition/order-delen, så att den
    -- inte behöver skrivas två gånger ovanför.
    window flight_field as (
        partition by flight_id, departure_date, airport_iata, direction, field_name
        order by fetched_at
    )

)

select
    flight_id,
    departure_date,
    airport_iata,
    direction,
    airline_name,
    field_name,
    previous_value      as old_value,
    value               as new_value,

    -- Vilken sorts förändring det är (se förklaringen högst upp)
    case
        when previous_value is null then 'tillagd'
        when value is null          then 'borttagen'
        else 'ändrad'
    end as change_type,

    -- Datumet då förändringen syntes i hämtningen.
    -- Vi sparar bara datum, inte klockslag, eftersom vi bara hämtar
    -- två gånger per dag (kl 10 och 22). fetch_number visar vilken
    -- hämtning i ordningen det var, om man behöver skilja dem åt.
    cast(fetched_at as date) as seen_date,
    fetch_number,

    -- Hur många dagar före flightens datum förändringen syntes.
    --   1 = dagen innan, 0 = samma dag, -1 = dagen efter
    date_diff('day', cast(fetched_at as date), cast(scheduled_time as date)) as days_before_departure

from with_previous

-- Behåll bara rader där:
--   * det finns en hämtning innan (annars finns inget att jämföra med)
--   * värdet faktiskt har ändrats.
--     "is distinct from" fungerar som <> men räknar även tomt -> värde som en ändring.
where previous_fetched_at is not null
  and value is distinct from previous_value
