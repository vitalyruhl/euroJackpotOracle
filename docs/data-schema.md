# Data Schema

## Main Table: data/processed/eurojackpot_draws.csv

Columns:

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

## Rules

- Main numbers: exactly 5, unique, range 1..50
- Euro numbers: exactly 2, unique, range 1..12
- main_1..main_5 and euro_1..euro_2 are always sorted
- draw_id must be unique
- draw_date must be unique (document exceptions explicitly)
- Fill draw_order fields only when known
- month_name and day_of_week are intentionally English and locale-neutral (stable mappings)
- weekday_num follows Python convention: Monday=0 to Sunday=6

## Long Format: data/processed/draw_numbers_long.csv

Columns:

- draw_id
- draw_date
- number_type (`main` or `euro`)
- number
- position_sorted
- position_draw_order
- year
- month
- iso_week
- day_of_week
