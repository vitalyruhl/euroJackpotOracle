from __future__ import annotations

from pathlib import Path

import pandas as pd

from eurojackpotoracle import config
from eurojackpotoracle.data_sources import CsvFileDataSource, DataSource, MockDataSource
from eurojackpotoracle.normalize import normalize_draws, to_long_format
from eurojackpotoracle.utils import ensure_project_dirs, write_csv


def _resolve_source(source: str, file_path: Path | None = None) -> DataSource:
    source_key = source.strip().lower()
    if source_key == "mock":
        return MockDataSource()
    if source_key == "csv":
        if file_path is None:
            raise ValueError("CSV source requires --file path.")
        return CsvFileDataSource(file_path)
    raise ValueError(f"Unsupported source: {source}")


def ingest(source: str, file_path: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Ingest draws from source and persist canonical datasets."""
    ensure_project_dirs()
    data_source = _resolve_source(source, file_path=file_path)
    raw_df, source_meta = data_source.fetch()

    draws_df = normalize_draws(raw_df, source_meta)
    long_df = to_long_format(draws_df)

    write_csv(draws_df, config.DRAWS_CSV_PATH)
    write_csv(long_df, config.DRAW_NUMBERS_LONG_PATH)

    return draws_df, long_df
