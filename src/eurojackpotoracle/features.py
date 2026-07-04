from __future__ import annotations

from collections import Counter
from itertools import combinations

import numpy as np
import pandas as pd


def _cols_for_type(number_type: str) -> list[str]:
    if number_type == "main":
        return [f"main_{i}" for i in range(1, 6)]
    if number_type == "euro":
        return [f"euro_{i}" for i in range(1, 3)]
    raise ValueError(f"Unsupported number_type: {number_type}")


def frequency_by_time(draws_df: pd.DataFrame, number_type: str, time_col: str) -> pd.DataFrame:
    cols = _cols_for_type(number_type)
    melted = draws_df[[time_col, *cols]].melt(id_vars=[time_col], value_name="number")
    return (
        melted.groupby([time_col, "number"]).size().reset_index(name="count").sort_values([time_col, "number"])
    )


def rolling_frequency(draws_df: pd.DataFrame, number_type: str, windows: list[int]) -> pd.DataFrame:
    cols = _cols_for_type(number_type)
    max_number = 50 if number_type == "main" else 12
    sorted_draws = draws_df.sort_values("draw_date").reset_index(drop=True)

    rows: list[dict[str, int]] = []
    for idx, row in sorted_draws.iterrows():
        for window in windows:
            start = max(0, idx + 1 - window)
            chunk = sorted_draws.iloc[start : idx + 1]
            numbers = chunk[cols].to_numpy().ravel().astype(int)
            counts = Counter(numbers)
            for number in range(1, max_number + 1):
                rows.append(
                    {
                        "draw_date": row["draw_date"],
                        "window": window,
                        "number_type": number_type,
                        "number": number,
                        "count": int(counts.get(number, 0)),
                    }
                )
    return pd.DataFrame(rows)


def last_seen_and_gaps(draws_df: pd.DataFrame, number_type: str) -> pd.DataFrame:
    cols = _cols_for_type(number_type)
    max_number = 50 if number_type == "main" else 12

    sorted_draws = draws_df.sort_values("draw_date").reset_index(drop=True)
    sorted_draws["draw_index"] = np.arange(len(sorted_draws))

    rows: list[dict[str, float | int | str]] = []
    for number in range(1, max_number + 1):
        seen_indices: list[int] = []
        seen_dates: list[str] = []
        for _, row in sorted_draws.iterrows():
            if number in row[cols].tolist():
                seen_indices.append(int(row["draw_index"]))
                seen_dates.append(row["draw_date"])

        if not seen_indices:
            rows.append(
                {
                    "number_type": number_type,
                    "number": number,
                    "last_seen_draw_date": None,
                    "draws_since_last_seen": None,
                    "avg_gap": None,
                    "median_gap": None,
                }
            )
            continue

        gaps = np.diff(seen_indices)
        rows.append(
            {
                "number_type": number_type,
                "number": number,
                "last_seen_draw_date": seen_dates[-1],
                "draws_since_last_seen": int(len(sorted_draws) - 1 - seen_indices[-1]),
                "avg_gap": float(np.mean(gaps)) if len(gaps) else None,
                "median_gap": float(np.median(gaps)) if len(gaps) else None,
            }
        )

    return pd.DataFrame(rows)


def pair_frequencies(draws_df: pd.DataFrame, number_type: str) -> pd.DataFrame:
    cols = _cols_for_type(number_type)
    counter: Counter[tuple[int, int]] = Counter()

    for _, row in draws_df.iterrows():
        numbers = sorted(int(row[col]) for col in cols)
        for pair in combinations(numbers, 2):
            counter[pair] += 1

    rows = [
        {"number_type": number_type, "n1": pair[0], "n2": pair[1], "count": count}
        for pair, count in counter.items()
    ]
    return pd.DataFrame(rows).sort_values("count", ascending=False).reset_index(drop=True)


def cross_main_euro_frequencies(draws_df: pd.DataFrame) -> pd.DataFrame:
    counter: Counter[tuple[int, int]] = Counter()
    for _, row in draws_df.iterrows():
        mains = [int(row[f"main_{i}"]) for i in range(1, 6)]
        euros = [int(row[f"euro_{i}"]) for i in range(1, 3)]
        for m in mains:
            for e in euros:
                counter[(m, e)] += 1

    rows = [{"main_number": m, "euro_number": e, "count": c} for (m, e), c in counter.items()]
    return pd.DataFrame(rows).sort_values("count", ascending=False).reset_index(drop=True)


def draw_level_patterns(draws_df: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, int | float | str]] = []
    for _, row in draws_df.iterrows():
        mains = sorted(int(row[f"main_{i}"]) for i in range(1, 6))
        odd_count = sum(n % 2 for n in mains)
        low_count = sum(1 for n in mains if n <= 25)
        decades = [
            sum(1 for n in mains if 1 <= n <= 10),
            sum(1 for n in mains if 11 <= n <= 20),
            sum(1 for n in mains if 21 <= n <= 30),
            sum(1 for n in mains if 31 <= n <= 40),
            sum(1 for n in mains if 41 <= n <= 50),
        ]
        gaps = [mains[i + 1] - mains[i] for i in range(4)]
        consecutive_pairs = sum(1 for gap in gaps if gap == 1)

        rows.append(
            {
                "draw_id": row["draw_id"],
                "draw_date": row["draw_date"],
                "main_sum": sum(mains),
                "odd_count": odd_count,
                "even_count": 5 - odd_count,
                "low_count": low_count,
                "high_count": 5 - low_count,
                "decade_1_10": decades[0],
                "decade_11_20": decades[1],
                "decade_21_30": decades[2],
                "decade_31_40": decades[3],
                "decade_41_50": decades[4],
                "gap_1": gaps[0],
                "gap_2": gaps[1],
                "gap_3": gaps[2],
                "gap_4": gaps[3],
                "consecutive_pairs": consecutive_pairs,
            }
        )
    return pd.DataFrame(rows)
