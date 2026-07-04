from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

import pandas as pd
from dateutil import parser as date_parser

from eurojackpotoracle import config
from eurojackpotoracle.data_sources import (
    CsvFileDataSource,
    DataSource,
    ExcelFileDataSource,
    MockDataSource,
)
from eurojackpotoracle.models import DrawRecord
from eurojackpotoracle.normalize import normalize_draws, to_long_format
from eurojackpotoracle.utils import ensure_project_dirs, write_csv


DATE_COLUMN_CANDIDATES = ["draw_date", "date", "ziehung", "ziehungsdatum", "datum"]

MAIN_COLUMN_SETS = [
    [f"main_{i}" for i in range(1, 6)],
    [f"number_{i}" for i in range(1, 6)],
    [f"zahl_{i}" for i in range(1, 6)],
]

EURO_COLUMN_SETS = [
    ["euro_1", "euro_2"],
    ["eurozahl_1", "eurozahl_2"],
]

MAIN_COMBINED_CANDIDATES = ["gewinnzahlen", "main_numbers", "numbers", "hauptzahlen"]
EURO_COMBINED_CANDIDATES = ["eurozahlen", "euro_numbers", "zusatzzahlen"]

JACKPOT_COLUMN_CANDIDATES = ["jackpot_eur", "jackpot", "gewinnsumme"]
WINNERS_COLUMN_CANDIDATES = ["jackpot_winners", "gewinner", "anzahl_gewinner"]


def _normalize_column_name(name: str) -> str:
    normalized = name.strip().lower()
    normalized = normalized.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    normalized = normalized.replace("-", "_").replace(" ", "_")
    normalized = re.sub(r"[^a-z0-9_]", "", normalized)
    normalized = re.sub(r"_+", "_", normalized).strip("_")
    return normalized


def _build_column_lookup(raw_df: pd.DataFrame) -> dict[str, str]:
    lookup: dict[str, str] = {}
    for column in raw_df.columns:
        key = _normalize_column_name(str(column))
        if key and key not in lookup:
            lookup[key] = str(column)
    return lookup


def _find_first_column(lookup: dict[str, str], candidates: list[str]) -> str | None:
    for candidate in candidates:
        if candidate in lookup:
            return lookup[candidate]
    return None


def _find_column_set(lookup: dict[str, str], sets: list[list[str]]) -> list[str] | None:
    for candidates in sets:
        if all(candidate in lookup for candidate in candidates):
            return [lookup[candidate] for candidate in candidates]
    return None


def _extract_ints(value: object) -> list[int]:
    if value is None:
        return []
    text = str(value).strip()
    if not text or text.lower() == "nan":
        return []
    return [int(chunk) for chunk in re.findall(r"\d+", text)]


def _parse_single_int(value: object, field_name: str) -> int:
    integers = _extract_ints(value)
    if not integers:
        raise ValueError(f"missing {field_name}")
    return integers[0]


def _parse_date_value(value: object) -> datetime.date:
    if value is None:
        raise ValueError("missing date")

    text = str(value).strip()
    if not text or text.lower() == "nan":
        raise ValueError("missing date")

    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue

    try:
        return date_parser.parse(text, dayfirst=True, fuzzy=True).date()
    except (ValueError, OverflowError) as exc:
        raise ValueError(f"unparseable date: {text}") from exc


def _parse_money_value(value: object) -> float | None:
    if value is None:
        return None

    text = str(value).strip()
    if not text or text.lower() == "nan":
        return None

    digits = re.sub(r"\D", "", text)
    if not digits:
        return None
    return float(int(digits))


def _parse_optional_int(value: object) -> int | None:
    integers = _extract_ints(value)
    if not integers:
        return None
    return integers[0]


def _parse_number_sequence(
    row: pd.Series,
    individual_columns: list[str] | None,
    combined_column: str | None,
    expected_count: int,
    field_name: str,
) -> list[int]:
    if individual_columns is not None:
        return [
            _parse_single_int(row.get(column), f"{field_name}_{idx + 1}")
            for idx, column in enumerate(individual_columns)
        ]

    if combined_column is not None:
        numbers = _extract_ints(row.get(combined_column))
        if len(numbers) < expected_count:
            raise ValueError(f"not parseable {field_name}: expected {expected_count} numbers")
        return numbers[:expected_count]

    raise ValueError(f"missing {field_name} columns")


def _prepare_file_import_rows(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, object]]:
    lookup = _build_column_lookup(raw_df)

    date_col = _find_first_column(lookup, DATE_COLUMN_CANDIDATES)
    main_cols = _find_column_set(lookup, MAIN_COLUMN_SETS)
    euro_cols = _find_column_set(lookup, EURO_COLUMN_SETS)
    main_combined_col = _find_first_column(lookup, MAIN_COMBINED_CANDIDATES)
    euro_combined_col = _find_first_column(lookup, EURO_COMBINED_CANDIDATES)
    jackpot_col = _find_first_column(lookup, JACKPOT_COLUMN_CANDIDATES)
    winners_col = _find_first_column(lookup, WINNERS_COLUMN_CANDIDATES)

    if date_col is None:
        raise ValueError("No date column found. Expected one of: draw_date, date, Ziehung, Ziehungsdatum, Datum")
    if main_cols is None and main_combined_col is None:
        raise ValueError("No main number columns found. Provide main_1..main_5 or Gewinnzahlen-style combined column")
    if euro_cols is None and euro_combined_col is None:
        raise ValueError("No euro number columns found. Provide euro_1,euro_2 or Eurozahlen-style combined column")

    parsed_rows: list[dict[str, object]] = []
    error_rows: list[dict[str, object]] = []

    for idx, row in raw_df.iterrows():
        source_row = int(idx) + 2
        try:
            draw_date = _parse_date_value(row.get(date_col))
            main_numbers = _parse_number_sequence(row, main_cols, main_combined_col, 5, "main_numbers")
            euro_numbers = _parse_number_sequence(row, euro_cols, euro_combined_col, 2, "euro_numbers")

            draw = DrawRecord(
                draw_date=draw_date,
                main_numbers=main_numbers,
                euro_numbers=euro_numbers,
                jackpot_eur=_parse_money_value(row.get(jackpot_col)) if jackpot_col is not None else None,
                jackpot_winners=_parse_optional_int(row.get(winners_col)) if winners_col is not None else None,
            )

            parsed_rows.append(
                {
                    "draw_date": draw.draw_date.isoformat(),
                    "main_1": draw.main_numbers[0],
                    "main_2": draw.main_numbers[1],
                    "main_3": draw.main_numbers[2],
                    "main_4": draw.main_numbers[3],
                    "main_5": draw.main_numbers[4],
                    "euro_1": draw.euro_numbers[0],
                    "euro_2": draw.euro_numbers[1],
                    "jackpot_eur": draw.jackpot_eur,
                    "jackpot_winners": draw.jackpot_winners,
                }
            )
        except Exception as exc:  # noqa: BLE001 - import report must keep processing rows
            error_rows.append({"source_row": source_row, "error": str(exc)})

    deduplicated_rows: list[dict[str, object]] = []
    seen_dates: set[str] = set()
    for row in parsed_rows:
        date_key = str(row["draw_date"])
        if date_key in seen_dates:
            error_rows.append({"source_row": None, "error": f"duplicate draw_date in file: {date_key}"})
            continue
        seen_dates.add(date_key)
        deduplicated_rows.append(row)

    clean_df = pd.DataFrame(deduplicated_rows)

    report: dict[str, object] = {
        "rows_read": int(len(raw_df)),
        "valid_draws": int(len(clean_df)),
        "discarded_rows": int(len(error_rows)),
        "errors_report": None,
    }

    if error_rows:
        errors_df = pd.DataFrame(error_rows)
        error_path = config.REPORTS_DIR / "last_import_errors.csv"
        write_csv(errors_df, error_path)
        report["errors_report"] = str(error_path)

    return clean_df, report


def _resolve_source(source: str, file_path: Path | None = None) -> DataSource:
    source_key = source.strip().lower()
    if source_key == "mock":
        return MockDataSource()
    if source_key == "csv":
        if file_path is None:
            raise ValueError(
                "CSV source requires --file path. Example: "
                "python -m eurojackpotoracle ingest --source csv --file data/raw/eurojackpot.csv"
            )
        return CsvFileDataSource(file_path)
    if source_key == "excel":
        if file_path is None:
            raise ValueError(
                "Excel source requires --file path. Example: "
                "python -m eurojackpotoracle ingest --source excel --file data/raw/eurojackpot.xlsx"
            )
        return ExcelFileDataSource(file_path)
    raise ValueError(f"Unsupported source: {source}")


def ingest(source: str, file_path: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    """Ingest draws from source and persist canonical datasets."""
    ensure_project_dirs()
    data_source = _resolve_source(source, file_path=file_path)
    raw_df, source_meta = data_source.fetch()

    source_key = source.strip().lower()
    report: dict[str, object] = {
        "rows_read": int(len(raw_df)),
        "valid_draws": int(len(raw_df)),
        "discarded_rows": 0,
        "errors_report": None,
    }

    if source_key in {"csv", "excel"}:
        prepared_df, report = _prepare_file_import_rows(raw_df)
        if prepared_df.empty:
            message = "Import finished with 0 valid draws."
            if report.get("errors_report"):
                message += f" See error report: {report['errors_report']}"
            raise ValueError(message)
        raw_df = prepared_df

    draws_df = normalize_draws(raw_df, source_meta)
    long_df = to_long_format(draws_df)

    write_csv(draws_df, config.DRAWS_CSV_PATH)
    write_csv(long_df, config.DRAW_NUMBERS_LONG_PATH)

    report["valid_draws"] = int(len(draws_df))
    return draws_df, long_df, report
