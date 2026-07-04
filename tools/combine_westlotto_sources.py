from __future__ import annotations

import argparse
import re
from datetime import date, datetime
from pathlib import Path

import pandas as pd

CANONICAL_COLUMNS = [
    "draw_date",
    "main_1",
    "main_2",
    "main_3",
    "main_4",
    "main_5",
    "euro_1",
    "euro_2",
]


def _to_int(value: object) -> int | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() == "nan":
        return None
    match = re.search(r"\d+", text)
    if not match:
        return None
    return int(match.group(0))


def _to_date(value: object) -> date | None:
    if value is None:
        return None

    if isinstance(value, pd.Timestamp):
        return value.date()
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value

    text = str(value).strip()
    if not text or text.lower() == "nan":
        return None

    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            pass

    return None


def _normalize_numbers(main: list[int], euro: list[int]) -> tuple[list[int], list[int]] | None:
    if len(main) != 5 or len(euro) != 2:
        return None
    main_sorted = sorted(main)
    euro_sorted = sorted(euro)

    if len(set(main_sorted)) != 5 or len(set(euro_sorted)) != 2:
        return None
    if not all(1 <= n <= 50 for n in main_sorted):
        return None
    if not all(1 <= n <= 12 for n in euro_sorted):
        return None
    return main_sorted, euro_sorted


def _read_westlotto_current_csv(path: Path) -> pd.DataFrame:
    rows: list[dict[str, object]] = []

    read_ok = False
    for encoding in ("utf-8", "cp1252", "latin-1"):
        try:
            with path.open("r", encoding=encoding, errors="strict") as handle:
                _ = handle.readline()
                for line in handle:
                    parts = [part.strip() for part in line.strip().split(";")]
                    if len(parts) < 8:
                        continue
                    draw_date = _to_date(parts[0])
                    if draw_date is None:
                        continue

                    nums = [_to_int(parts[idx]) for idx in range(1, 8)]
                    if any(num is None for num in nums):
                        continue

                    main = [int(n) for n in nums[:5] if n is not None]
                    euro = [int(n) for n in nums[5:7] if n is not None]
                    normalized = _normalize_numbers(main, euro)
                    if normalized is None:
                        continue
                    main_sorted, euro_sorted = normalized

                    rows.append(
                        {
                            "draw_date": draw_date.isoformat(),
                            "main_1": main_sorted[0],
                            "main_2": main_sorted[1],
                            "main_3": main_sorted[2],
                            "main_4": main_sorted[3],
                            "main_5": main_sorted[4],
                            "euro_1": euro_sorted[0],
                            "euro_2": euro_sorted[1],
                        }
                    )
            read_ok = True
            break
        except UnicodeDecodeError:
            continue

    if not read_ok:
        raise ValueError(f"Could not decode current CSV source: {path}")

    return pd.DataFrame(rows, columns=CANONICAL_COLUMNS)


def _read_westlotto_history_excel(path: Path) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    xls = pd.ExcelFile(path)

    for sheet in xls.sheet_names:
        df = pd.read_excel(path, sheet_name=sheet, header=None)
        for row in df.itertuples(index=False, name=None):
            # WestLotto historical workbook layout per row:
            # [draw_no, draw_date, weekday, main_1..main_5, euro_1, euro_2, ...]
            if len(row) < 10:
                continue

            draw_date = _to_date(row[1])
            if draw_date is None:
                continue

            numbers: list[int] = []
            for cell in row[3:10]:
                parsed = _to_int(cell)
                if parsed is None:
                    numbers = []
                    break
                numbers.append(parsed)

            if len(numbers) < 7:
                continue

            normalized = _normalize_numbers(numbers[:5], numbers[5:7])
            if normalized is None:
                continue
            main_sorted, euro_sorted = normalized

            rows.append(
                {
                    "draw_date": draw_date.isoformat(),
                    "main_1": main_sorted[0],
                    "main_2": main_sorted[1],
                    "main_3": main_sorted[2],
                    "main_4": main_sorted[3],
                    "main_5": main_sorted[4],
                    "euro_1": euro_sorted[0],
                    "euro_2": euro_sorted[1],
                }
            )

    return pd.DataFrame(rows, columns=CANONICAL_COLUMNS)


def _read_existing_combined(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str)
    missing = [col for col in CANONICAL_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Combined file missing columns {missing}: {path}")
    return df[CANONICAL_COLUMNS].copy()


def _merge_frames(frames: list[pd.DataFrame]) -> pd.DataFrame:
    valid_frames = [frame for frame in frames if frame is not None and not frame.empty]
    if not valid_frames:
        return pd.DataFrame(columns=CANONICAL_COLUMNS)

    merged = pd.concat(valid_frames, ignore_index=True)
    merged = merged.dropna(subset=["draw_date"])

    merged["draw_date"] = pd.to_datetime(merged["draw_date"], errors="coerce")
    merged = merged.dropna(subset=["draw_date"])

    for col in ["main_1", "main_2", "main_3", "main_4", "main_5", "euro_1", "euro_2"]:
        merged[col] = pd.to_numeric(merged[col], errors="coerce")
    merged = merged.dropna(subset=["main_1", "main_2", "main_3", "main_4", "main_5", "euro_1", "euro_2"])

    for col in ["main_1", "main_2", "main_3", "main_4", "main_5", "euro_1", "euro_2"]:
        merged[col] = merged[col].astype(int)

    merged = merged.sort_values("draw_date")
    merged = merged.drop_duplicates(subset=["draw_date"], keep="last")

    merged["draw_date"] = merged["draw_date"].dt.strftime("%Y-%m-%d")
    merged = merged[CANONICAL_COLUMNS].reset_index(drop=True)
    return merged


def main() -> int:
    parser = argparse.ArgumentParser(description="Combine WestLotto historical/current sources")
    parser.add_argument("--current-file", required=True)
    parser.add_argument("--output-file", required=True)
    parser.add_argument("--base-file")
    parser.add_argument("--history-file")
    args = parser.parse_args()

    current_file = Path(args.current_file)
    output_file = Path(args.output_file)

    if not current_file.exists():
        raise FileNotFoundError(f"Current source file not found: {current_file}")

    frames: list[pd.DataFrame] = []

    if args.base_file:
        base_file = Path(args.base_file)
        if base_file.exists():
            frames.append(_read_existing_combined(base_file))

    if args.history_file:
        history_file = Path(args.history_file)
        if history_file.exists():
            if history_file.suffix.lower() in {".xlsx", ".xls"}:
                frames.append(_read_westlotto_history_excel(history_file))
            else:
                frames.append(_read_westlotto_current_csv(history_file))

    if current_file.suffix.lower() in {".xlsx", ".xls"}:
        frames.append(_read_westlotto_history_excel(current_file))
    else:
        frames.append(_read_westlotto_current_csv(current_file))

    merged = _merge_frames(frames)
    if merged.empty:
        raise ValueError("Merged result is empty.")

    output_file.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(output_file, index=False)

    min_date = merged["draw_date"].min()
    max_date = merged["draw_date"].max()
    print(f"merged_rows={len(merged)}")
    print(f"date_range={min_date}..{max_date}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
