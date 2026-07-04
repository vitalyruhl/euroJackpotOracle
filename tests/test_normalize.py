import pandas as pd
import pytest

from eurojackpotoracle.data_sources import SourceMeta
from eurojackpotoracle.normalize import normalize_draws


def _meta() -> SourceMeta:
    return SourceMeta(
        source_name="test",
        source_url="local://test",
        source_file="test.csv",
        source_checksum="abc",
        scraped_at_utc="2026-01-01T00:00:00+00:00",
    )


def test_normalize_sorts_numbers() -> None:
    raw = pd.DataFrame(
        [
            {
                "draw_date": "2024-01-05",
                "main_1": 44,
                "main_2": 3,
                "main_3": 11,
                "main_4": 24,
                "main_5": 36,
                "euro_1": 10,
                "euro_2": 4,
            }
        ]
    )
    normalized = normalize_draws(raw, _meta())
    assert normalized.loc[0, "main_1"] == 3
    assert normalized.loc[0, "main_5"] == 44
    assert normalized.loc[0, "euro_1"] == 4
    assert normalized.loc[0, "euro_2"] == 10


def test_normalize_date_fields_are_locale_neutral() -> None:
    raw = pd.DataFrame(
        [
            {
                "draw_date": "2024-01-05",
                "main_1": 1,
                "main_2": 2,
                "main_3": 3,
                "main_4": 4,
                "main_5": 5,
                "euro_1": 1,
                "euro_2": 2,
            }
        ]
    )

    normalized = normalize_draws(raw, _meta())

    assert normalized.loc[0, "year"] == 2024
    assert normalized.loc[0, "month"] == 1
    assert normalized.loc[0, "month_name"] == "January"
    assert normalized.loc[0, "day_of_week"] == "Friday"
    assert normalized.loc[0, "weekday_num"] == 4


def test_normalize_rejects_duplicate_draw_date() -> None:
    raw = pd.DataFrame(
        [
            {
                "draw_date": "2024-01-05",
                "main_1": 1,
                "main_2": 2,
                "main_3": 3,
                "main_4": 4,
                "main_5": 5,
                "euro_1": 1,
                "euro_2": 2,
            },
            {
                "draw_date": "2024-01-05",
                "main_1": 6,
                "main_2": 7,
                "main_3": 8,
                "main_4": 9,
                "main_5": 10,
                "euro_1": 3,
                "euro_2": 4,
            },
        ]
    )
    with pytest.raises(ValueError):
        normalize_draws(raw, _meta())
