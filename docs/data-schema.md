# Daten-Schema

## Haupttabelle: data/processed/eurojackpot_draws.csv

Spalten:

- draw_id
- draw_date (ISO: YYYY-MM-DD)
- year
- quarter
- month
- month_name
- iso_year
- iso_week
- day_of_week
- weekday_num
- main_1
- main_2
- main_3
- main_4
- main_5
- euro_1
- euro_2
- main_draw_order_1
- main_draw_order_2
- main_draw_order_3
- main_draw_order_4
- main_draw_order_5
- euro_draw_order_1
- euro_draw_order_2
- jackpot_eur
- jackpot_winners
- source_name
- source_url
- source_file
- source_checksum
- scraped_at_utc

## Regeln

- Hauptzahlen: genau 5, eindeutig, Bereich 1..50
- Eurozahlen: genau 2, eindeutig, Bereich 1..12
- main_1..main_5 und euro_1..euro_2 immer sortiert
- draw_id eindeutig
- draw_date eindeutig (Ausnahmen explizit dokumentieren)
- draw_order-Felder nur befuellen, wenn bekannt
- month_name und day_of_week sind bewusst englisch und locale-neutral (stabile Mappings)
- weekday_num folgt Python-Konvention: Monday=0 bis Sunday=6

## Long-Format: data/processed/draw_numbers_long.csv

Spalten:

- draw_id
- draw_date
- number_type (`main` oder `euro`)
- number
- position_sorted
- position_draw_order
- year
- month
- iso_week
- day_of_week
