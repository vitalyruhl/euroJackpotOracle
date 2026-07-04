from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import chisquare

from eurojackpotoracle.features import (
    cross_main_euro_frequencies,
    draw_level_patterns,
    frequency_by_time,
    last_seen_and_gaps,
    pair_frequencies,
    rolling_frequency,
)


def _frequency_table(draws_df: pd.DataFrame, number_type: str) -> pd.DataFrame:
    if number_type == "main":
        cols = [f"main_{i}" for i in range(1, 6)]
        support = np.arange(1, 51)
    elif number_type == "euro":
        cols = [f"euro_{i}" for i in range(1, 3)]
        support = np.arange(1, 13)
    else:
        raise ValueError(f"Unsupported number_type: {number_type}")

    values = draws_df[cols].to_numpy().ravel().astype(int)
    counts = pd.Series(values).value_counts().reindex(support, fill_value=0).sort_index()
    expected = len(values) / len(support)

    table = pd.DataFrame(
        {
            "number_type": number_type,
            "number": support,
            "count": counts.values,
            "relative_frequency": counts.values / len(values),
            "expected_count": expected,
            "deviation": counts.values - expected,
        }
    )

    table["mean_count"] = table["count"].mean()
    table["median_count"] = table["count"].median()
    std = float(table["count"].std(ddof=0))
    table["std_count"] = std
    table["z_score"] = (table["count"] - table["mean_count"]) / (std if std != 0 else 1.0)

    chi2, p_value = chisquare(counts.values)
    table["chi_square"] = float(chi2)
    table["chi_square_p_value"] = float(p_value)

    return table


def compute_all_statistics(draws_df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Compute the full stats bundle used by CLI/reporting/oracle."""
    stats: dict[str, pd.DataFrame] = {}
    stats["frequency_main"] = _frequency_table(draws_df, "main")
    stats["frequency_euro"] = _frequency_table(draws_df, "euro")

    stats["frequency_by_year"] = frequency_by_time(draws_df, "main", "year")
    stats["frequency_by_month"] = frequency_by_time(draws_df, "main", "month")
    stats["frequency_by_weekday"] = frequency_by_time(draws_df, "main", "day_of_week")
    stats["frequency_by_iso_week"] = frequency_by_time(draws_df, "main", "iso_week")

    stats["rolling_frequency_main"] = rolling_frequency(draws_df, "main", [10, 20, 50, 100])
    stats["rolling_frequency_euro"] = rolling_frequency(draws_df, "euro", [10, 20, 50, 100])

    stats["last_seen_main"] = last_seen_and_gaps(draws_df, "main")
    stats["last_seen_euro"] = last_seen_and_gaps(draws_df, "euro")

    stats["pair_frequencies_main"] = pair_frequencies(draws_df, "main")
    stats["pair_frequencies_euro"] = pair_frequencies(draws_df, "euro")
    stats["cross_main_euro"] = cross_main_euro_frequencies(draws_df)

    stats["draw_level_patterns"] = draw_level_patterns(draws_df)
    return stats
