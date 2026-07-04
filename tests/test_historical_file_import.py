from pathlib import Path

import pandas as pd
import pytest

from eurojackpotoracle import config
from eurojackpotoracle.ingest import ingest


@pytest.fixture()
def isolated_paths(monkeypatch, tmp_path: Path) -> Path:
    data_dir = tmp_path / "data"
    raw_dir = data_dir / "raw"
    processed_dir = data_dir / "processed"
    samples_dir = data_dir / "samples"
    reports_dir = tmp_path / "reports"

    raw_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    samples_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(config, "DATA_DIR", data_dir)
    monkeypatch.setattr(config, "RAW_DIR", raw_dir)
    monkeypatch.setattr(config, "PROCESSED_DIR", processed_dir)
    monkeypatch.setattr(config, "SAMPLES_DIR", samples_dir)
    monkeypatch.setattr(config, "REPORTS_DIR", reports_dir)
    monkeypatch.setattr(config, "DRAWS_CSV_PATH", processed_dir / "eurojackpot_draws.csv")
    monkeypatch.setattr(config, "DRAW_NUMBERS_LONG_PATH", processed_dir / "draw_numbers_long.csv")

    return tmp_path


def _write_csv(tmp_path: Path, file_name: str, rows: list[dict[str, object]]) -> Path:
    path = tmp_path / file_name
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def test_import_csv_internal_schema(isolated_paths: Path) -> None:
    file_path = _write_csv(
        isolated_paths,
        "internal.csv",
        [
            {
                "draw_date": "2024-01-05",
                "main_1": 3,
                "main_2": 11,
                "main_3": 24,
                "main_4": 36,
                "main_5": 44,
                "euro_1": 4,
                "euro_2": 10,
            }
        ],
    )

    draws_df, long_df, report = ingest("csv", file_path=file_path)

    assert len(draws_df) == 1
    assert len(long_df) == 7
    assert report["valid_draws"] == 1
    assert report["discarded_rows"] == 0


def test_import_csv_german_column_names(isolated_paths: Path) -> None:
    file_path = _write_csv(
        isolated_paths,
        "german.csv",
        [
            {
                "Datum": "05.01.2024",
                "Zahl 1": 44,
                "Zahl 2": 3,
                "Zahl 3": 11,
                "Zahl 4": 24,
                "Zahl 5": 36,
                "Eurozahl 1": 10,
                "Eurozahl 2": 4,
                "Jackpot": "10.000.000 €",
                "Anzahl Gewinner": "1",
            }
        ],
    )

    draws_df, _, report = ingest("csv", file_path=file_path)

    assert report["valid_draws"] == 1
    assert draws_df.loc[0, "draw_date"] == "2024-01-05"
    assert draws_df.loc[0, "month_name"] == "January"
    assert draws_df.loc[0, "day_of_week"] == "Friday"


def test_import_csv_combined_number_columns(isolated_paths: Path) -> None:
    file_path = _write_csv(
        isolated_paths,
        "combined.csv",
        [
            {
                "date": "2024-01-05",
                "Gewinnzahlen": "5 8 21 37 46",
                "Eurozahlen": "6 8",
            }
        ],
    )

    draws_df, _, report = ingest("csv", file_path=file_path)

    assert report["valid_draws"] == 1
    assert [draws_df.loc[0, f"main_{i}"] for i in range(1, 6)] == [5, 8, 21, 37, 46]
    assert [draws_df.loc[0, "euro_1"], draws_df.loc[0, "euro_2"]] == [6, 8]


def test_invalid_main_above_50_is_rejected(isolated_paths: Path) -> None:
    file_path = _write_csv(
        isolated_paths,
        "invalid_main.csv",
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
                "draw_date": "2024-01-12",
                "main_1": 1,
                "main_2": 2,
                "main_3": 3,
                "main_4": 4,
                "main_5": 51,
                "euro_1": 1,
                "euro_2": 2,
            },
        ],
    )

    draws_df, _, report = ingest("csv", file_path=file_path)
    assert len(draws_df) == 1
    assert report["discarded_rows"] == 1


def test_duplicate_main_number_is_rejected(isolated_paths: Path) -> None:
    file_path = _write_csv(
        isolated_paths,
        "duplicate_main.csv",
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
                "draw_date": "2024-01-12",
                "main_1": 1,
                "main_2": 1,
                "main_3": 3,
                "main_4": 4,
                "main_5": 5,
                "euro_1": 1,
                "euro_2": 2,
            },
        ],
    )

    draws_df, _, report = ingest("csv", file_path=file_path)
    assert len(draws_df) == 1
    assert report["discarded_rows"] == 1


def test_invalid_euro_above_12_is_rejected(isolated_paths: Path) -> None:
    file_path = _write_csv(
        isolated_paths,
        "invalid_euro.csv",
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
                "draw_date": "2024-01-12",
                "main_1": 1,
                "main_2": 2,
                "main_3": 3,
                "main_4": 4,
                "main_5": 5,
                "euro_1": 13,
                "euro_2": 2,
            },
        ],
    )

    draws_df, _, report = ingest("csv", file_path=file_path)
    assert len(draws_df) == 1
    assert report["discarded_rows"] == 1


def test_date_dd_mm_yyyy_is_normalized(isolated_paths: Path) -> None:
    file_path = _write_csv(
        isolated_paths,
        "date_format.csv",
        [
            {
                "Datum": "05.01.2024",
                "Gewinnzahlen": "3 11 24 36 44",
                "Eurozahlen": "4 10",
            }
        ],
    )

    draws_df, _, _ = ingest("csv", file_path=file_path)
    assert draws_df.loc[0, "draw_date"] == "2024-01-05"


def test_import_writes_processed_outputs(isolated_paths: Path) -> None:
    file_path = _write_csv(
        isolated_paths,
        "outputs.csv",
        [
            {
                "draw_date": "2024-01-05",
                "main_1": 3,
                "main_2": 11,
                "main_3": 24,
                "main_4": 36,
                "main_5": 44,
                "euro_1": 4,
                "euro_2": 10,
            }
        ],
    )

    ingest("csv", file_path=file_path)

    assert config.DRAWS_CSV_PATH.exists()
    assert config.DRAW_NUMBERS_LONG_PATH.exists()
