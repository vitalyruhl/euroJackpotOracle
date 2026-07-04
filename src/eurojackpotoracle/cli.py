from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from eurojackpotoracle import config
from eurojackpotoracle.backtest import walk_forward_backtest
from eurojackpotoracle.ingest import ingest
from eurojackpotoracle.oracle import generate_suggestions
from eurojackpotoracle.reporting import write_oracle_suggestions_report, write_stats_reports
from eurojackpotoracle.stats import compute_all_statistics
from eurojackpotoracle.utils import ensure_project_dirs, load_draws_csv

app = typer.Typer(help="EuroJackpotOracle CLI")
console = Console()


def _render_suggestions(suggestions: list) -> None:
    table = Table(title="EuroJackpotOracle Suggestions")
    table.add_column("#", justify="right")
    table.add_column("Strategy")
    table.add_column("Main Numbers")
    table.add_column("Euro Numbers")
    table.add_column("Score", justify="right")
    table.add_column("Explanation")

    for idx, suggestion in enumerate(suggestions, start=1):
        table.add_row(
            str(idx),
            suggestion.strategy,
            ", ".join(str(n) for n in suggestion.main_numbers),
            ", ".join(str(n) for n in suggestion.euro_numbers),
            f"{suggestion.score:.2f}",
            suggestion.explanation,
        )

    console.print(table)


@app.command()
def mock() -> None:
    """Run end-to-end demo ingestion from mock sample data."""
    ensure_project_dirs()
    draws_df, long_df, report = ingest("mock")
    console.print(f"Mock ingest complete: {len(draws_df)} draws, {len(long_df)} long rows")
    console.print(
        f"Import report: rows_read={report['rows_read']}, valid_draws={report['valid_draws']}, "
        f"discarded_rows={report['discarded_rows']}"
    )
    console.print(f"Written: {config.DRAWS_CSV_PATH}")
    console.print(f"Written: {config.DRAW_NUMBERS_LONG_PATH}")


@app.command("ingest")
def ingest_cmd(
    source: str = typer.Option("mock", "--source", help="Source type: mock, csv or excel"),
    file: Path | None = typer.Option(None, "--file", help="Path for CSV source"),
) -> None:
    """Ingest draw data from selected source."""
    ensure_project_dirs()
    try:
        draws_df, long_df, report = ingest(source=source, file_path=file)
    except (FileNotFoundError, ValueError, ImportError) as exc:
        console.print(f"[red]Ingest failed:[/red] {exc}")
        raise typer.Exit(code=1)

    console.print(f"Ingest complete from source='{source}': {len(draws_df)} draws")
    console.print(f"Long table rows: {len(long_df)}")
    console.print(
        f"Import report: rows_read={report['rows_read']}, valid_draws={report['valid_draws']}, "
        f"discarded_rows={report['discarded_rows']}"
    )
    if report.get("errors_report"):
        console.print(f"Import errors report: {report['errors_report']}")


@app.command()
def stats() -> None:
    """Compute statistics and write reports."""
    draws_df = load_draws_csv()
    stats_bundle = compute_all_statistics(draws_df)
    written = write_stats_reports(stats_bundle)

    suggestions = generate_suggestions(draws_df, count=10, seed=config.DEFAULT_RANDOM_SEED)
    suggestions_report = write_oracle_suggestions_report(suggestions)

    summary = Table(title="Stats Summary")
    summary.add_column("Metric")
    summary.add_column("Value")
    summary.add_row("Draw Count", str(len(draws_df)))
    summary.add_row("Main Chi-Square", f"{stats_bundle['frequency_main']['chi_square'].iloc[0]:.4f}")
    summary.add_row("Euro Chi-Square", f"{stats_bundle['frequency_euro']['chi_square'].iloc[0]:.4f}")
    console.print(summary)

    console.print("Reports written:")
    for path in written:
        console.print(f" - {path}")
    console.print(f" - {suggestions_report}")


@app.command()
def suggest(count: int = typer.Option(10, "--count", min=1), seed: int = typer.Option(config.DEFAULT_RANDOM_SEED, "--seed")) -> None:
    """Generate heuristic suggestions."""
    draws_df = load_draws_csv()
    suggestions = generate_suggestions(draws_df, count=count, seed=seed)
    _render_suggestions(suggestions)


@app.command()
def backtest(
    min_train_size: int = typer.Option(5, "--min-train-size", min=3),
    suggestions_per_round: int = typer.Option(10, "--suggestions-per-round", min=1),
    seed: int = typer.Option(config.DEFAULT_RANDOM_SEED, "--seed"),
) -> None:
    """Run learning-oriented walk-forward backtest."""
    draws_df = load_draws_csv()
    result_df = walk_forward_backtest(
        draws_df,
        min_train_size=min_train_size,
        suggestions_per_round=suggestions_per_round,
        seed=seed,
    )

    table = Table(title="Backtest Summary (Learning Only)")
    table.add_column("strategy")
    table.add_column("rounds", justify="right")
    table.add_column("suggestions_evaluated", justify="right")
    table.add_column("avg_main_hits", justify="right")
    table.add_column("avg_euro_hits", justify="right")

    for row in result_df.itertuples(index=False):
        table.add_row(
            row.strategy,
            str(row.rounds),
            str(row.suggestions_evaluated),
            f"{row.avg_main_hits:.3f}",
            f"{row.avg_euro_hits:.3f}",
        )

    console.print("Hinweis: Backtesting bei Lotterie belegt keine Vorhersagekraft.")
    console.print(table)


if __name__ == "__main__":
    app()
