from __future__ import annotations

from pathlib import Path

import pandas as pd

from eurojackpotoracle import config
from eurojackpotoracle.models import OracleSuggestion
from eurojackpotoracle.utils import write_csv


def write_stats_reports(stats_bundle: dict[str, pd.DataFrame], reports_dir: Path | None = None) -> list[Path]:
    target = reports_dir or config.REPORTS_DIR
    target.mkdir(parents=True, exist_ok=True)

    mapping = {
        "frequency_main": "frequency_main.csv",
        "frequency_euro": "frequency_euro.csv",
        "frequency_by_month": "frequency_by_month.csv",
        "frequency_by_year": "frequency_by_year.csv",
        "frequency_by_weekday": "frequency_by_weekday.csv",
        "pair_frequencies_main": "pair_frequencies_main.csv",
    }

    written: list[Path] = []
    for key, file_name in mapping.items():
        if key in stats_bundle:
            path = target / file_name
            write_csv(stats_bundle[key], path)
            written.append(path)
    return written


def write_oracle_suggestions_report(
    suggestions: list[OracleSuggestion], reports_dir: Path | None = None
) -> Path:
    target = reports_dir or config.REPORTS_DIR
    target.mkdir(parents=True, exist_ok=True)
    path = target / "oracle_suggestions.csv"

    rows = [
        {
            "strategy": s.strategy,
            "main_numbers": "-".join(str(n) for n in s.main_numbers),
            "euro_numbers": "-".join(str(n) for n in s.euro_numbers),
            "score": s.score,
            "explanation": s.explanation,
        }
        for s in suggestions
    ]
    write_csv(pd.DataFrame(rows), path)
    return path
