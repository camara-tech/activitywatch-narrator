"""Typer-based CLI entry point for aw-narrator."""

from __future__ import annotations

import asyncio
from datetime import date as date_type
from pathlib import Path
from typing import Annotated, Optional

import typer

from aw_narrator.cli import click_main
from aw_narrator.domain.checkpoints import CheckpointManager

app = typer.Typer(help="Generate narratives from ActivityWatch data using local LLMs.")


def _validate_positive(name: str, value: Optional[float]) -> None:
    if value is not None and value <= 0:
        raise typer.BadParameter(f"{name} must be positive")


def _validate_non_negative(name: str, value: Optional[float]) -> None:
    if value is not None and value < 0:
        raise typer.BadParameter(f"{name} must be non-negative")


def _handle_list_checkpoints() -> None:
    manager = CheckpointManager()
    runs = manager.list_runs()

    if not runs:
        typer.echo("No checkpoint runs found.")
        raise typer.Exit(code=0)

    typer.echo(f"Found {len(runs)} checkpoint run(s):\n")
    for run_id in sorted(runs, reverse=True):
        metadata = manager.load_metadata(run_id)
        if not metadata:
            continue

        typer.echo(f"  {run_id}")
        typer.echo(f"    Created: {metadata.created_at}")
        typer.echo(
            f"    Time range: {metadata.time_range_start} to {metadata.time_range_end}"
        )
        typer.echo(f"    Segments: {metadata.total_segments}")

        failed_segments = manager.get_failed_segments(run_id)
        if failed_segments:
            numbers = [checkpoint.segment_number for checkpoint in failed_segments]
            typer.echo(f"    ⚠️  Failed segments: {numbers}")
        typer.echo("")

    raise typer.Exit(code=0)


@app.command()
def main(  # noqa: PLR0913
        yesterday: bool = typer.Option(False, help="Generate narrative for yesterday"),
        days: Optional[int] = typer.Option(None, help="Generate narrative for last N days"),
        weeks: Optional[int] = typer.Option(None, help="Generate narrative for last N weeks"),
        day: Optional[str] = typer.Option(None, "--date", help="Narrative for specific date (YYYY-MM-DD)"),
        from_date: Optional[str] = typer.Option(
            None, "--from", help="Start date for custom range (YYYY-MM-DD)"
        ),
        to_date: Optional[str] = typer.Option(None, "--to", help="End date for custom range (YYYY-MM-DD)"),
        last_hours: Optional[int] = typer.Option(
            None, "--last-hours", help="Extract data from last N hours"
        ),
        hours: Optional[int] = typer.Option(None, "--hours", help="Alias for --last-hours"),
        last_minutes: Optional[int] = typer.Option(
            None, "--last-minutes", help="Extract data from last N minutes"
        ),
        segment_minutes: Optional[float] = typer.Option(
            None, "--segment-minutes", help="Custom segment duration in minutes"
        ),
        segment_hours: Optional[float] = typer.Option(
            None, "--segment-hours", help="Custom segment duration in hours"
        ),
        overlap_minutes: float = typer.Option(
            2.0, "--overlap-minutes", help="Overlap between segments in minutes"
        ),
        no_segmentation: bool = typer.Option(
            False, "--no-segmentation", help="Disable automatic segmentation"
        ),
        llm_provider: str = typer.Option(
            "simple", "--llm-provider", help="LLM provider: simple or lmstudio"
        ),
        lmstudio_url: str = typer.Option(
            "http://localhost:1234", "--lmstudio-url", help="LMStudio server URL"
        ),
        llm_timeout: float = typer.Option(
            60.0, "--llm-timeout", help="Timeout when contacting LLM provider"
        ),
        output: Optional[Path] = typer.Option(
            None, "--output", help="Save narrative to file instead of printing"
        ),
        resume: Optional[str] = typer.Option(
            None, "--resume", help="Resume from checkpoint run ID"
        ),
        list_checkpoints: bool = typer.Option(
            False, "--list-checkpoints", help="List available checkpoint runs"
        ),
        no_checkpoints: bool = typer.Option(
            False, "--no-checkpoints", help="Disable checkpoint saving"
        ),
) -> None:
    """Generate narratives from ActivityWatch data using Typer CLI."""

    for name, value in [
        ("--days", days),
        ("--weeks", weeks),
        ("--last-hours", last_hours),
        ("--hours", hours),
        ("--last-minutes", last_minutes),
        ("--segment-minutes", segment_minutes),
        ("--segment-hours", segment_hours),
        ("--llm-timeout", llm_timeout),
    ]:
        _validate_positive(name, value)

    _validate_non_negative("--overlap-minutes", overlap_minutes)

    if segment_minutes is not None and segment_hours is not None:
        raise typer.BadParameter("Cannot specify both --segment-hours and --segment-minutes")

    if no_segmentation and (
        segment_hours is not None
        or segment_minutes is not None
        or overlap_minutes != 2.0
    ):
        raise typer.BadParameter(
            "Cannot use custom segmentation options with --no-segmentation"
        )

    if hours is not None:
        last_hours = hours

    if weeks is not None:
        days = weeks * 7

    # Parse date strings to date objects
    day_parsed: Optional[date_type] = None
    from_date_parsed: Optional[date_type] = None
    to_date_parsed: Optional[date_type] = None
    
    if day is not None:
        try:
            day_parsed = date_type.fromisoformat(day)
            from_date_parsed = day_parsed
            to_date_parsed = day_parsed
        except ValueError:
            raise typer.BadParameter(f"Invalid date format for --date: {day}. Use YYYY-MM-DD")
    
    if from_date is not None:
        try:
            from_date_parsed = date_type.fromisoformat(from_date)
        except ValueError:
            raise typer.BadParameter(f"Invalid date format for --from: {from_date}. Use YYYY-MM-DD")
    
    if to_date is not None:
        try:
            to_date_parsed = date_type.fromisoformat(to_date)
        except ValueError:
            raise typer.BadParameter(f"Invalid date format for --to: {to_date}. Use YYYY-MM-DD")

    time_options = [
        yesterday,
        days,
        weeks,
        day,
        from_date,
        to_date,
        last_hours,
        last_minutes,
    ]
    time_option_count = sum(1 for option in time_options if option not in (None, False))

    if time_option_count > 1 and not (from_date and to_date and time_option_count == 2):
        raise typer.BadParameter(
            "Cannot specify multiple time range options simultaneously"
        )

    if list_checkpoints:
        _handle_list_checkpoints()

    if resume:
        exit_code = asyncio.run(
            click_main.async_resume(
                run_id=resume,
                llm_provider=llm_provider,
                lmstudio_url=lmstudio_url,
                llm_timeout=llm_timeout,
                output_file=str(output) if output else None,
            )
        )
        raise typer.Exit(code=exit_code)

    if segment_minutes is not None:
        segment_hours = segment_minutes / 60.0

    exit_code = asyncio.run(
        click_main.async_main(
            yesterday=yesterday,
            days=days,
            from_date=from_date_parsed,
            to_date=to_date_parsed,
            last_hours=last_hours,
            last_minutes=last_minutes,
            segment_hours=segment_hours,
            overlap_minutes=overlap_minutes,
            no_segmentation=no_segmentation,
            llm_provider=llm_provider,
            lmstudio_url=lmstudio_url,
            llm_timeout=llm_timeout,
            output_file=str(output) if output else None,
            enable_checkpoints=not no_checkpoints,
        )
    )

    raise typer.Exit(code=exit_code)


def run() -> None:
    app()


if __name__ == "__main__":
    run()
