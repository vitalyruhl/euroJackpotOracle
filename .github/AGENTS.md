# AGENTS.md

Repository governance for euroJackpotOracle.

## Project Identity

- Project: euroJackpotOracle
- Stack: Python 3.11+/3.12, pandas, numpy, scipy, pydantic, typer, rich, pytest
- Purpose: learning project for Eurojackpot historical data ingestion, normalization, statistics, backtesting, and heuristic suggestions
- Domain boundary: do not claim predictive certainty or guaranteed lottery winnings

## Scope Guard

- Keep slices focused and small.
- Do not mix unrelated tasks in one change set.
- Do not change Oracle, statistics, or backtest logic unless explicitly requested.
- Prefer deterministic, file based imports over browser automation.
- Avoid fragile scraping and avoid login or protected areas.

## Language Policy

- Source code identifiers, comments, inline comments, docstrings, technical developer notes, test names, error messages intended for developers, branch names and commit messages must be written in English.
- German is allowed only for explicitly user facing documentation or explanations, such as README sections intended for the German speaking project owner.
- Before every commit, scan changed files for German comments, docstrings, or developer notes and convert them to English.
- Do not translate external raw data or source provided column names, because imported lottery files may contain German headers such as Datum, Zahl 1, Eurozahl 1.

## Before Commit Checklist

Run this checklist before every commit:

1. git diff --name-only
2. Inspect changed source and test files
3. Verify comments, docstrings, and developer facing text are English
4. Run pytest
5. Run relevant CLI regression for the touched area
6. Ensure no unrelated generated or raw data is accidentally committed
7. Ensure no large downloaded files are committed unless explicitly requested
8. Ensure git status --short is understood and reported

## Data and Raw Files Policy

- data/raw/ should usually not be committed unless explicitly requested.
- Downloaded ZIP, XLSX, and CSV files are reproducibility artifacts, but can be large or source specific.
- Prefer documenting the download URL and transform or import command instead of committing large raw files.
- Processed sample data may be committed only if intentionally small and useful for tests or demos.

## Python Project Rules

- Use pathlib for paths.
- Keep CLI commands deterministic where possible.
- Keep tests isolated with temporary directories.
- Avoid fragile scraping and browser driven automation for data acquisition.
- Prefer explicit file import over browser automation.
- Do not introduce data leakage in backtests.
- Keep oracle strategies reproducible via seed.
- Do not claim predictive certainty for lottery results.

## Git and Branch Hygiene

- Never commit directly to main.
- Use dedicated feature or fix branches.
- Keep governance updates in a separate governance slice from Python feature work.
- Do not revert or overwrite user data unless explicitly requested.

## Validation Baseline

For normal Python changes, run:

- pytest
- relevant CLI command regressions for touched area, for example:
  - python -m eurojackpotoracle ingest --source csv --file <path>
  - python -m eurojackpotoracle ingest --source excel --file <path>
  - python -m eurojackpotoracle stats
  - python -m eurojackpotoracle backtest
  - python -m eurojackpotoracle suggest --count 10

## Mandatory Reporting Contract

When reporting completion, include:

- active branch
- changed files
- validation commands executed and outcomes
- remaining risks, blockers, or manual steps
