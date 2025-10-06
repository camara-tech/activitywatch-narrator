"""Click-based CLI for aw-narrator."""

import asyncio
import sys
from datetime import datetime, timedelta
from pathlib import Path

import click

from aw_narrator.adapters.activitywatch import ActivityWatchClient
from aw_narrator.adapters.llm_factory import LLMProviderFactory
from aw_narrator.domain.models import Activity, TimeRange
from aw_narrator.streams.extractors import (
    extract_enriched_activities_from_aw,
)
from aw_narrator.streams.generators import generate_narrative_from_activities
from aw_narrator.streams.processors import create_today_time_range
from aw_narrator.streams.segmented_narrative import generate_segmented_narrative


def validate_date(ctx, param, value):
    """Validate date format YYYY-MM-DD."""
    if value is None:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise click.BadParameter("Date must be in YYYY-MM-DD format")


def validate_positive_number(ctx, param, value):
    """Validate that number is positive."""
    if value is not None and value <= 0:
        raise click.BadParameter(f"{param.name} must be positive")
    return value


def validate_non_negative_number(ctx, param, value):
    """Validate that number is non-negative."""
    if value is not None and value < 0:
        raise click.BadParameter(f"{param.name} must be non-negative")
    return value


@click.command()
@click.version_option(version="0.1.0", prog_name="aw-narrator")

# Time Range Options
@click.option(
    "--yesterday",
    is_flag=True,
    help="Generate narrative for yesterday (00:00 to 23:59)",
)
@click.option(
    "--days",
    type=int,
    callback=validate_positive_number,
    help="Generate narrative for last N days (with automatic segmentation)",
)
@click.option(
    "--weeks",
    type=int,
    callback=validate_positive_number,
    help="Generate narrative for last N weeks (automatic segmentation)",
)
@click.option(
    "--date",
    callback=validate_date,
    help="Generate narrative for a specific date (YYYY-MM-DD)",
)
@click.option(
    "--from",
    "from_date",
    callback=validate_date,
    help="Start date for custom date range (YYYY-MM-DD)",
)
@click.option(
    "--to",
    "to_date",
    callback=validate_date,
    help="End date for custom date range (YYYY-MM-DD)",
)
@click.option(
    "--last-hours",
    type=int,
    callback=validate_positive_number,
    help="Extract data from last N hours",
)
@click.option(
    "--hours",
    type=int,
    callback=validate_positive_number,
    help="Shorthand for --last-hours N",
)
@click.option(
    "--last-minutes",
    type=int,
    callback=validate_positive_number,
    help="Extract data from last N minutes",
)

# Segmentation Options
@click.option(
    "--segment-minutes",
    type=float,
    callback=validate_positive_number,
    help="Custom segment duration in minutes (e.g., 30 for 30-min segments)",
)
@click.option(
    "--segment-hours",
    type=float,
    callback=validate_positive_number,
    help="Custom segment duration in hours (e.g., 2 for 2-hour segments)",
)
@click.option(
    "--overlap-minutes",
    type=float,
    default=2,
    callback=validate_non_negative_number,
    help="Overlap between segments in minutes (default: 2)",
)
@click.option(
    "--no-segmentation",
    is_flag=True,
    help="Disable automatic segmentation for large time periods",
)

# LLM Options
@click.option(
    "--llm-provider",
    type=click.Choice(["simple", "lmstudio"]),
    default="simple",
    help="LLM provider: simple or lmstudio (default: simple)",
)
@click.option(
    "--lmstudio-url",
    default="http://localhost:1234",
    help="LMStudio server URL (default: http://localhost:1234)",
)
@click.option(
    "--llm-timeout",
    type=float,
    default=60.0,
    callback=validate_positive_number,
    help="Timeout in seconds when contacting LLM provider (default: 60)",
)

# Output Options
@click.option(
    "--output",
    type=click.Path(),
    help="Save narrative to file instead of printing to console",
)
# Checkpoint Options
@click.option(
    "--resume",
    type=str,
    help="Resume from a checkpoint run ID, regenerating only failed segments",
)
@click.option(
    "--list-checkpoints",
    is_flag=True,
    help="List all available checkpoint runs",
)
@click.option(
    "--no-checkpoints",
    is_flag=True,
    help="Disable checkpoint saving (not recommended for long runs)",
)
def main(
    yesterday: bool,
    days: int | None,
    weeks: int | None,
    date: datetime | None,
    from_date: datetime | None,
    to_date: datetime | None,
    last_hours: int | None,
    hours: int | None,
    last_minutes: int | None,
    segment_minutes: float | None,
    segment_hours: float | None,
    overlap_minutes: float,
    no_segmentation: bool,
    llm_provider: str,
    lmstudio_url: str,
    llm_timeout: float,
    output: str | None,
    resume: str | None,
    list_checkpoints: bool,
    no_checkpoints: bool,
):
    """Generate narrative summaries from ActivityWatch data using local LLMs.

    By default, generates a narrative for today's activities.
    """

    # Handle --list-checkpoints
    if list_checkpoints:
        from aw_narrator.domain.checkpoints import CheckpointManager

        checkpoint_manager = CheckpointManager()
        runs = checkpoint_manager.list_runs()
        
        if not runs:
            click.echo("No checkpoint runs found.")
            return 0
        
        click.echo(f"Found {len(runs)} checkpoint run(s):\n")
        for run_id in sorted(runs, reverse=True):
            metadata = checkpoint_manager.load_metadata(run_id)
            if metadata:
                click.echo(f"  {run_id}")
                click.echo(f"    Created: {metadata.created_at}")
                click.echo(f"    Time range: {metadata.time_range_start} to {metadata.time_range_end}")
                click.echo(f"    Segments: {metadata.total_segments}")
                
                # Show failed segments if any
                failed = checkpoint_manager.get_failed_segments(run_id)
                if failed:
                    click.echo(f"    ⚠️  Failed segments: {[cp.segment_number for cp in failed]}")
                click.echo()
        
        return 0

    # Handle --resume
    if resume:
        return asyncio.run(
            async_resume(
                run_id=resume,
                llm_provider=llm_provider,
                lmstudio_url=lmstudio_url,
                llm_timeout=llm_timeout,
                output_file=output,
            )
        )

    # Validation: conflicting segment options
    if segment_hours is not None and segment_minutes is not None:
        raise click.ClickException(
            "Cannot specify both --segment-hours and --segment-minutes"
        )

    # Validation: segmentation with --no-segmentation
    if no_segmentation and (segment_hours or segment_minutes or overlap_minutes != 2):
        raise click.ClickException(
            "Cannot use custom segmentation options with --no-segmentation"
        )

    # Validation: conflicting time options
    time_options = [
        yesterday,
        days,
        weeks,
        date,
        from_date,
        to_date,
        last_hours,
        hours,
        last_minutes,
    ]
    time_options_count = sum(
        1 for opt in time_options if opt is not None and opt is not False
    )

    if time_options_count > 1 and not (from_date and to_date):
        # Allow --from and --to together, but not other combinations
        if not (from_date and to_date and time_options_count == 2):
            raise click.ClickException(
                "Cannot specify multiple time range options simultaneously"
            )

    # Convert weeks to days
    if weeks:
        days = weeks * 7

    # Convert --date to --from/--to range
    if date:
        from_date = date
        to_date = date

    # Convert segment minutes to hours
    if segment_minutes:
        segment_hours = segment_minutes / 60.0

    # Use hours shorthand
    if hours:
        last_hours = hours

    # Run the async main logic
    try:
        return asyncio.run(
            async_main(
                yesterday=yesterday,
                days=days,
                from_date=from_date,
                to_date=to_date,
                last_hours=last_hours,
                last_minutes=last_minutes,
                segment_hours=segment_hours,
                overlap_minutes=overlap_minutes,
                no_segmentation=no_segmentation,
                llm_provider=llm_provider,
                lmstudio_url=lmstudio_url,
                llm_timeout=llm_timeout,
                output_file=output,
                enable_checkpoints=not no_checkpoints,
            )
        )
    except KeyboardInterrupt:
        click.echo("Operation cancelled by user", err=True)
        return 1
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        return 1


async def async_resume(
    run_id: str,
    llm_provider: str,
    lmstudio_url: str,
    llm_timeout: float,
    output_file: str | None,
) -> int:
    """Resume from a checkpoint run."""
    from aw_narrator.streams.segmented_narrative import resume_from_checkpoints

    click.echo("aw-narrator: Resuming from checkpoint")
    click.echo()

    # Create LLM provider
    try:
        if llm_provider == "lmstudio":
            llm = LLMProviderFactory.create(
                "lmstudio", base_url=lmstudio_url, timeout=llm_timeout
            )
            click.echo(f"Using LMStudio as LLM provider ({lmstudio_url})")
        else:
            llm = LLMProviderFactory.create("simple")
            click.echo("Using simple LLM provider (for demonstration)")
        click.echo()
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        return 1

    try:
        narrative, regenerated = await resume_from_checkpoints(run_id, llm)

        # Output results
        if output_file:
            Path(output_file).write_text(narrative.text)
            click.echo(f"\nNarrative saved to {output_file}")
        else:
            click.echo("\n" + narrative.text)

        if regenerated:
            click.echo(f"\n✓ Successfully regenerated {len(regenerated)} segment(s)")
        else:
            click.echo("\n✓ All segments were already complete")

        return 0

    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        return 1
    except Exception as e:
        click.echo(f"Error resuming from checkpoint: {e}", err=True)
        return 1


async def async_main(
    yesterday: bool,
    days: int | None,
    from_date: datetime | None,
    to_date: datetime | None,
    last_hours: int | None,
    last_minutes: int | None,
    segment_hours: float | None,
    overlap_minutes: float,
    no_segmentation: bool,
    llm_provider: str,
    lmstudio_url: str,
    llm_timeout: float,
    output_file: str | None,
    enable_checkpoints: bool = True,
) -> int:
    """Async main logic."""

    # Print header
    click.echo("aw-narrator: ActivityWatch Narrator CLI")

    # Determine narrative scope
    if yesterday:
        click.echo("Generating narrative for yesterday's activities...")
    elif days:
        click.echo(f"Generating narrative for {days} days of activities...")
        if days > 2:
            click.echo("Note: Large time periods will be automatically segmented")
    elif from_date and to_date:
        click.echo(f"Generating narrative from {from_date} to {to_date}")
    elif last_hours or last_minutes:
        click.echo("Generating narrative for today's activities...")
    else:
        click.echo("Generating narrative for today's activities...")

    click.echo("Connecting to ActivityWatch server...")

    # Show LLM provider info
    if llm_provider == "lmstudio":
        click.echo(f"Using LMStudio as LLM provider ({lmstudio_url})")
    else:
        click.echo("Using simple LLM provider (for demonstration)")
    click.echo()

    try:
        # Extract activities
        activities = await extract_real_activities(
            last_hours, last_minutes, yesterday, from_date, to_date, days
        )

        # Create LLM provider
        try:
            if llm_provider == "lmstudio":
                llm = LLMProviderFactory.create(
                    "lmstudio", base_url=lmstudio_url, timeout=llm_timeout
                )
            else:
                llm = LLMProviderFactory.create("simple")
        except ValueError as e:
            click.echo(f"Error: {e}", err=True)
            return 1

        # Determine segmentation strategy
        should_segment = False
        time_range_for_narrative = None

        if no_segmentation:
            should_segment = False
        elif segment_hours or (days and days > 2):
            should_segment = True

        # Generate narrative
        run_id = None
        if should_segment:
            # Create time range for segmentation
            if yesterday:
                now = datetime.now()
                yesterday_date = now - timedelta(days=1)
                start_time = yesterday_date.replace(
                    hour=0, minute=0, second=0, microsecond=0
                )
                end_time = yesterday_date.replace(
                    hour=23, minute=59, second=59, microsecond=999999
                )
                time_range_for_narrative = TimeRange(start=start_time, end=end_time)
            elif from_date and to_date:
                start_time = datetime.combine(from_date, datetime.min.time())
                end_time = datetime.combine(to_date, datetime.max.time())
                time_range_for_narrative = TimeRange(start=start_time, end=end_time)
            elif days:
                now = datetime.now()
                start_time = now - timedelta(days=days)
                time_range_for_narrative = TimeRange(start=start_time, end=now)
            else:
                time_range_for_narrative = create_today_time_range(datetime.now())

            narrative, run_id = await generate_segmented_narrative(
                activities,
                time_range_for_narrative,
                llm,
                custom_segment_hours=segment_hours,
                custom_overlap_minutes=overlap_minutes,
                enable_checkpoints=enable_checkpoints,
            )
        else:
            narrative = await generate_narrative_from_activities(activities, llm)

        # Output results
        if output_file:
            Path(output_file).write_text(narrative.text)
            click.echo(f"Narrative saved to {output_file}")
        else:
            click.echo(narrative.text)

        # Show summary
        click.echo(
            f"\nGenerated narrative from {len(activities)} activities from ActivityWatch"
        )

        # Show application coverage
        apps = sorted(set(activity.app for activity in activities))
        if apps:
            apps_str = ", ".join(apps)
            click.echo(f"Applications covered: {apps_str}")

        return 0

    except Exception as e:
        click.echo(f"Error generating narrative: {e}", err=True)
        return 1


# Copied from main.py - we'll refactor later to avoid duplication
async def extract_real_activities(
    hours: int | None,
    minutes: int | None,
    use_yesterday: bool = False,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
    days_count: int | None = None,
) -> list[Activity]:
    """Extract real activities from ActivityWatch."""

    client = ActivityWatchClient()

    # Check if server is available (no explicit connect method on client)
    if not await client.is_server_available():
        click.echo(
            "Warning: ActivityWatch server not available at localhost:5600",
            err=True,
        )
        return []

    now = datetime.now()

    if from_date and to_date:
        start_time = datetime.combine(from_date, datetime.min.time())
        end_time = datetime.combine(to_date, datetime.max.time())
        click.echo(f"Extracting activities from {from_date} to {to_date}")
    elif days_count:
        start_time = now - timedelta(days=days_count)
        end_time = now
        click.echo(f"Extracting activities for the last {days_count} days")
    elif use_yesterday:
        yesterday = now - timedelta(days=1)
        start_time = yesterday.replace(hour=0, minute=0, second=0, microsecond=0)
        end_time = yesterday.replace(hour=23, minute=59, second=59, microsecond=999999)
        click.echo("Extracting activities for yesterday (00:00 to 23:59)")
    elif hours is not None:
        start_time = now - timedelta(hours=hours)
        end_time = now
        click.echo(f"Extracting activities from last {hours} hours")
    elif minutes is not None:
        start_time = now - timedelta(minutes=minutes)
        end_time = now
        click.echo(f"Extracting activities from last {minutes} minutes")
    else:
        # Default: today's activities
        time_range = create_today_time_range(datetime.now())
        start_time = time_range.start
        end_time = time_range.end
        click.echo("Extracting activities for today")

    time_range = TimeRange(start=start_time, end=end_time)

    # Use multi-bucket extraction for richer data
    activities = await extract_enriched_activities_from_aw(client, time_range)

    if not activities:
        click.echo("No activities found in the specified time range")
    else:
        click.echo(f"Found {len(activities)} activities")

    return activities


if __name__ == "__main__":
    sys.exit(main())
