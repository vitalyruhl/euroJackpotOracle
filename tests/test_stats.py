import pandas as pd

from eurojackpotoracle.stats import compute_all_statistics


def _draws_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "draw_id": "EJ-20240105",
                "draw_date": "2024-01-05",
                "year": 2024,
                "month": 1,
                "iso_week": 1,
                "day_of_week": "Friday",
                "main_1": 1,
                "main_2": 2,
                "main_3": 3,
                "main_4": 4,
                "main_5": 5,
                "euro_1": 1,
                "euro_2": 2,
            },
            {
                "draw_id": "EJ-20240112",
                "draw_date": "2024-01-12",
                "year": 2024,
                "month": 1,
                "iso_week": 2,
                "day_of_week": "Friday",
                "main_1": 1,
                "main_2": 6,
                "main_3": 7,
                "main_4": 8,
                "main_5": 9,
                "euro_1": 1,
                "euro_2": 3,
            },
        ]
    )


def test_main_frequency_counts() -> None:
    stats_bundle = compute_all_statistics(_draws_df())
    freq_main = stats_bundle["frequency_main"].set_index("number")
    assert freq_main.loc[1, "count"] == 2
    assert freq_main.loc[2, "count"] == 1


def test_euro_frequency_counts() -> None:
    stats_bundle = compute_all_statistics(_draws_df())
    freq_euro = stats_bundle["frequency_euro"].set_index("number")
    assert freq_euro.loc[1, "count"] == 2
    assert freq_euro.loc[2, "count"] == 1
    assert freq_euro.loc[3, "count"] == 1
