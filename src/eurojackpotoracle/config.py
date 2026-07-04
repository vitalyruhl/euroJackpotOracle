from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
REPORTS_DIR = ROOT_DIR / "reports"

DRAWS_CSV_PATH = PROCESSED_DIR / "eurojackpot_draws.csv"
DRAW_NUMBERS_LONG_PATH = PROCESSED_DIR / "draw_numbers_long.csv"
DEFAULT_REAL_DRAWS_CSV_PATH = RAW_DIR / "westlotto_eurojackpot_2022_current_import_ready.csv"

EXPECTED_DRAW_COLUMNS = [
    "draw_id",
    "draw_date",
    "year",
    "quarter",
    "month",
    "month_name",
    "iso_year",
    "iso_week",
    "day_of_week",
    "weekday_num",
    "main_1",
    "main_2",
    "main_3",
    "main_4",
    "main_5",
    "euro_1",
    "euro_2",
    "main_draw_order_1",
    "main_draw_order_2",
    "main_draw_order_3",
    "main_draw_order_4",
    "main_draw_order_5",
    "euro_draw_order_1",
    "euro_draw_order_2",
    "jackpot_eur",
    "jackpot_winners",
    "source_name",
    "source_url",
    "source_file",
    "source_checksum",
    "scraped_at_utc",
]


@dataclass(frozen=True)
class OracleWeights:
    frequency_weight: float = 0.45
    recency_weight: float = 0.30
    pair_collision_penalty: float = 0.15
    sum_range_bonus: float = 0.05
    parity_bonus: float = 0.05


ORACLE_WEIGHTS = OracleWeights()
DEFAULT_RANDOM_SEED = 42
