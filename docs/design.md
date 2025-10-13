# ActivityWatch Narrator - Design Document

## Project Overview

ActivityWatch Narrator is a Python CLI application that extracts activity data from ActivityWatch over a specified time period and feeds it into a local LLM (Ollama, LMStudio) to generate narrative summaries formatted as markdown. The application is designed with a core library architecture to support both CLI usage and future MCP (Model Context Protocol) server integration.

### Core Goals

- Extract ActivityWatch data for flexible time periods
- Generate human-readable narratives using local LLMs
- Support segmentation to manage LLM context windows
- Provide both CLI and programmatic interfaces
- Distribute as a Nix flake for reproducible builds
- Maintain simple, elegant, and well-tested internals

## Architecture

### Hybrid Async-Functional-Domain Design

We've chosen a hybrid approach combining three architectural patterns:

1. **Async-First**: Event-driven coordination with async streams for I/O operations
2. **Functional Programming**: Pure functions for business logic and data transformations
3. **Domain-Driven Design**: Clear domain boundaries with immutable models

### Project Structure

```
activitywatch-narrator/
├── src/
│   ├── aw_narrator/
│   │   ├── domain/
│   │   │   ├── events.py      # Domain events (ActivityExtracted, NarrativeGenerated)
│   │   │   ├── models.py      # Immutable domain models (Activity, TimeSegment, Narrative)
│   │   │   └── types.py       # Type definitions and protocols
│   │   ├── streams/
│   │   │   ├── extractors.py  # async generators: ActivityWatch -> Activity streams
│   │   │   ├── processors.py  # Pure functions: Activity -> ProcessedActivity
│   │   │   ├── generators.py  # async generators: ProcessedActivity -> Narrative
│   │   │   └── pipeline.py    # Async pipeline composition with functional transforms
│   │   ├── adapters/
│   │   │   ├── activitywatch.py  # External API adapter
│   │   │   └── llm.py            # LLM provider adapters (Ollama, LMStudio)
│   │   ├── core/
│   │   │   ├── coordinator.py    # Main async event coordinator
│   │   │   ├── functional.py     # Functional utilities (compose, pipe, curry)
│   │   │   └── effects.py        # Side effect management
│   │   └── cli/                  # Typer-based CLI interface
│   ├── tests/
│   ├── pyproject.toml
│   ├── flake.nix
│   └── README.md
```

### Design Principles

#### 1. Pure Function Core with Minimal Async Surface
- Keep majority of logic in pure, testable functions
- Async only at I/O boundaries (ActivityWatch API, LLM API)
- Functional composition for data transformations

#### 2. Dependency Injection with Protocols
```python
from typing import Protocol

class LLMProvider(Protocol):
    async def generate(self, prompt: str) -> str: ...

class ActivityExtractor(Protocol):
    async def extract(self, time_range: TimeRange) -> AsyncIterator[Activity]: ...
```

#### 3. Immutable Data Structures
```python
@dataclass(frozen=True)
class Activity:
    timestamp: datetime
    app: str
    title: str
    duration: timedelta
    
    def with_duration(self, new_duration: timedelta) -> 'Activity':
        return dataclass.replace(self, duration=new_duration)
```

#### 4. Exception-Based Error Handling
```python
# Using Python's idiomatic exception handling
try:
    activities = await extract_activities(time_range)
    narrative = await generate_narrative(activities)
except ActivityWatchError as e:
    logger.error(f"ActivityWatch connection failed: {e}")
    # Graceful degradation to mock data or user guidance
except LLMProviderError as e:
    logger.error(f"LLM provider failed: {e}")
    # Fallback to basic summary generation
```

**Note**: Using standard Python exceptions rather than functional Result types for simpler, more idiomatic error handling.

## Testing Strategy

### Three-Layer Testing Approach

#### Level 1: Pure Function Tests (Fast)
- Test all pure domain functions
- Property-based testing with Hypothesis
- 100% coverage of business logic
- No I/O dependencies

#### Level 2: Async Component Tests (Medium) 
- Test async generators and streams
- Mock external dependencies
- Test error handling and edge cases
- Verify async behavior

#### Level 3: Integration Tests (Slow)
- Test with real external dependencies
- End-to-end workflow validation
- Performance and reliability testing

### Testing Infrastructure

- **Property-Based Testing**: Hypothesis for testing invariants
- **Async Test Fixtures**: Reusable mocks and test data
- **Contract Testing**: Ensure all LLM providers behave consistently
- **Dependency Injection**: Easy mocking of external services

## CLI Interface Design

### Command Structure
```bash
aw-narrator [TIME_OPTIONS] [LLM_OPTIONS] [OUTPUT_OPTIONS] [PROCESSING_OPTIONS]
```

### Time Range Options
```bash
# Relative time (most common)
aw-narrator --hours 8                    # Last 8 hours
aw-narrator --days 7                     # Last 7 days  
aw-narrator --weeks 2                    # Last 2 weeks
aw-narrator --yesterday                  # Yesterday (00:00 to 23:59)
aw-narrator --today                      # Today so far (default)

# Absolute time
aw-narrator --from "2024-09-18 09:00" --to "2024-09-18 17:00"
aw-narrator --date 2024-09-18           # Entire day
aw-narrator --from "3 days ago" --to "1 day ago"  # Natural language

# Working hours only
aw-narrator --business-hours             # 9 AM - 5 PM on weekdays
aw-narrator --work-week                  # This work week (Mon-Fri)
```

### LLM Provider Configuration
```bash
# LLM provider selection (using --llm-provider to avoid confusion with model selection)
aw-narrator --llm-provider ollama        # Default: ollama at localhost:11434
aw-narrator --llm-provider lmstudio      # LMStudio at localhost:1234
aw-narrator --llm-provider ollama --model llama3.1
aw-narrator --llm-provider ollama --url http://192.168.1.100:11434

# Advanced LLM options
aw-narrator --max-tokens 8000
aw-narrator --temperature 0.7
aw-narrator --system-prompt "You are a productivity analyst..."
```

### Output & Format Options
```bash
# Output destinations
aw-narrator --output daily-summary.md   # Save to file
aw-narrator --output -                   # Output to stdout (default)
aw-narrator --output /path/to/reports/   # Save to directory with auto-naming

# Format options
aw-narrator --format markdown            # Default
aw-narrator --format json               # Structured output
aw-narrator --format html               # Rich HTML report
aw-narrator --template weekly-review    # Use predefined template

# Verbosity
aw-narrator --verbose                   # Show progress and debug info
aw-narrator --quiet                     # Minimal output
aw-narrator --progress                  # Show progress bar only
```

### Segmentation & Processing
```bash
# Control context window and segmentation
aw-narrator --segment-hours 2           # Break into 2-hour chunks
aw-narrator --overlap-minutes 15        # 15 min overlap between segments
aw-narrator --no-segmentation           # Process all at once (risky for large periods)

# Smart segmentation
aw-narrator --segment-by day            # One narrative per day
aw-narrator --segment-by session        # Break on long idle periods
aw-narrator --max-context 4000          # Limit tokens per segment
```

### Filtering & Focus
```bash
# Application filtering
aw-narrator --include-apps "vscode,firefox,terminal"
aw-narrator --exclude-apps "slack,spotify"
aw-narrator --work-apps-only            # Predefined work applications
aw-narrator --focus programming         # Predefined focus area

# Activity filtering  
aw-narrator --min-duration 30s          # Ignore activities < 30 seconds
aw-narrator --idle-threshold 5m         # Consider 5+ min gaps as idle
aw-narrator --exclude-idle              # Don't mention idle time
```

### Configuration File Support
```toml
# ~/.config/aw-narrator/config.toml
[llm]
provider = "ollama"
model = "llama3.1"
url = "http://localhost:11434"
max_tokens = 4000

[time]
segment_hours = 2
overlap_minutes = 15
business_hours = true

[output]
format = "markdown"
style = "professional"
template = "daily-summary"

[activitywatch]
url = "http://localhost:5600"
exclude_apps = ["spotify", "slack"]
min_duration = "30s"

[filtering]
work_apps = ["vscode", "terminal", "firefox", "obsidian"]
focus_areas = ["programming", "research", "writing"]
```

## Implementation Phases

### Phase 1: Core Library Foundation
1. Domain models and types
2. Pure transformation functions
3. Basic async stream infrastructure
4. Unit tests for pure functions

### Phase 2: External Integrations
1. ActivityWatch client adapter
2. LLM provider adapters (Ollama, LMStudio)
3. Async pipeline coordination
4. Integration tests

### Phase 3: CLI Interface  
1. Typer-based command interface (replaces manual parsing/Click prototype)
2. Configuration management via typed options
3. Output formatting
4. Progress reporting

**Note**: Earlier prototypes used manual `sys.argv` parsing and a Click-based interim CLI. The team is migrating to Typer for typed options and improved developer experience.

### Phase 4: Advanced Features
1. Smart segmentation strategies
2. Template system for narratives
3. Caching and performance optimization
4. Rich error handling and user feedback

### Phase 5: Distribution
1. Nix flake packaging
2. Documentation and examples
3. MCP server interface preparation

## Future Considerations

### MCP Server Integration
The core library design enables easy MCP server integration:
- Same domain models and business logic
- Async-first design maps well to MCP protocols
- Pure functions can be exposed as MCP tools
- Configuration system supports server deployment
- Initial server lives in `aw_narrator/mcp/server.py`, exposing ActivityWatch-backed tools via FastAPI/`FastMCP`
- CLI entry point (`python -m aw_narrator.mcp`) mounts the MCP server with uvicorn for local development

### Extensibility Points
- **LLM Providers**: Protocol-based design allows easy addition of new providers
- **Data Sources**: Not limited to ActivityWatch - can add other time-tracking sources
- **Output Formats**: Template system supports custom formats
- **Segmentation Strategies**: Pluggable segmentation algorithms
- **Narrative Styles**: Configurable prompt templates and generation parameters

### Performance Optimization
- **Parallel Processing**: Async design enables concurrent segment processing
- **Caching**: Activity data caching for repeated queries
- **Streaming**: Large datasets can be processed in streaming fashion
- **Memory Management**: Immutable data structures with efficient sharing

## Success Criteria

1. **Functionality**: Successfully generate coherent narratives from ActivityWatch data
2. **Performance**: Handle large time periods (weeks/months) efficiently
3. **Usability**: Intuitive CLI that works out-of-the-box for common cases
4. **Reliability**: Robust error handling and graceful degradation
5. **Maintainability**: Clean, well-tested code that's easy to extend
6. **Distribution**: Seamless installation and usage via Nix flake

---

*This design document captures the architectural decisions and implementation plan for ActivityWatch Narrator. It should be updated as the project evolves and new requirements emerge.*
