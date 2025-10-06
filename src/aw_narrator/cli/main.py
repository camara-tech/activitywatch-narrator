"""Main CLI entry point for aw-narrator."""

import asyncio
import sys
from datetime import datetime, timedelta

from aw_narrator.adapters.activitywatch import ActivityWatchClient
from aw_narrator.domain.models import Activity, TimeRange
from aw_narrator.streams.extractors import (
    extract_enriched_activities_from_aw,
)
from aw_narrator.streams.generators import generate_narrative_from_activities
from aw_narrator.streams.processors import create_today_time_range


def main() -> int | None:
    """Main entry point for the aw-narrator CLI."""
    # Parse segmentation arguments (for Story 3.2: Custom Segmentation Control)
    segment_hours = None
    overlap_minutes = 2  # Default overlap
    no_segmentation = "--no-segmentation" in sys.argv

    # Parse --segment-minutes
    if "--segment-minutes" in sys.argv:
        try:
            idx = sys.argv.index("--segment-minutes")
            segment_minutes_val = float(sys.argv[idx + 1])
            if segment_minutes_val <= 0:
                print("Error: --segment-minutes must be positive", file=sys.stderr)
                return 1
            segment_hours = segment_minutes_val / 60.0  # Convert to hours
        except IndexError:
            print("Error: --segment-minutes requires a number", file=sys.stderr)
            return 1
        except ValueError:
            print("Error: --segment-minutes must be a valid number", file=sys.stderr)
            return 1

    # Parse --segment-hours
    if "--segment-hours" in sys.argv:
        try:
            idx = sys.argv.index("--segment-hours")
            segment_hours = float(sys.argv[idx + 1])
            if segment_hours <= 0:
                print("Error: --segment-hours must be positive", file=sys.stderr)
                return 1
        except IndexError:
            print("Error: --segment-hours requires a number", file=sys.stderr)
            return 1
        except ValueError:
            print("Error: --segment-hours must be a valid number", file=sys.stderr)
            return 1

    # Parse --overlap-minutes
    if "--overlap-minutes" in sys.argv:
        try:
            idx = sys.argv.index("--overlap-minutes")
            overlap_minutes = float(sys.argv[idx + 1])
            if overlap_minutes < 0:
                print("Error: --overlap-minutes must be non-negative", file=sys.stderr)
                return 1
        except IndexError:
            print("Error: --overlap-minutes requires a number", file=sys.stderr)
            return 1
        except ValueError:
            print("Error: --overlap-minutes must be a valid number", file=sys.stderr)
            return 1

    # Validate segmentation arguments
    if "--segment-hours" in sys.argv and "--segment-minutes" in sys.argv:
        print(
            "Error: Cannot specify both --segment-hours and --segment-minutes",
            file=sys.stderr,
        )
        return 1

    if no_segmentation and (segment_hours or overlap_minutes != 2):
        print(
            "Error: Cannot use custom segmentation options with --no-segmentation",
            file=sys.stderr,
        )
        return 1

    # Parse remaining command line arguments manually (legacy)
    use_yesterday = "--yesterday" in sys.argv

    # Parse output file argument
    output_file = None
    if "--output" in sys.argv:
        try:
            idx = sys.argv.index("--output")
            output_file = sys.argv[idx + 1]
        except IndexError:
            print("Error: --output requires a filename", file=sys.stderr)
            return 1

    # Parse date range arguments
    from_date = None
    to_date = None
    if "--from" in sys.argv:
        try:
            idx = sys.argv.index("--from")
            from_date = sys.argv[idx + 1]
        except IndexError:
            print("Error: --from requires a date (YYYY-MM-DD format)", file=sys.stderr)
            return 1

    if "--to" in sys.argv:
        try:
            idx = sys.argv.index("--to")
            to_date = sys.argv[idx + 1]
        except IndexError:
            print("Error: --to requires a date (YYYY-MM-DD format)", file=sys.stderr)
            return 1

    # Parse --days argument
    days_count = None
    if "--days" in sys.argv:
        try:
            idx = sys.argv.index("--days")
            days_str = sys.argv[idx + 1]
            days_count = int(days_str)
            if days_count <= 0:
                print("Error: --days must be a positive integer", file=sys.stderr)
                return 1
        except IndexError:
            print("Error: --days requires a number", file=sys.stderr)
            return 1
        except ValueError:
            print("Error: --days must be a valid integer", file=sys.stderr)
            return 1

    # Parse --weeks argument
    if "--weeks" in sys.argv:
        try:
            idx = sys.argv.index("--weeks")
            weeks_count = int(sys.argv[idx + 1])
            if weeks_count <= 0:
                print("Error: --weeks must be a positive integer", file=sys.stderr)
                return 1
            days_count = weeks_count * 7  # Convert weeks to days
        except IndexError:
            print("Error: --weeks requires a number", file=sys.stderr)
            return 1
        except ValueError:
            print("Error: --weeks must be a valid integer", file=sys.stderr)
            return 1

    # Parse --date argument (single date)
    single_date = None
    if "--date" in sys.argv:
        try:
            idx = sys.argv.index("--date")
            single_date = sys.argv[idx + 1]
            # Validate date format
            from datetime import datetime as dt

            dt.strptime(single_date, "%Y-%m-%d")
            # Convert to from/to range for that day
            from_date = single_date
            to_date = single_date
        except IndexError:
            print("Error: --date requires a date (YYYY-MM-DD format)", file=sys.stderr)
            return 1
        except ValueError:
            print("Error: --date must be in YYYY-MM-DD format", file=sys.stderr)
            return 1

    # Validate date formats early if both are provided
    if from_date and to_date:
        try:
            from datetime import datetime as dt

            start_dt = dt.strptime(from_date, "%Y-%m-%d")
            end_dt = dt.strptime(to_date, "%Y-%m-%d")

            # Validate date order (allow automatic correction)
            if start_dt > end_dt:
                print(
                    f"Warning: 'from' date ({from_date}) is after 'to' date ({to_date}), swapping dates"
                )
                from_date, to_date = to_date, from_date

        except ValueError as e:
            print(
                f"Error: Invalid date format. Please use YYYY-MM-DD format. {e}",
                file=sys.stderr,
            )
            return 1
    elif from_date and not to_date:
        print("Error: --from requires --to to specify a date range", file=sys.stderr)
        return 1
    elif to_date and not from_date:
        print("Error: --to requires --from to specify a date range", file=sys.stderr)
        return 1

    # Parse LLM provider arguments
    llm_provider = "mock"  # Default
    lmstudio_url = "http://localhost:1234"  # Default

    if "--llm-provider" in sys.argv:
        try:
            idx = sys.argv.index("--llm-provider")
            llm_provider = sys.argv[idx + 1]
        except IndexError:
            llm_provider = "mock"

    if "--lmstudio-url" in sys.argv:
        try:
            idx = sys.argv.index("--lmstudio-url")
            lmstudio_url = sys.argv[idx + 1]
        except IndexError:
            pass  # Keep default

    # Parse time range arguments
    hours = None
    minutes = None
    if "--last-hours" in sys.argv:
        try:
            idx = sys.argv.index("--last-hours")
            hours = int(sys.argv[idx + 1])
        except (IndexError, ValueError):
            hours = 6  # Default
    elif "--hours" in sys.argv:
        # Shorthand for --last-hours
        try:
            idx = sys.argv.index("--hours")
            hours = int(sys.argv[idx + 1])
        except (IndexError, ValueError):
            hours = 6  # Default
    elif "--last-minutes" in sys.argv:
        try:
            idx = sys.argv.index("--last-minutes")
            minutes = int(sys.argv[idx + 1])
        except (IndexError, ValueError):
            minutes = 60  # Default

    # Simple argument parsing for basic help support
    if len(sys.argv) > 1 and sys.argv[1] in ["--help", "-h"]:
        print_help()
        return 0

    if len(sys.argv) > 1 and sys.argv[1] in ["--version", "-V"]:
        print("aw-narrator version 0.1.0")
        return 0

    # Generate a narrative
    print("aw-narrator: ActivityWatch Narrator CLI")

    if days_count:
        if days_count == 1:
            print("Generating narrative for 1 day of activities...")
        else:
            print(f"Generating narrative for {days_count} days of activities...")
            print("Note: Large time periods will be automatically segmented")
    elif from_date and to_date:
        print(f"Generating narrative from {from_date} to {to_date}")
    elif use_yesterday:
        print("Generating narrative for yesterday's activities...")
    else:
        print("Generating narrative for today's activities...")

    print("Connecting to ActivityWatch server...")

    # LLM provider info
    if llm_provider == "lmstudio":
        print(f"Using LMStudio as LLM provider ({lmstudio_url})")
    else:
        print("Using mock LLM provider (for demonstration)")
    print()

    try:
        # Always try to extract real data from ActivityWatch
        activities = asyncio.run(
            extract_real_activities(
                hours, minutes, use_yesterday, from_date, to_date, days_count
            )
        )

        # Create the appropriate LLM provider using factory pattern
        from aw_narrator.adapters.llm_factory import LLMProviderFactory

        try:
            if llm_provider == "lmstudio":
                llm = LLMProviderFactory.create("lmstudio", base_url=lmstudio_url)
            else:
                llm = LLMProviderFactory.create("simple")
        except ValueError as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1

        # Generate narrative using selected LLM provider (with custom segmentation control)
        should_segment = False
        time_range_for_narrative = None

        # Determine if we should use segmentation
        if no_segmentation:
            # Explicitly disabled segmentation
            should_segment = False
        elif segment_hours:
            # Custom segmentation requested
            should_segment = True
        elif days_count and days_count > 2:
            # Auto-segmentation for large periods (existing logic)
            should_segment = True

        if should_segment:
            # Use segmented narrative generation
            from aw_narrator.streams.segmented_narrative import (
                generate_segmented_narrative,
            )

            # Create time range for segmented processing
            now = datetime.now()
            if days_count:
                time_range_for_narrative = TimeRange(
                    start=now - timedelta(days=days_count), end=now
                )
            elif use_yesterday:
                yesterday = now.replace(
                    hour=0, minute=0, second=0, microsecond=0
                ) - timedelta(days=1)
                time_range_for_narrative = TimeRange(
                    start=yesterday, end=yesterday + timedelta(days=1)
                )
            elif from_date and to_date:
                from datetime import datetime as dt

                start_dt = dt.strptime(from_date, "%Y-%m-%d")
                end_dt = dt.strptime(to_date, "%Y-%m-%d") + timedelta(
                    days=1
                )  # Include end day
                time_range_for_narrative = TimeRange(start=start_dt, end=end_dt)
            else:
                # Today
                today = now.replace(hour=0, minute=0, second=0, microsecond=0)
                time_range_for_narrative = TimeRange(start=today, end=now)

            # Pass custom segmentation parameters
            narrative, _ = asyncio.run(
                generate_segmented_narrative(
                    activities,
                    time_range_for_narrative,
                    llm,
                    custom_segment_hours=segment_hours,
                    custom_overlap_minutes=overlap_minutes,
                )
            )
        else:
            # Use standard generation for smaller datasets
            narrative = asyncio.run(generate_narrative_from_activities(activities, llm))

        # Output the narrative
        narrative_text = narrative.to_markdown()

        if output_file:
            # Save to file
            from pathlib import Path

            output_path = Path(output_file)

            # Create parent directories if they don't exist
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # Write the narrative to file
            output_path.write_text(narrative_text, encoding="utf-8")

            print(f"Narrative saved to: {output_path}")
        else:
            # Print to console
            print(narrative_text)

        print()

        print(
            f"Generated narrative from {len(activities)} activities from ActivityWatch"
        )
        print(f"Applications covered: {', '.join(sorted(narrative.metadata))}")

        return 0

    except Exception as e:
        print(f"Error generating narrative: {e}", file=sys.stderr)
        return 1


async def extract_real_activities(
    hours: int | None,
    minutes: int | None,
    use_yesterday: bool = False,
    from_date: str | None = None,
    to_date: str | None = None,
    days_count: int | None = None,
) -> list[Activity]:
    """Extract real activities from ActivityWatch.

    Args:
        hours: Number of hours back to extract (if specified)
        minutes: Number of minutes back to extract (if specified)

    Returns:
        List of Activity objects from ActivityWatch
    """
    # Create ActivityWatch client
    client = ActivityWatchClient()

    # Check if server is available
    if not await client.is_server_available():
        print("⚠️  ActivityWatch server not available at localhost:5600")
        print("   Please ensure ActivityWatch is running and try again.")
        print("   For installation: https://activitywatch.net/")
        return []

    # Determine time range
    now = datetime.now()
    if days_count:
        # Multi-day range: N days back from today
        start_time = now - timedelta(days=days_count)
        start_time = start_time.replace(hour=0, minute=0, second=0, microsecond=0)
        end_time = now.replace(hour=23, minute=59, second=59, microsecond=999999)
        print(f"Extracting activities for the last {days_count} days")
    elif from_date and to_date:
        # Custom date range
        try:
            from datetime import datetime as dt

            start_time = dt.strptime(from_date, "%Y-%m-%d").replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            end_time = dt.strptime(to_date, "%Y-%m-%d").replace(
                hour=23, minute=59, second=59, microsecond=999999
            )

            # Validate date order
            if start_time > end_time:
                print("Warning: 'from' date is after 'to' date, swapping dates")
                start_time, end_time = end_time, start_time

            print(f"Extracting activities from {from_date} to {to_date}")

        except ValueError as e:
            raise ValueError(
                f"Invalid date format. Please use YYYY-MM-DD format. Error: {e}"
            )
    elif use_yesterday:
        # Yesterday: 00:00 to 23:59 of the previous day
        yesterday = now - timedelta(days=1)
        start_time = yesterday.replace(hour=0, minute=0, second=0, microsecond=0)
        end_time = yesterday.replace(hour=23, minute=59, second=59, microsecond=999999)
        print("Extracting activities for yesterday (00:00 to 23:59)")
    elif hours is not None:
        start_time = now - timedelta(hours=hours)
        end_time = now
        print(f"Extracting activities from last {hours} hours")
    elif minutes is not None:
        start_time = now - timedelta(minutes=minutes)
        end_time = now
        print(f"Extracting activities from last {minutes} minutes")
    else:
        # Default to today
        time_range = create_today_time_range(now)
        start_time = time_range.start
        end_time = now
        print("Extracting activities for today")

    time_range = TimeRange(start=start_time, end=end_time)

    # Extract activities from all available buckets with intelligent merging
    activities = await extract_enriched_activities_from_aw(client, time_range)

    if not activities:
        print("No activities found in the specified time range")
    else:
        print(f"Found {len(activities)} activities")

    return activities


def print_help() -> None:
    """Print help information."""
    print("Usage: aw-narrator [OPTIONS]")
    print("")
    print("Generate narrative summaries from ActivityWatch data using local LLMs.")
    print("By default, generates a narrative for today's activities.")
    print("")
    print("Time Range Options:")
    print("  --yesterday           Generate narrative for yesterday (00:00 to 23:59)")
    print(
        "  --days N              Generate narrative for last N days (with automatic segmentation)"
    )
    print(
        "  --weeks N             Generate narrative for last N weeks (automatic segmentation)"
    )
    print("  --date YYYY-MM-DD     Generate narrative for a specific date")
    print("  --from YYYY-MM-DD     Start date for custom date range")
    print("  --to YYYY-MM-DD       End date for custom date range")
    print("  --last-hours N        Extract data from last N hours")
    print("  --hours N             Shorthand for --last-hours N")
    print("  --last-minutes N      Extract data from last N minutes")
    print("")
    print("LLM Provider Options:")
    print("  --llm-provider TYPE   LLM provider: 'mock' or 'lmstudio' (default: mock)")
    print(
        "  --lmstudio-url URL    LMStudio server URL (default: http://localhost:1234)"
    )
    print("")
    print("Segmentation Options:")
    print(
        "  --segment-minutes N   Custom segment duration in minutes (e.g., 30 for 30-min segments)"
    )
    print(
        "  --segment-hours N     Custom segment duration in hours (e.g., 2 for 2-hour segments)"
    )
    print("  --overlap-minutes N   Overlap between segments in minutes (default: 2)")
    print(
        "  --no-segmentation    Disable automatic segmentation for large time periods"
    )
    print("")
    print("Output Options:")
    print(
        "  --output FILENAME     Save narrative to file instead of printing to console"
    )
    print("")
    print("General Options:")
    print("  --help, -h            Show this help message and exit")
    print("  --version, -V         Show version and exit")
    print("")
    print("Examples:")
    print("  aw-narrator                                    # Today's activities")
    print("  aw-narrator --yesterday                        # Yesterday's activities")
    print("  aw-narrator --hours 6                          # Last 6 hours")
    print(
        "  aw-narrator --days 7                           # Last 7 days (auto-segmented)"
    )
    print(
        "  aw-narrator --weeks 2                          # Last 2 weeks (auto-segmented)"
    )
    print("  aw-narrator --date 2024-09-20                  # Specific date")
    print(
        "  aw-narrator --yesterday --segment-minutes 30   # Yesterday in 30-minute segments"
    )
    print("  aw-narrator --from 2024-09-15 --to 2024-09-18 # Custom date range")
    print("  aw-narrator --output report.md                 # Save to file")
    print("  aw-narrator --llm-provider lmstudio            # Use AI narratives")
    print(
        "  aw-narrator --weeks 4 --segment-hours 8 --llm-provider lmstudio --output monthly.md"
    )


if __name__ == "__main__":
    sys.exit(main() or 0)
