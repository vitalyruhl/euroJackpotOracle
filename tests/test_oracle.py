import pandas as pd

from eurojackpotoracle.oracle import generate_suggestions


def _draws_df() -> pd.DataFrame:
    rows = []
    for idx in range(1, 16):
        rows.append(
            {
                "draw_id": f"EJ-2024{idx:04d}",
                "draw_date": f"2024-01-{idx:02d}",
                "year": 2024,
                "month": 1,
                "iso_week": 1 + (idx // 7),
                "day_of_week": "Friday",
                "main_1": (idx % 46) + 1,
                "main_2": (idx % 46) + 2,
                "main_3": (idx % 46) + 3,
                "main_4": (idx % 46) + 4,
                "main_5": (idx % 46) + 5,
                "euro_1": (idx % 11) + 1,
                "euro_2": ((idx + 3) % 11) + 1,
            }
        )
    return pd.DataFrame(rows)


def test_oracle_returns_valid_combinations() -> None:
    suggestions = generate_suggestions(_draws_df(), count=20, seed=7)
    assert len(suggestions) == 20

    for suggestion in suggestions:
        assert len(suggestion.main_numbers) == 5
        assert len(set(suggestion.main_numbers)) == 5
        assert all(1 <= n <= 50 for n in suggestion.main_numbers)

        assert len(suggestion.euro_numbers) == 2
        assert len(set(suggestion.euro_numbers)) == 2
        assert all(1 <= n <= 12 for n in suggestion.euro_numbers)


def test_oracle_seed_reproducible() -> None:
    draws = _draws_df()
    first = generate_suggestions(draws, count=5, seed=123)
    second = generate_suggestions(draws, count=5, seed=123)

    assert [(s.strategy, s.main_numbers, s.euro_numbers) for s in first] == [
        (s.strategy, s.main_numbers, s.euro_numbers) for s in second
    ]
