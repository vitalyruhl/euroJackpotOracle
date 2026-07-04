# EuroJackpotOracle

A Python learning project for data analysis, statistics, and clean software-oriented processing of historical Eurojackpot draws.

## Important Notice

This project **does not promise winnings** and provides **no real prediction guarantee**.
Lotteries are mathematically random or close to independent processes. All analyses are intended for learning, analysis, and experimentation only.

## Goals

- Collect historical draws from CSV/Excel sources
- Normalize and validate data
- Generate statistical metrics and reports
- Test heuristic/stochastic ticket suggestions
- Maintain a modular, extensible Python structure with tests

## Installation

1. Create a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

1. Install the package:

```powershell
pip install -e .
```

## Quick Start

```powershell
python -m eurojackpotoracle ingest --source csv --file data\raw\eurojackpot_combined.csv
python -m eurojackpotoracle stats
python -m eurojackpotoracle suggest --count 10
python -m eurojackpotoracle backtest
```

Or run directly via CLI:

```powershell
python -m eurojackpotoracle ingest --source csv --file data\raw\eurojackpot_combined.csv
python -m eurojackpotoracle stats
python -m eurojackpotoracle suggest --count 10
python -m eurojackpotoracle backtest
```

## Data Import

### Available Sources

- `csv`: reads an existing CSV file
- `excel`: reads an existing Excel file

### Import Your Own CSV

Place a file, for example under `data/raw/` or `data/samples/`, and run:

```powershell
python -m eurojackpotoracle ingest --source csv --file data\raw\meine_ziehungen.csv
```

Optional (if `openpyxl` is installed):

```powershell
python -m eurojackpotoracle ingest --source excel --file data\raw\meine_ziehungen.xlsx
```

The target schema is documented in `docs/data-schema.md`.

Notes:

- Download historical files manually from official/trusted archives and place them in `data/raw/`.
- Different external formats are mapped tolerantly, but there is no guarantee that every layout is handled automatically.
- After a successful import:

```powershell
python -m eurojackpotoracle stats
python -m eurojackpotoracle backtest
```

If no reliable, automatically retrievable, legally clean live source is configured, import intentionally stays in CSV/Excel mode.
The `data_sources.py` module is prepared for future, traceable sources (for example official lottery pages with robust parsers and source logging).

### Update From Web (Manual Trigger)

You can run a manual web update via script (no scheduler required):

```powershell
tools\update_from_web.bat
```

Dedicated WestLotto launchers:

```powershell
tools\update_westlotto_csv.bat
tools\update_westlotto_zip.bat
```

By default, the updater uses this WestLotto CSV endpoint:

```text
https://www.westlotto.de/wlinfo/WL_InfoService?gruppe=ErgebnisDownload&client=wldl&jahr_von=2022&jahr_bis=2035&spielart=EJ&format=csv&weiter=weiter
```

You can override the URL once for the current shell session:

```powershell
$env:EJO_SOURCE_URL = "https://www.westlotto.de/westlotto-medien/zahlen-fakten/gewinnzahlendownload/eurojackpot.zip"
tools\update_from_web.bat
```

Or pass a custom URL directly:

```powershell
tools\update_from_web.bat "https://www.westlotto.de/westlotto-medien/zahlen-fakten/gewinnzahlendownload/eurojackpot.zip"
```

What the script does:

- always downloads current results
- only downloads old historical data if the combined dataset has no <=2021 draws yet
- merges sources into `data/raw/eurojackpot_combined.csv`
- runs `ingest` from the combined CSV
- runs `stats` (unless you use `-SkipStats` with the `.ps1` directly)
- removes temporary ZIP/extract files after processing
- keeps only the combined raw dataset and processed database CSV outputs
- writes logs to `reports/logs/update_from_web.log`

## Commands

- `python -m eurojackpotoracle ingest --source csv --file <pfad>`
  - imports CSV into the normalization/target schema
- `python -m eurojackpotoracle ingest --source excel --file <pfad>`
  - imports Excel into the normalization/target schema
- `python -m eurojackpotoracle stats`
  - computes metrics and generates CSV reports
- `python -m eurojackpotoracle suggest --count 10`
  - generates 10 valid ticket suggestions (multiple strategies, Rich tables)
- `python -m eurojackpotoracle suggest-one --strategy hybrid_score --candidates 1000`
  - generates exactly one ticket with the highest score from many candidates
- `python -m eurojackpotoracle suggest-one --strategy hybrid_score --candidates 1000 --ticket`
  - prints a readable ticket block format for manual entry
- `python -m eurojackpotoracle backtest`
  - simple walk-forward comparison against historical draws

## Generate a Single Ticket

For quick manual entry, strategy-specific batch files are provided. Each file generates many candidates internally and prints only the best single ticket.

Examples:

```powershell
tools\oracle_best_hybrid.bat
tools\oracle_best_all.bat
```

Notes:

- The printed ticket is a heuristic/statistical test suggestion, not a winning prediction.
- For more meaningful heuristics, import a real historical dataset first.

## Reports

Running `stats` creates, among others, the following files under `reports/`:

- `frequency_main.csv`
- `frequency_euro.csv`
- `frequency_by_month.csv`
- `frequency_by_year.csv`
- `frequency_by_weekday.csv`
- `pair_frequencies_main.csv`
- `oracle_suggestions.csv`

## Tests

```powershell
pytest
```

Or:

```powershell
tools\run_tests.bat
```

## Assumptions

- Eurojackpot ruleset: 5 out of 50, 2 out of 12
- `main_1..main_5` and `euro_1..euro_2` are always stored sorted
- Draw order (`*_draw_order_*`) remains empty when unknown
- Date format is always ISO `YYYY-MM-DD`
- No silent exceptions: errors are reported with clear messages

## Next Expansion Steps

- Robust live importer with source versioning and parser tests
- Extended backtesting (more metrics/prize class views)
- Feature store for further ML experiments
- Visualization (for example Streamlit or notebooks) as an additional learning module

<!-- markdownlint-disable MD033 -->

<br>
<br>

## Donate

<table align="center" width="100%" border="0" bgcolor:=#3f3f3f>
<tr align="center">
<td align="center">
If you prefer a one-time donation:

[![donate-Paypal](https://www.paypalobjects.com/en_US/i/btn/btn_donateCC_LG.gif)](https://paypal.me/FamilieRuhl)

</td>

<td align="center">
Become a patron by clicking this button (**greatly appreciated!**):

[![Become a patron](https://c5.patreon.com/external/logo/become_a_patron_button.png)](https://www.patreon.com/join/6555448/checkout?ru=undefined)

</td>
</tr>
</table>

<br>
<br>

<!-- markdownlint-enable MD033 -->