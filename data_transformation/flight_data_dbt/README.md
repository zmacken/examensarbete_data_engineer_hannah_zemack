# flight_data_dbt

dbt-projektet som omvandlar rådatat från Swedavias API till en färdig tabell för analys.

## Flödet

```
raw.flights  (rådata från dlt)
   │
   ▼
staging/stg_flights              – kortare kolumnnamn
   │
   ▼
intermediate/int_flights_snapshots – behåller alla hämtningar, numrerar dem
   │
   ▼
marts/fct_flights                 – färdig tabell med försening i minuter
```

## Mappar

- `models/src/sources.yaml` – talar om för dbt var rådatat finns
- `models/staging/` – steg 1
- `models/intermediate/` – steg 2
- `models/marts/` – steg 3
- `seeds/` – CSV-filer som laddas in med `dbt seed`
- `macros/` – hjälpfunktioner

## Kommandon (kör i den här mappen)

- `dbt seed` – laddar in CSV-filerna
- `dbt run` – bygger alla modeller
- `dbt test` – kör testerna
- `dbt build` – gör allt ovan i rätt ordning
