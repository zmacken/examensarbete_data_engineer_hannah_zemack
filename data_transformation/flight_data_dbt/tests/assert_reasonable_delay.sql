-- ============================================================
-- Test: rimlig försening
--
-- Flaggar flighter där förseningen ser orimlig ut:
--   * mer än 24 timmar försenad, eller
--   * mer än 2 timmar FÖR TIDIG (negativ försening)
-- Sådant beror oftast på fel i datan, inte på riktiga förseningar.
--
-- Bara en varning, så att man kan titta på raderna själv och
-- bestämma om de ska filtreras bort i analysen.
-- ============================================================

{{ config(severity = 'warn') }}

select
    flight_id,
    airport_iata,
    fetched_at,
    scheduled_time,
    actual_time,
    delay_minutes

from {{ ref('fct_flights') }}

where delay_minutes > 24 * 60         -- mer än 24 timmar sen (24 * 60 minuter)
   or delay_minutes < -2 * 60         -- mer än 2 timmar tidig