from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Literal

import numpy as np
import pandas as pd

from eurojackpotoracle import config
from eurojackpotoracle.models import OracleSuggestion
from eurojackpotoracle.stats import compute_all_statistics

OracleStrategyName = Literal[
    "uniform_random",
    "frequency_weighted",
    "inverse_frequency_weighted",
    "recency_weighted",
    "hybrid_score",
    "max_win_chance",
]
SingleTicketStrategyName = Literal[
    "uniform_random",
    "frequency_weighted",
    "inverse_frequency_weighted",
    "recency_weighted",
    "hybrid_score",
    "max_win_chance",
    "all",
]


def _normalize_weights(weights: np.ndarray) -> np.ndarray:
    clipped = np.clip(weights, 1e-9, None)
    return clipped / clipped.sum()


def _sample_unique(rng: np.random.Generator, population: np.ndarray, k: int, weights: np.ndarray | None = None) -> list[int]:
    if weights is None:
        chosen = rng.choice(population, size=k, replace=False)
    else:
        probs = _normalize_weights(weights)
        chosen = rng.choice(population, size=k, replace=False, p=probs)
    return sorted(int(x) for x in chosen)


def _strategy_functions(engine: "OracleEngine") -> dict[OracleStrategyName, Callable[[], OracleSuggestion]]:
    return {
        "uniform_random": engine.suggest_uniform_random,
        "frequency_weighted": engine.suggest_frequency_weighted,
        "inverse_frequency_weighted": engine.suggest_inverse_frequency_weighted,
        "recency_weighted": engine.suggest_recency_weighted,
        "hybrid_score": engine.suggest_hybrid_score,
        "max_win_chance": engine.suggest_max_win_chance,
    }


@dataclass
class OracleEngine:
    draws_df: pd.DataFrame
    seed: int = config.DEFAULT_RANDOM_SEED

    def __post_init__(self) -> None:
        self.rng = np.random.default_rng(self.seed)
        self.stats = compute_all_statistics(self.draws_df)
        self.main_population = np.arange(1, 51)
        self.euro_population = np.arange(1, 13)

        self.main_freq = self.stats["frequency_main"].set_index("number")["count"].reindex(self.main_population, fill_value=0)
        self.euro_freq = self.stats["frequency_euro"].set_index("number")["count"].reindex(self.euro_population, fill_value=0)

        self.main_last = self.stats["last_seen_main"].set_index("number")["draws_since_last_seen"].reindex(
            self.main_population
        )
        self.euro_last = self.stats["last_seen_euro"].set_index("number")["draws_since_last_seen"].reindex(
            self.euro_population
        )

        patterns = self.stats["draw_level_patterns"]
        self.sum_q1 = float(patterns["main_sum"].quantile(0.25)) if not patterns.empty else 100.0
        self.sum_q3 = float(patterns["main_sum"].quantile(0.75)) if not patterns.empty else 160.0

    def _score_combo(self, mains: list[int], euros: list[int]) -> tuple[float, str]:
        freq_term = float(self.main_freq.loc[mains].mean() + self.euro_freq.loc[euros].mean())

        recency_series = self.main_last.fillna(self.main_last.max() if self.main_last.notna().any() else 0)
        recency_euro_series = self.euro_last.fillna(self.euro_last.max() if self.euro_last.notna().any() else 0)
        rec_term = float(recency_series.loc[mains].mean() + recency_euro_series.loc[euros].mean())

        pair_df = self.stats["pair_frequencies_main"]
        pair_penalty = 0.0
        if not pair_df.empty:
            pair_lookup = {(int(r.n1), int(r.n2)): int(r.count) for r in pair_df.itertuples()}
            for i in range(len(mains)):
                for j in range(i + 1, len(mains)):
                    pair_penalty += pair_lookup.get((mains[i], mains[j]), 0)

        main_sum = sum(mains)
        sum_bonus = 1.0 if self.sum_q1 <= main_sum <= self.sum_q3 else 0.0

        odd_count = sum(n % 2 for n in mains)
        parity_bonus = 1.0 if odd_count in (2, 3) else 0.0

        w = config.ORACLE_WEIGHTS
        score = (
            w.frequency_weight * freq_term
            + w.recency_weight * rec_term
            - w.pair_collision_penalty * pair_penalty
            + w.sum_range_bonus * sum_bonus
            + w.parity_bonus * parity_bonus
        )

        explanation = (
            f"freq={freq_term:.2f}, recency={rec_term:.2f}, pair_penalty={pair_penalty:.2f}, "
            f"sum_in_iqr={bool(sum_bonus)}, balanced_parity={bool(parity_bonus)}"
        )
        return score, explanation

    def _max_win_penalties(self, mains: list[int], euros: list[int]) -> tuple[float, float, float]:
        main_low_count = sum(number <= 31 for number in mains)
        euro_low_count = sum(number <= 6 for number in euros)

        main_max = float(self.main_freq.max()) if float(self.main_freq.max()) > 0 else 1.0
        euro_max = float(self.euro_freq.max()) if float(self.euro_freq.max()) > 0 else 1.0
        freq_main_norm = float(self.main_freq.loc[mains].mean()) / main_max
        freq_euro_norm = float(self.euro_freq.loc[euros].mean()) / euro_max

        popularity_penalty = 1.20 * freq_main_norm + 0.60 * freq_euro_norm + 0.50 * (main_low_count / 5.0)

        sorted_mains = sorted(mains)
        gaps = [sorted_mains[idx + 1] - sorted_mains[idx] for idx in range(len(sorted_mains) - 1)]
        consecutive_pairs = sum(gap == 1 for gap in gaps)
        repeated_gap_pattern = len(set(gaps)) <= 2
        tail_counts = pd.Series([number % 10 for number in sorted_mains]).value_counts()
        same_tail_penalty = max(int(tail_counts.max()) - 1, 0) if not tail_counts.empty else 0

        pattern_penalty = 0.70 * consecutive_pairs + 0.80 * float(repeated_gap_pattern) + 0.20 * same_tail_penalty

        birthday_penalty = 1.50 * (main_low_count / 5.0) + 0.30 * (euro_low_count / 2.0)
        return popularity_penalty, pattern_penalty, birthday_penalty

    def suggest_uniform_random(self) -> OracleSuggestion:
        mains = _sample_unique(self.rng, self.main_population, 5)
        euros = _sample_unique(self.rng, self.euro_population, 2)
        score, explanation = self._score_combo(mains, euros)
        return OracleSuggestion(
            strategy="uniform_random",
            main_numbers=mains,
            euro_numbers=euros,
            score=score,
            explanation=f"Uniform random baseline; {explanation}",
        )

    def suggest_frequency_weighted(self) -> OracleSuggestion:
        main_weights = self.main_freq.values.astype(float) + 1.0
        euro_weights = self.euro_freq.values.astype(float) + 1.0
        mains = _sample_unique(self.rng, self.main_population, 5, main_weights)
        euros = _sample_unique(self.rng, self.euro_population, 2, euro_weights)
        score, explanation = self._score_combo(mains, euros)
        return OracleSuggestion(
            strategy="frequency_weighted",
            main_numbers=mains,
            euro_numbers=euros,
            score=score,
            explanation=f"Favors historically frequent numbers with smoothing; {explanation}",
        )

    def suggest_inverse_frequency_weighted(self) -> OracleSuggestion:
        main_weights = (self.main_freq.max() - self.main_freq.values.astype(float)) + 1.0
        euro_weights = (self.euro_freq.max() - self.euro_freq.values.astype(float)) + 1.0
        mains = _sample_unique(self.rng, self.main_population, 5, main_weights)
        euros = _sample_unique(self.rng, self.euro_population, 2, euro_weights)
        score, explanation = self._score_combo(mains, euros)
        return OracleSuggestion(
            strategy="inverse_frequency_weighted",
            main_numbers=mains,
            euro_numbers=euros,
            score=score,
            explanation=f"Slightly favors rarer historical numbers with smoothing; {explanation}",
        )

    def suggest_recency_weighted(self) -> OracleSuggestion:
        main_last = self.main_last.fillna(self.main_last.max() if self.main_last.notna().any() else 0).values.astype(float)
        euro_last = self.euro_last.fillna(self.euro_last.max() if self.euro_last.notna().any() else 0).values.astype(float)
        mains = _sample_unique(self.rng, self.main_population, 5, main_last + 1.0)
        euros = _sample_unique(self.rng, self.euro_population, 2, euro_last + 1.0)
        score, explanation = self._score_combo(mains, euros)
        return OracleSuggestion(
            strategy="recency_weighted",
            main_numbers=mains,
            euro_numbers=euros,
            score=score,
            explanation=(
                "Uses last-seen gaps as heuristic weight only; no claim of overdue advantage; "
                f"{explanation}"
            ),
        )

    def suggest_hybrid_score(self) -> OracleSuggestion:
        candidates = [
            self.suggest_uniform_random(),
            self.suggest_frequency_weighted(),
            self.suggest_inverse_frequency_weighted(),
            self.suggest_recency_weighted(),
        ]
        best = max(candidates, key=lambda s: s.score)
        return OracleSuggestion(
            strategy="hybrid_score",
            main_numbers=best.main_numbers,
            euro_numbers=best.euro_numbers,
            score=best.score,
            explanation=f"Hybrid picks best candidate from weighted strategies; {best.explanation}",
        )

    def suggest_max_win_chance(self) -> OracleSuggestion:
        candidates: list[OracleSuggestion] = []
        for _ in range(64):
            mains = _sample_unique(self.rng, self.main_population, 5)
            euros = _sample_unique(self.rng, self.euro_population, 2)

            oracle_score, base_explanation = self._score_combo(mains, euros)
            popularity_penalty, pattern_penalty, birthday_penalty = self._max_win_penalties(mains, euros)
            final_score = oracle_score - popularity_penalty - pattern_penalty - birthday_penalty

            candidates.append(
                OracleSuggestion(
                    strategy="max_win_chance",
                    main_numbers=mains,
                    euro_numbers=euros,
                    score=final_score,
                    explanation=(
                        "FinalScore=OracleScore-PopularityPenalty-PatternPenalty-BirthdayPenalty; "
                        f"oracle={oracle_score:.2f}, popularity={popularity_penalty:.2f}, "
                        f"pattern={pattern_penalty:.2f}, birthday={birthday_penalty:.2f}; "
                        f"{base_explanation}"
                    ),
                )
            )

        return max(candidates, key=lambda suggestion: suggestion.score)


def generate_suggestions(draws_df: pd.DataFrame, count: int = 10, seed: int = config.DEFAULT_RANDOM_SEED) -> list[OracleSuggestion]:
    engine = OracleEngine(draws_df=draws_df, seed=seed)
    strategies = list(_strategy_functions(engine).values())

    suggestions: list[OracleSuggestion] = []
    for idx in range(count):
        strategy_fn = strategies[idx % len(strategies)]
        suggestions.append(strategy_fn())
    return suggestions


def generate_best_suggestion(
    draws_df: pd.DataFrame,
    strategy: SingleTicketStrategyName = "hybrid_score",
    candidates: int = 1000,
    seed: int = config.DEFAULT_RANDOM_SEED,
) -> OracleSuggestion:
    if candidates < 1:
        raise ValueError("candidates must be >= 1")

    engine = OracleEngine(draws_df=draws_df, seed=seed)
    strategy_functions = _strategy_functions(engine)

    if strategy == "all":
        all_functions = list(strategy_functions.values())
        generated = [all_functions[idx % len(all_functions)]() for idx in range(candidates)]
    else:
        generated = [strategy_functions[strategy]() for _ in range(candidates)]

    return max(generated, key=lambda suggestion: suggestion.score)
