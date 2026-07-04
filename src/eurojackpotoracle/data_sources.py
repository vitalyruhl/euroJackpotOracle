from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from eurojackpotoracle import config
from eurojackpotoracle.utils import compute_file_checksum, utc_now_iso


@dataclass(frozen=True)
class SourceMeta:
    source_name: str
    source_url: str | None
    source_file: str | None
    source_checksum: str | None
    scraped_at_utc: str


class DataSource:
    """Base datasource contract for draw ingestion."""

    source_name = "base"

    def fetch(self) -> tuple[pd.DataFrame, SourceMeta]:
        raise NotImplementedError


class MockDataSource(DataSource):
    source_name = "mock"

    def __init__(self, sample_file: Path | None = None) -> None:
        self.sample_file = sample_file or config.DEFAULT_SAMPLE_CSV_PATH

    def fetch(self) -> tuple[pd.DataFrame, SourceMeta]:
        if not self.sample_file.exists():
            raise FileNotFoundError(f"Mock sample file not found: {self.sample_file}")
        df = pd.read_csv(self.sample_file)
        meta = SourceMeta(
            source_name=self.source_name,
            source_url="local://sample",
            source_file=str(self.sample_file),
            source_checksum=compute_file_checksum(self.sample_file),
            scraped_at_utc=utc_now_iso(),
        )
        return df, meta


class CsvFileDataSource(DataSource):
    source_name = "csv"

    def __init__(self, file_path: Path) -> None:
        self.file_path = file_path

    def fetch(self) -> tuple[pd.DataFrame, SourceMeta]:
        if not self.file_path.exists():
            raise FileNotFoundError(f"CSV file not found: {self.file_path}")
        # sep=None with python engine auto-detects comma/semicolon/tab-like delimiters.
        df = pd.read_csv(self.file_path, dtype=str, sep=None, engine="python")
        meta = SourceMeta(
            source_name=self.source_name,
            source_url="local://csv",
            source_file=str(self.file_path),
            source_checksum=compute_file_checksum(self.file_path),
            scraped_at_utc=utc_now_iso(),
        )
        return df, meta


class ExcelFileDataSource(DataSource):
    source_name = "excel"

    def __init__(self, file_path: Path) -> None:
        self.file_path = file_path

    def fetch(self) -> tuple[pd.DataFrame, SourceMeta]:
        if not self.file_path.exists():
            raise FileNotFoundError(f"Excel file not found: {self.file_path}")
        try:
            df = pd.read_excel(self.file_path, dtype=str)
        except ImportError as exc:
            raise ImportError(
                "Excel import requires optional dependency 'openpyxl'. "
                "Install with: pip install openpyxl"
            ) from exc

        meta = SourceMeta(
            source_name=self.source_name,
            source_url="local://excel",
            source_file=str(self.file_path),
            source_checksum=compute_file_checksum(self.file_path),
            scraped_at_utc=utc_now_iso(),
        )
        return df, meta


class HttpArchiveDataSource(DataSource):
    """Placeholder for future stable, legally compliant archive ingestion."""

    source_name = "http_archive"

    def __init__(self, source_url: str) -> None:
        self.source_url = source_url

    def fetch(self) -> tuple[pd.DataFrame, SourceMeta]:
        raise NotImplementedError(
            "Automated remote ingestion is intentionally not enabled by default. "
            "Use mock/csv or implement a site-specific parser with legal checks."
        )
