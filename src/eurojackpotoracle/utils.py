from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path

import pandas as pd

from eurojackpotoracle import config


def ensure_project_dirs() -> None:
    """Create all required runtime directories."""
    for path in [
        config.DATA_DIR,
        config.RAW_DIR,
        config.PROCESSED_DIR,
        config.REPORTS_DIR,
    ]:
        path.mkdir(parents=True, exist_ok=True)


def utc_now_iso() -> str:
    return datetime.now(tz=timezone.utc).replace(microsecond=0).isoformat()


def compute_file_checksum(file_path: Path) -> str:
    hasher = sha256()
    with file_path.open("rb") as handle:
        while True:
            chunk = handle.read(8192)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def write_csv(df: pd.DataFrame, file_path: Path) -> None:
    file_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(file_path, index=False)


def load_draws_csv(file_path: Path | None = None) -> pd.DataFrame:
    target = file_path or config.DRAWS_CSV_PATH
    if not target.exists():
        raise FileNotFoundError(
            "Draw file not found: "
            f"{target}. Run 'python -m eurojackpotoracle ingest --source csv --file "
            "data/raw/westlotto_eurojackpot_2022_current_import_ready.csv' first."
        )
    return pd.read_csv(target)
