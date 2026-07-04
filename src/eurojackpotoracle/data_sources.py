from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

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


class CsvFileDataSource(DataSource):
    source_name = "csv"

    def __init__(self, file_path: Path) -> None:
        self.file_path = file_path

    def _looks_like_westlotto_export(self, header_line: str) -> bool:
        normalized = header_line.strip().lower().replace(" ", "")
        return "datum" in normalized and "5aus50" in normalized and "ez" in normalized

    def _read_westlotto_export(self, encoding: str) -> pd.DataFrame:
        rows: list[dict[str, str]] = []
        with self.file_path.open("r", encoding=encoding, errors="strict") as handle:
            # Skip header line.
            _ = handle.readline()
            for line in handle:
                parts = [part.strip() for part in line.strip().split(";")]
                if len(parts) < 8:
                    continue
                if not parts[0]:
                    continue

                rows.append(
                    {
                        "draw_date": parts[0],
                        "main_1": parts[1],
                        "main_2": parts[2],
                        "main_3": parts[3],
                        "main_4": parts[4],
                        "main_5": parts[5],
                        "euro_1": parts[6],
                        "euro_2": parts[7],
                    }
                )

        return pd.DataFrame(rows)

    def fetch(self) -> tuple[pd.DataFrame, SourceMeta]:
        if not self.file_path.exists():
            raise FileNotFoundError(f"CSV file not found: {self.file_path}")
        # sep=None with python engine auto-detects comma/semicolon/tab-like delimiters.
        # Some lottery exports are cp1252/latin-1 encoded, so fallback is needed.
        read_error: Exception | None = None
        df: pd.DataFrame | None = None
        for encoding in ["utf-8", "cp1252", "latin-1"]:
            try:
                with self.file_path.open("r", encoding=encoding, errors="strict") as handle:
                    header_line = handle.readline()

                if self._looks_like_westlotto_export(header_line):
                    df = self._read_westlotto_export(encoding=encoding)
                else:
                    df = pd.read_csv(self.file_path, dtype=str, sep=None, engine="python", encoding=encoding)
                break
            except UnicodeDecodeError as exc:
                read_error = exc

        if df is None:
            raise ValueError(
                "Could not decode CSV file with utf-8, cp1252, or latin-1. "
                f"Last error: {read_error}"
            )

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
            "Use csv/excel or implement a site-specific parser with legal checks."
        )
