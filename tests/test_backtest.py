import pandas as pd

from eurojackpotoracle import backtest as backtest_module


class _FixedSuggestion:
    def __init__(self, strategy: str, main_numbers: list[int], euro_numbers: list[int]) -> None:
        self.strategy = strategy
        self.main_numbers = main_numbers
        self.euro_numbers = euro_numbers


def _draws_df() -> pd.DataFrame:
    rows = []
    for idx in range(1, 11):
        rows.append(
            {
                "draw_id": f"EJ-202401{idx:02d}",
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


def test_backtest_rounds_independent_from_suggestions_per_round(monkeypatch) -> None:
    draws_df = _draws_df()

    def _fake_generate_suggestions(_train_df: pd.DataFrame, count: int, seed: int):
        _ = seed
        return [
            _FixedSuggestion(strategy="uniform_random", main_numbers=[1, 2, 3, 4, 5], euro_numbers=[1, 2])
            for _ in range(count)
        ]

    monkeypatch.setattr(backtest_module, "generate_suggestions", _fake_generate_suggestions)

    result_3 = backtest_module.walk_forward_backtest(
        draws_df,
        min_train_size=5,
        suggestions_per_round=3,
        seed=7,
    )
    result_7 = backtest_module.walk_forward_backtest(
        draws_df,
        min_train_size=5,
        suggestions_per_round=7,
        seed=7,
    )

    expected_rounds = len(draws_df) - 5

    row_3 = result_3.loc[result_3["strategy"] == "uniform_random"].iloc[0]
    row_7 = result_7.loc[result_7["strategy"] == "uniform_random"].iloc[0]

    assert int(row_3["rounds"]) == expected_rounds
    assert int(row_7["rounds"]) == expected_rounds

    assert int(row_3["suggestions_evaluated"]) == expected_rounds * 3
    assert int(row_7["suggestions_evaluated"]) == expected_rounds * 7
