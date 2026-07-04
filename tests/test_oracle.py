import pandas as pd
import re
from typer.testing import CliRunner

from eurojackpotoracle.cli import app
from eurojackpotoracle.models import OracleSuggestion
from eurojackpotoracle.oracle import OracleEngine, generate_best_suggestion, generate_suggestions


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


def test_generate_best_suggestion_returns_valid_single_ticket() -> None:
    best = generate_best_suggestion(_draws_df(), strategy="all", candidates=50, seed=123)

    assert len(best.main_numbers) == 5
    assert len(set(best.main_numbers)) == 5
    assert all(1 <= n <= 50 for n in best.main_numbers)

    assert len(best.euro_numbers) == 2
    assert len(set(best.euro_numbers)) == 2
    assert all(1 <= n <= 12 for n in best.euro_numbers)


def test_generate_best_suggestion_hybrid_strategy_uses_only_hybrid(monkeypatch) -> None:
    calls = {
        "uniform_random": 0,
        "frequency_weighted": 0,
        "inverse_frequency_weighted": 0,
        "recency_weighted": 0,
        "hybrid_score": 0,
        "max_win_chance": 0,
    }

    def _factory(name: str, score: float):
        def _fn(_self) -> OracleSuggestion:
            calls[name] += 1
            return OracleSuggestion(
                strategy=name,
                main_numbers=[1, 2, 3, 4, 5],
                euro_numbers=[1, 2],
                score=score,
                explanation="test",
            )

        return _fn

    monkeypatch.setattr(OracleEngine, "suggest_uniform_random", _factory("uniform_random", 1.0))
    monkeypatch.setattr(OracleEngine, "suggest_frequency_weighted", _factory("frequency_weighted", 2.0))
    monkeypatch.setattr(OracleEngine, "suggest_inverse_frequency_weighted", _factory("inverse_frequency_weighted", 3.0))
    monkeypatch.setattr(OracleEngine, "suggest_recency_weighted", _factory("recency_weighted", 4.0))
    monkeypatch.setattr(OracleEngine, "suggest_hybrid_score", _factory("hybrid_score", 5.0))
    monkeypatch.setattr(OracleEngine, "suggest_max_win_chance", _factory("max_win_chance", 6.0))

    best = generate_best_suggestion(_draws_df(), strategy="hybrid_score", candidates=7, seed=99)

    assert best.strategy == "hybrid_score"
    assert calls["hybrid_score"] == 7
    assert calls["uniform_random"] == 0
    assert calls["frequency_weighted"] == 0
    assert calls["inverse_frequency_weighted"] == 0
    assert calls["recency_weighted"] == 0
    assert calls["max_win_chance"] == 0


def test_generate_best_suggestion_all_strategy_picks_global_max(monkeypatch) -> None:
    scores = {
        "uniform_random": 1.0,
        "frequency_weighted": 2.0,
        "inverse_frequency_weighted": 3.0,
        "recency_weighted": 4.0,
        "hybrid_score": 4.0,
        "max_win_chance": 9.0,
    }
    calls = {name: 0 for name in scores}

    def _factory(name: str):
        def _fn(_self) -> OracleSuggestion:
            calls[name] += 1
            return OracleSuggestion(
                strategy=name,
                main_numbers=[1, 2, 3, 4, 5],
                euro_numbers=[1, 2],
                score=scores[name],
                explanation="test",
            )

        return _fn

    monkeypatch.setattr(OracleEngine, "suggest_uniform_random", _factory("uniform_random"))
    monkeypatch.setattr(OracleEngine, "suggest_frequency_weighted", _factory("frequency_weighted"))
    monkeypatch.setattr(OracleEngine, "suggest_inverse_frequency_weighted", _factory("inverse_frequency_weighted"))
    monkeypatch.setattr(OracleEngine, "suggest_recency_weighted", _factory("recency_weighted"))
    monkeypatch.setattr(OracleEngine, "suggest_hybrid_score", _factory("hybrid_score"))
    monkeypatch.setattr(OracleEngine, "suggest_max_win_chance", _factory("max_win_chance"))

    best = generate_best_suggestion(_draws_df(), strategy="all", candidates=15, seed=99)

    assert best.strategy == "max_win_chance"
    assert best.score == 9.0
    assert calls["uniform_random"] == 3
    assert calls["frequency_weighted"] == 3
    assert calls["inverse_frequency_weighted"] == 3
    assert calls["recency_weighted"] == 2
    assert calls["hybrid_score"] == 2
    assert calls["max_win_chance"] == 2


def test_generate_best_suggestion_max_win_chance_strategy_uses_only_new_mode(monkeypatch) -> None:
    calls = {
        "uniform_random": 0,
        "frequency_weighted": 0,
        "inverse_frequency_weighted": 0,
        "recency_weighted": 0,
        "hybrid_score": 0,
        "max_win_chance": 0,
    }

    def _factory(name: str, score: float):
        def _fn(_self) -> OracleSuggestion:
            calls[name] += 1
            return OracleSuggestion(
                strategy=name,
                main_numbers=[1, 2, 3, 4, 5],
                euro_numbers=[1, 2],
                score=score,
                explanation="test",
            )

        return _fn

    monkeypatch.setattr(OracleEngine, "suggest_uniform_random", _factory("uniform_random", 1.0))
    monkeypatch.setattr(OracleEngine, "suggest_frequency_weighted", _factory("frequency_weighted", 2.0))
    monkeypatch.setattr(OracleEngine, "suggest_inverse_frequency_weighted", _factory("inverse_frequency_weighted", 3.0))
    monkeypatch.setattr(OracleEngine, "suggest_recency_weighted", _factory("recency_weighted", 4.0))
    monkeypatch.setattr(OracleEngine, "suggest_hybrid_score", _factory("hybrid_score", 5.0))
    monkeypatch.setattr(OracleEngine, "suggest_max_win_chance", _factory("max_win_chance", 6.0))

    best = generate_best_suggestion(_draws_df(), strategy="max_win_chance", candidates=9, seed=99)

    assert best.strategy == "max_win_chance"
    assert calls["max_win_chance"] == 9
    assert calls["uniform_random"] == 0
    assert calls["frequency_weighted"] == 0
    assert calls["inverse_frequency_weighted"] == 0
    assert calls["recency_weighted"] == 0
    assert calls["hybrid_score"] == 0


def test_generate_best_suggestion_seed_reproducible() -> None:
    draws = _draws_df()
    first = generate_best_suggestion(draws, strategy="all", candidates=60, seed=123)
    second = generate_best_suggestion(draws, strategy="all", candidates=60, seed=123)

    assert (first.strategy, first.main_numbers, first.euro_numbers, first.score) == (
        second.strategy,
        second.main_numbers,
        second.euro_numbers,
        second.score,
    )


def test_suggest_one_plain_output_contains_required_tokens(monkeypatch) -> None:
    runner = CliRunner()
    monkeypatch.setattr("eurojackpotoracle.cli.load_draws_csv", lambda: _draws_df())

    result = runner.invoke(
        app,
        [
            "suggest-one",
            "--strategy",
            "hybrid_score",
            "--candidates",
            "30",
            "--seed",
            "123",
            "--plain",
        ],
    )

    assert result.exit_code == 0
    output = result.stdout.strip()
    assert output.count("MAIN:") == 1
    assert "MAIN:" in output
    assert "EURO:" in output
    assert "SCORE:" in output
    assert "STRATEGY:" in output


def test_suggest_one_ticket_output_format(monkeypatch) -> None:
    runner = CliRunner()
    monkeypatch.setattr("eurojackpotoracle.cli.load_draws_csv", lambda: _draws_df())

    result = runner.invoke(
        app,
        [
            "suggest-one",
            "--strategy",
            "hybrid_score",
            "--candidates",
            "100",
            "--seed",
            "123",
            "--ticket",
        ],
    )

    assert result.exit_code == 0
    output = result.stdout
    assert "EuroJackpot Main Numbers" in output
    assert "Euro Numbers" in output
    assert "Winning Score:" in output
    assert "by strategy Hybrid Score" in output

    assert re.search(r"\b\d{2} \| \d{2} \| \d{2} \| \d{2} \| \d{2}\b", output)
    assert re.search(r"\b\d{2} \| \d{2}\b", output)


def test_suggest_one_ticket_output_max_win_chance_label(monkeypatch) -> None:
    runner = CliRunner()
    monkeypatch.setattr("eurojackpotoracle.cli.load_draws_csv", lambda: _draws_df())

    result = runner.invoke(
        app,
        [
            "suggest-one",
            "--strategy",
            "max_win_chance",
            "--candidates",
            "120",
            "--seed",
            "123",
            "--ticket",
        ],
    )

    assert result.exit_code == 0
    output = result.stdout
    assert "by strategy Max-Win-Chance?!" in output
