from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from eurojackpotoracle import config
from eurojackpotoracle.oracle import generate_suggestions


@dataclass
class BacktestResult:
    strategy: str
    rounds: int
    suggestions_evaluated: int
    avg_main_hits: float
    avg_euro_hits: float


def _hits(suggestion_main: list[int], suggestion_euro: list[int], actual_row: pd.Series) -> tuple[int, int]:
    actual_main = {int(actual_row[f"main_{i}"]) for i in range(1, 6)}
    actual_euro = {int(actual_row[f"euro_{i}"]) for i in range(1, 3)}
    main_hits = len(actual_main.intersection(suggestion_main))
    euro_hits = len(actual_euro.intersection(suggestion_euro))
    return main_hits, euro_hits


def walk_forward_backtest(
    draws_df: pd.DataFrame,
    min_train_size: int = 5,
    suggestions_per_round: int = 10,
    seed: int = config.DEFAULT_RANDOM_SEED,
) -> pd.DataFrame:
    """Simple walk-forward backtest for learning purposes only."""
    draws = draws_df.sort_values("draw_date").reset_index(drop=True)
    strategies = [
        "uniform_random",
        "frequency_weighted",
        "inverse_frequency_weighted",
        "recency_weighted",
        "hybrid_score",
    ]

    rows: list[dict[str, float | int | str]] = []
    for split_idx in range(min_train_size, len(draws)):
        train = draws.iloc[:split_idx].copy()
        actual_next = draws.iloc[split_idx]

        suggestions = generate_suggestions(
            train,
            count=suggestions_per_round,
            seed=seed + split_idx,
        )

        for suggestion in suggestions:
            main_hits, euro_hits = _hits(suggestion.main_numbers, suggestion.euro_numbers, actual_next)
            rows.append(
                {
                    "train_until": train.iloc[-1]["draw_date"],
                    "target_draw_date": actual_next["draw_date"],
                    "strategy": suggestion.strategy,
                    "main_hits": main_hits,
                    "euro_hits": euro_hits,
                }
            )

    detail = pd.DataFrame(rows)
    if detail.empty:
        return pd.DataFrame(
            [
                {
                    "strategy": s,
                    "rounds": 0,
                    "suggestions_evaluated": 0,
                    "avg_main_hits": 0.0,
                    "avg_euro_hits": 0.0,
                }
                for s in strategies
            ]
        )

    summary = (
        detail.groupby("strategy")
        .agg(
            rounds=("target_draw_date", "nunique"),
            suggestions_evaluated=("strategy", "size"),
            avg_main_hits=("main_hits", "mean"),
            avg_euro_hits=("euro_hits", "mean"),
        )
        .reset_index()
        .sort_values("avg_main_hits", ascending=False)
    )
    return summary
