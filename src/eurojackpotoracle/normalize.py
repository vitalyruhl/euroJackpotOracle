from __future__ import annotations

from datetime import date

import pandas as pd

from eurojackpotoracle import config
from eurojackpotoracle.data_sources import SourceMeta
from eurojackpotoracle.models import DrawRecord


MONTH_NAMES = {
    1: "January",
    2: "February",
    3: "March",
    4: "April",
    5: "May",
    6: "June",
    7: "July",
    8: "August",
    9: "September",
    10: "October",
    11: "November",
    12: "December",
}

WEEKDAY_NAMES = {
    0: "Monday",
    1: "Tuesday",
    2: "Wednesday",
    3: "Thursday",
    4: "Friday",
    5: "Saturday",
    6: "Sunday",
}


def _row_to_draw_record(row: pd.Series) -> DrawRecord:
    main_numbers = [int(row[f"main_{i}"]) for i in range(1, 6)]
    euro_numbers = [int(row[f"euro_{i}"]) for i in range(1, 3)]

    main_draw_order = None
    if all(col in row.index for col in [f"main_draw_order_{i}" for i in range(1, 6)]):
        values = [row.get(f"main_draw_order_{i}") for i in range(1, 6)]
        if pd.notna(values).all():
            main_draw_order = [int(v) for v in values]

    euro_draw_order = None
    if all(col in row.index for col in ["euro_draw_order_1", "euro_draw_order_2"]):
        values = [row.get("euro_draw_order_1"), row.get("euro_draw_order_2")]
        if pd.notna(values).all():
            euro_draw_order = [int(v) for v in values]

    jackpot_eur = row.get("jackpot_eur")
    jackpot_winners = row.get("jackpot_winners")

    return DrawRecord(
        draw_date=pd.to_datetime(row["draw_date"]).date(),
        main_numbers=main_numbers,
        euro_numbers=euro_numbers,
        main_draw_order=main_draw_order,
        euro_draw_order=euro_draw_order,
        jackpot_eur=float(jackpot_eur) if pd.notna(jackpot_eur) else None,
        jackpot_winners=int(jackpot_winners) if pd.notna(jackpot_winners) else None,
    )


def _derive_date_fields(draw_date: date) -> dict[str, int | str]:
    iso = draw_date.isocalendar()
    weekday_num = draw_date.weekday()
    return {
        "year": draw_date.year,
        "quarter": (draw_date.month - 1) // 3 + 1,
        "month": draw_date.month,
        "month_name": MONTH_NAMES[draw_date.month],
        "iso_year": iso.year,
        "iso_week": iso.week,
        "day_of_week": WEEKDAY_NAMES[weekday_num],
        "weekday_num": weekday_num,
    }


def normalize_draws(raw_df: pd.DataFrame, source_meta: SourceMeta) -> pd.DataFrame:
    """Validate and convert incoming raw draws into canonical table schema."""
    required = ["draw_date", *[f"main_{i}" for i in range(1, 6)], *[f"euro_{i}" for i in range(1, 3)]]
    missing = [col for col in required if col not in raw_df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    rows: list[dict[str, object]] = []
    for _, row in raw_df.iterrows():
        draw = _row_to_draw_record(row)
        date_fields = _derive_date_fields(draw.draw_date)
        draw_id = f"EJ-{draw.draw_date.strftime('%Y%m%d')}"

        main_sorted = draw.main_numbers
        euro_sorted = draw.euro_numbers
        main_order = draw.main_draw_order or [None] * 5
        euro_order = draw.euro_draw_order or [None] * 2

        rows.append(
            {
                "draw_id": draw_id,
                "draw_date": draw.draw_date.isoformat(),
                **date_fields,
                "main_1": main_sorted[0],
                "main_2": main_sorted[1],
                "main_3": main_sorted[2],
                "main_4": main_sorted[3],
                "main_5": main_sorted[4],
                "euro_1": euro_sorted[0],
                "euro_2": euro_sorted[1],
                "main_draw_order_1": main_order[0],
                "main_draw_order_2": main_order[1],
                "main_draw_order_3": main_order[2],
                "main_draw_order_4": main_order[3],
                "main_draw_order_5": main_order[4],
                "euro_draw_order_1": euro_order[0],
                "euro_draw_order_2": euro_order[1],
                "jackpot_eur": draw.jackpot_eur,
                "jackpot_winners": draw.jackpot_winners,
                "source_name": source_meta.source_name,
                "source_url": source_meta.source_url,
                "source_file": source_meta.source_file,
                "source_checksum": source_meta.source_checksum,
                "scraped_at_utc": source_meta.scraped_at_utc,
            }
        )

    normalized = pd.DataFrame(rows)

    if normalized["draw_id"].duplicated().any():
        duplicates = normalized.loc[normalized["draw_id"].duplicated(), "draw_id"].tolist()
        raise ValueError(f"Duplicate draw_id values: {duplicates}")

    if normalized["draw_date"].duplicated().any():
        duplicates = normalized.loc[normalized["draw_date"].duplicated(), "draw_date"].tolist()
        raise ValueError(f"Duplicate draw_date values: {duplicates}")

    for column in config.EXPECTED_DRAW_COLUMNS:
        if column not in normalized.columns:
            normalized[column] = None

    normalized = normalized[config.EXPECTED_DRAW_COLUMNS].sort_values("draw_date").reset_index(drop=True)
    return normalized


def to_long_format(draws_df: pd.DataFrame) -> pd.DataFrame:
    """Expand draw rows to one row per number occurrence."""
    records: list[dict[str, object]] = []
    for _, row in draws_df.iterrows():
        draw_id = row["draw_id"]
        draw_date = row["draw_date"]

        for pos in range(1, 6):
            records.append(
                {
                    "draw_id": draw_id,
                    "draw_date": draw_date,
                    "number_type": "main",
                    "number": int(row[f"main_{pos}"]),
                    "position_sorted": pos,
                    "position_draw_order": row.get(f"main_draw_order_{pos}"),
                    "year": int(row["year"]),
                    "month": int(row["month"]),
                    "iso_week": int(row["iso_week"]),
                    "day_of_week": row["day_of_week"],
                }
            )

        for pos in range(1, 3):
            records.append(
                {
                    "draw_id": draw_id,
                    "draw_date": draw_date,
                    "number_type": "euro",
                    "number": int(row[f"euro_{pos}"]),
                    "position_sorted": pos,
                    "position_draw_order": row.get(f"euro_draw_order_{pos}"),
                    "year": int(row["year"]),
                    "month": int(row["month"]),
                    "iso_week": int(row["iso_week"]),
                    "day_of_week": row["day_of_week"],
                }
            )

    return pd.DataFrame(records)
