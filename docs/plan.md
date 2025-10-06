# ActivityWatch Narrator - User Stories & Acceptance Criteria

## 🎯 Current Status Summary

**🎉 MVP COMPLETE: 6/6 Complete (100%) 🎉**
- ✅ Story 1.1: Basic narrative generation  
- ✅ Story 1.2: Yesterday functionality
- ✅ Story 1.3: Custom date ranges **← COMPLETED!**
- ✅ Story 2.1: LMStudio integration
- ✅ Story 5.1: File output
- ✅ Story 8.1, 8.2: Error handling

**🚀 MVP ACHIEVED!** All core acceptance criteria successfully implemented with full TDD coverage.

**Next Phase**: Optional enhancements like Story 3.1 (Basic segmentation) or additional features.

---

## User Personas

- **Daily User**: Developer/knowledge worker who wants quick daily summaries
- **Weekly Reviewer**: Manager/team lead who needs weekly productivity insights  
- **Researcher**: Data-driven user who wants to analyze work patterns over time
- **Power User**: Advanced user who needs custom configurations and integrations

---

## Epic 1: Basic Time-Based Narrative Generation

### Story 1.1: Generate Today's Activity Summary ✅ COMPLETED
**As a** Daily User  
**I want to** generate a narrative summary of today's activities  
**So that** I can review what I accomplished and prepare for tomorrow  

#### Acceptance Criteria:
```gherkin
Given I have ActivityWatch running and collecting data
When I run `aw-narrator` with no arguments
Then I should get a markdown narrative of today's activities
And the narrative should include time spent on different applications
And the narrative should be written in a coherent, human-readable format
And the process should complete in under 30 seconds for a typical day
```

**Status**: ✅ IMPLEMENTED - All acceptance criteria met. Works with both mock and LMStudio LLM providers.

### Story 1.2: Generate Yesterday's Activity Summary ✅ COMPLETED
**As a** Daily User  
**I want to** generate a narrative for yesterday's work  
**So that** I can create daily standup reports or personal reflections  

#### Acceptance Criteria:
```gherkin
Given I have ActivityWatch data for yesterday
When I run `aw-narrator --yesterday`
Then I should get a complete narrative covering yesterday from 00:00 to 23:59
And the narrative should exclude periods of inactivity longer than 10 minutes by default
And the output should be formatted as clean markdown
```

**Status**: ✅ IMPLEMENTED - All acceptance criteria met with `--yesterday` flag functionality.

### Story 1.3: Generate Custom Date Range Summary ✅ COMPLETED
**As a** Weekly Reviewer  
**I want to** generate narratives for specific date ranges  
**So that** I can create weekly reports and analyze specific periods  

#### Acceptance Criteria:
```gherkin
Given I have ActivityWatch data for the specified time range
When I run `aw-narrator --from "2024-09-15" --to "2024-09-18"`
Then I should get a narrative covering the entire specified period
And the narrative should be organized logically (by day or by activity type)
And large time ranges should be automatically segmented to avoid overwhelming the LLM
```

**Status**: ✅ IMPLEMENTED - All acceptance criteria met with `--from YYYY-MM-DD --to YYYY-MM-DD` functionality. Includes date validation, error handling, and automatic date order correction.

---

## Epic 2: LLM Integration and Configuration

### Story 2.1: Use Local LMStudio for Narrative Generation ✅ COMPLETED
**As a** Daily User  
**I want to** use my local LMStudio installation to generate narratives  
**So that** I can keep my activity data private and work offline  

#### Acceptance Criteria:
```gherkin
Given I have LMStudio running locally on port 1234
When I run `aw-narrator --llm-provider lmstudio`
Then the tool should connect to my local LMStudio instance
And it should use an available model (gpt-oss or similar)
And it should handle connection errors gracefully with helpful error messages
And the generated narrative should be coherent and well-structured
```

**Status**: ✅ IMPLEMENTED - All acceptance criteria met with full LMStudio integration

### Story 2.2: Configure Different LLM Providers
**As a** Power User  
**I want to** choose between different LLM providers and models  
**So that** I can optimize for quality, speed, or specific narrative styles  

#### Acceptance Criteria:
```gherkin
Given I have multiple LLM providers available (Ollama, LMStudio)
When I run `aw-narrator --llm lmstudio --model "codellama:13b"`
Then the tool should use the specified provider and model
And it should validate that the provider is accessible before processing data
And it should provide clear error messages if the provider is unavailable
```

### Story 2.3: Customize LLM Parameters
**As a** Researcher  
**I want to** control LLM parameters like temperature and max tokens  
**So that** I can fine-tune the narrative style and length  

#### Acceptance Criteria:
```gherkin
Given I want to customize the narrative generation
When I run `aw-narrator --temperature 0.3 --max-tokens 8000`
Then the LLM should use the specified parameters
And the narrative length should respect the max-tokens limit
And temperature should affect the creativity/consistency of the output
```

---

## Epic 3: Smart Segmentation and Context Management

### Story 3.1: Automatic Time-Based Segmentation
**As a** Weekly Reviewer  
**I want** large time periods to be automatically segmented  
**So that** I can generate narratives for weeks or months without hitting LLM context limits  

#### Acceptance Criteria:
```gherkin
Given I request a narrative for 7 days of activity data
When I run `aw-narrator --days 7`
Then the tool should automatically segment the data into manageable chunks
And each segment should have slight overlap to maintain narrative continuity
And the final narrative should seamlessly combine all segments
And I should see progress indicators for long-running operations
```

### Story 3.2: Custom Segmentation Control
**As a** Power User  
**I want to** control how time periods are segmented  
**So that** I can optimize for my specific use cases and LLM capabilities  

#### Acceptance Criteria:
```gherkin
Given I want to control segmentation behavior
When I run `aw-narrator --segment-hours 4 --overlap-minutes 30`
Then each segment should cover exactly 4 hours of activity
And there should be 30 minutes of overlap between adjacent segments
And I should be able to disable segmentation entirely with `--no-segmentation`
```

### Story 3.3: Intelligent Session-Based Segmentation
**As a** Researcher  
**I want** activities to be segmented based on natural work sessions  
**So that** narratives reflect actual work patterns rather than arbitrary time windows  

#### Acceptance Criteria:
```gherkin
Given I have activity data with natural break periods
When I run `aw-narrator --segment-by session --idle-threshold 30m`
Then segments should break on idle periods longer than 30 minutes
And each segment should represent a coherent work session
And the narrative should reflect the natural rhythm of my work
```

---

## Epic 4: Filtering and Focus

### Story 4.1: Focus on Work Applications
**As a** Daily User  
**I want to** filter activities to focus only on work-related applications  
**So that** my narrative excludes personal activities and distractions  

#### Acceptance Criteria:
```gherkin
Given I have mixed work and personal activities in my data
When I run `aw-narrator --work-apps-only`
Then the narrative should only include predefined work applications
And I should be able to customize the work apps list in configuration
And social media, games, and entertainment apps should be excluded by default
```

### Story 4.2: Custom Application Filtering
**As a** Power User  
**I want to** include or exclude specific applications  
**So that** I can create focused narratives for specific types of work  

#### Acceptance Criteria:
```gherkin
Given I want to focus on specific applications
When I run `aw-narrator --include-apps "vscode,terminal,firefox" --exclude-apps "slack,spotify"`
Then only the included applications should appear in the narrative
And excluded applications should be filtered out even if they would normally be included
And the filtering should be case-insensitive and support partial matches
```

### Story 4.3: Focus on Specific Activities
**As a** Researcher  
**I want to** filter activities by type or focus area  
**So that** I can analyze specific aspects of my work  

#### Acceptance Criteria:
```gherkin
Given I want to analyze only programming-related activities
When I run `aw-narrator --focus programming --min-duration 5m`
Then the narrative should focus on coding, debugging, and development activities
And activities shorter than 5 minutes should be filtered out to reduce noise
And the narrative should provide insights specific to programming productivity
```

---

## Epic 5: Output Formatting and Destinations

### Story 5.1: Save Narratives to Files ✅ COMPLETED
**As a** Weekly Reviewer  
**I want to** save generated narratives to files  
**So that** I can build a library of reports and share them with others  

#### Acceptance Criteria:
```gherkin
Given I want to save my narrative to a file
When I run `aw-narrator --output weekly-report.md`
Then the narrative should be saved to the specified file
And the file should be valid markdown with proper formatting
And existing files should be overwritten with confirmation
```

**Status**: ✅ IMPLEMENTED - All acceptance criteria met with `--output filename` functionality. Creates parent directories automatically.

### Story 5.2: Multiple Output Formats
**As a** Power User  
**I want to** generate narratives in different formats  
**So that** I can integrate them into different systems and workflows  

#### Acceptance Criteria:
```gherkin
Given I need different output formats
When I run `aw-narrator --format json --output data.json`
Then the output should be structured JSON with activity data and narrative
And markdown format should be the default
And HTML format should include styling for better presentation
```

### Story 5.3: Template-Based Narratives
**As a** Researcher  
**I want to** use predefined templates for different types of reports  
**So that** I can maintain consistency across different time periods  

#### Acceptance Criteria:
```gherkin
Given I want to use a specific narrative template
When I run `aw-narrator --template weekly-review`
Then the narrative should follow the predefined template structure
And templates should be customizable in configuration files
And I should be able to list available templates with `--list-templates`
```

---

## Epic 6: Configuration and Customization

### Story 6.1: Configuration File Support
**As a** Power User  
**I want to** store my preferences in a configuration file  
**So that** I don't have to specify the same options repeatedly  

#### Acceptance Criteria:
```gherkin
Given I have a configuration file at ~/.config/aw-narrator/config.toml
When I run `aw-narrator` with no additional arguments
Then it should use the settings from my configuration file
And command-line arguments should override configuration file settings
And I should be able to specify a custom config file with `--config`
```

### Story 6.2: Multiple Configuration Profiles
**As a** Power User  
**I want to** maintain different configuration profiles  
**So that** I can quickly switch between different reporting styles and setups  

#### Acceptance Criteria:
```gherkin
Given I have multiple configuration files for different use cases
When I run `aw-narrator --config ~/.config/aw-narrator/work.toml`
Then it should use the work-specific configuration
And I should be able to maintain separate profiles for daily, weekly, and project reports
And profiles should be able to inherit from a base configuration
```

### Story 6.3: Narrative Style Customization
**As a** Daily User  
**I want to** choose different narrative styles and tones  
**So that** reports match my personal preferences and use cases  

#### Acceptance Criteria:
```gherkin
Given I want a specific narrative style
When I run `aw-narrator --style professional --tone analytical`
Then the generated narrative should match the specified style and tone
And available styles should include: casual, professional, detailed, summary
And available tones should include: neutral, analytical, motivational
```

---

## Epic 7: Performance and User Experience

### Story 7.1: Progress Reporting for Long Operations
**As a** Weekly Reviewer  
**I want to** see progress when processing large time periods  
**So that** I know the tool is working and can estimate completion time  

#### Acceptance Criteria:
```gherkin
Given I'm processing a large time period (multiple days)
When I run `aw-narrator --days 7 --progress`
Then I should see a progress bar showing completion percentage
And I should see which segment is currently being processed
And I should be able to cancel the operation with Ctrl+C gracefully
```

### Story 7.2: Caching for Performance
**As a** Researcher  
**I want** frequently accessed ActivityWatch data to be cached  
**So that** repeated queries are faster and reduce API load  

#### Acceptance Criteria:
```gherkin
Given I frequently query the same time periods
When I run `aw-narrator --cache --days 7`
Then ActivityWatch data should be cached locally
And subsequent queries for overlapping time periods should be faster
And I should be able to clear the cache when needed
```

### Story 7.3: Parallel Processing
**As a** Power User  
**I want** multiple segments to be processed in parallel  
**So that** large time periods are processed as quickly as possible  

#### Acceptance Criteria:
```gherkin
Given I'm processing a time period with multiple segments
When I run `aw-narrator --parallel 4 --days 14`
Then up to 4 segments should be processed simultaneously
And the final narrative should maintain proper chronological order
And parallel processing should respect LLM provider rate limits
```

---

## Epic 8: Error Handling and Reliability

### Story 8.1: Graceful Handling of Missing Data
**As a** Daily User  
**I want** the tool to handle gaps in ActivityWatch data gracefully  
**So that** I can still get useful narratives even with incomplete data  

#### Acceptance Criteria:
```gherkin
Given there are gaps in my ActivityWatch data
When I run `aw-narrator --yesterday`
Then the tool should note the data gaps in the narrative
And it should still generate a narrative for the available data
And it should provide suggestions for improving data collection
```

### Story 8.2: LLM Provider Failure Recovery
**As a** Daily User  
**I want** the tool to handle LLM provider failures gracefully  
**So that** temporary network issues don't cause complete failures  

#### Acceptance Criteria:
```gherkin
Given my LLM provider becomes temporarily unavailable
When I run `aw-narrator`
Then the tool should retry with exponential backoff
And it should provide clear error messages about connectivity issues
And it should suggest alternative providers if available
```

### Story 8.3: Data Validation and Sanitization
**As a** Power User  
**I want** my activity data to be validated before sending to LLMs  
**So that** I can ensure privacy and data quality  

#### Acceptance Criteria:
```gherkin
Given my activity data may contain sensitive information
When I run `aw-narrator --validate-data`
Then the tool should check for potentially sensitive patterns
And it should allow me to redact or exclude sensitive activities
And it should validate data integrity before LLM processing
```

---

## Epic 9: Advanced Time Range Options

### Story 9.1: Additional Time Range Shortcuts
**As a** Daily User  
**I want** convenient shortcuts for common time ranges  
**So that** I can quickly generate narratives without calculating dates  

#### Acceptance Criteria:
```gherkin
Given I want to analyze specific time periods
When I run `aw-narrator --hours 8` or `aw-narrator --weeks 2`
Then I should get narratives for the last 8 hours or 2 weeks respectively
And the time calculations should be accurate and timezone-aware
And `--hours`, `--weeks` should work with all other flags (LLM, output, etc.)
```

### Story 9.2: Business Hours and Work Week Filtering
**As a** Weekly Reviewer  
**I want** to focus on business hours and work weeks  
**So that** narratives exclude personal/weekend activities  

#### Acceptance Criteria:
```gherkin
Given I want work-focused narratives
When I run `aw-narrator --business-hours` or `aw-narrator --work-week`
Then I should get activities filtered to 9 AM - 5 PM on weekdays only
And weekends and evenings should be excluded from the narrative
And I should be able to customize business hours in configuration
```

### Story 9.3: Specific Date Selection
**As a** Researcher  
**I want** to analyze specific calendar dates  
**So that** I can create narratives for particular days of interest  

#### Acceptance Criteria:
```gherkin
Given I want to analyze a specific date
When I run `aw-narrator --date 2024-09-18`
Then I should get a narrative covering that entire day (00:00 to 23:59)
And it should work with past and future dates (if data exists)
And date format should be flexible (YYYY-MM-DD, relative like "3 days ago")
```

---

### Story 9.4: Multi-Bucket ActivityWatch Enhancement ✅ COMPLETED
**As a** Daily User  
**I want** narratives to include information from all ActivityWatch buckets  
**So that** I get richer context from web browsing, editor activity, and AFK data  

#### Acceptance Criteria:
```gherkin
Given I have multiple ActivityWatch watchers running (window, web, editor, AFK)
When I generate a narrative
Then activities should be merged from all available buckets
And web bucket data should enhance browser activity with specific URLs/pages
And editor bucket data should show specific files and projects
And overlapping activities should be intelligently merged, prioritizing specific over generic
```

**Status**: ✅ COMPLETED - Multi-bucket extraction with intelligent merging implemented

### Story 9.5: Segment Structure Preservation ✅ COMPLETED  
**As a** Weekly Reviewer  
**I want** segmented narratives to preserve individual segment summaries  
**So that** I can see daily/hourly patterns, not just an overall summary  

#### Acceptance Criteria:
```gherkin
Given I request a multi-day narrative with `--days 7`
When the system segments the time period
Then each segment should have its own header with temporal context
And each segment should contain activities specific to that time period
And headers should include meaningful time ranges like "Today: 167 Activities (24.0h)"
And an overall summary should still be provided after individual segments
```

**Status**: ✅ COMPLETED - Meaningful segment headers and preserved structure implemented

---

## Epic 10: Integration and Extensibility

### Story 10.1: Custom ActivityWatch Server
**As a** Power User  
**I want to** connect to ActivityWatch servers on different hosts/ports  
**So that** I can use centralized or remote ActivityWatch instances  

#### Acceptance Criteria:
```gherkin
Given I have ActivityWatch running on a different server
When I run `aw-narrator --aw-url http://192.168.1.100:5600`
Then the tool should connect to the specified ActivityWatch server
And it should handle authentication if required
And it should provide clear error messages for connection failures
```

### Story 10.2: Export Raw Activity Data
**As a** Researcher  
**I want to** export the processed activity data  
**So that** I can perform additional analysis or backup the data  

#### Acceptance Criteria:
```gherkin
Given I want to analyze the raw activity data
When I run `aw-narrator --dump-activities activities.json --days 7`
Then the processed activity data should be exported to JSON
And the exported data should include all filtering and processing applied
And I should be able to use this data for custom analysis
```
---

### Story 10.3: Dry Run Mode
**As a** Power User  
**I want to** preview what data would be processed without calling the LLM  
**So that** I can validate my filters and settings before generating narratives  

#### Acceptance Criteria:
```gherkin
Given I want to test my configuration
When I run `aw-narrator --dry-run --days 7`
Then I should see a summary of what would be processed
And it should show filtered activities, segments, and estimated token usage
And it should not make any LLM API calls or generate narratives
```
---

## Epic 11: CLI Modernization (Typer Migration)

### Story 11.1: Establish Typer CLI Skeleton
**As a** Developer  
**I want to** introduce a Typer-based CLI entry point alongside the existing Click version  
**So that** I can migrate commands incrementally while keeping the tool usable

#### Acceptance Criteria:
```gherkin
Given the current Click CLI in `aw_narrator.cli.click_main`
When I create a Typer app in `aw_narrator.cli.app`
Then the new Typer CLI should expose a parity skeleton command (no side effects yet)
And unit tests should be written first (TDD) to cover the Typer command signature
And CI should run both Click and Typer command smoke tests during transition
```
### Story 11.2: Incremental Command Migration with TDD
**As a** Developer  
**I want to** migrate CLI commands and options from Click to Typer one at a time  
**So that** existing behavior remains verified while reducing risk

#### Acceptance Criteria:
```gherkin
Given the Typer skeleton is in place
When I migrate a command (e.g., `--days`, `--yesterday`, `--resume`)
Then I must add or update failing tests first (integration + unit) targeting the Typer interface
And I must update the corresponding Click-based test to invoke the Typer CLI instead
And I must keep all unrelated commands pointing to Click until their Typer tests pass
And migration must include checkpoint/segmentation flows to ensure compatibility
```
### Story 11.3: Retire Legacy CLI Interfaces
**As a** Developer  
**I want to** deprecate the manual parser and Click entry point once Typer is feature-complete  
**So that** the codebase has a single, well-tested CLI implementation
---

## Priority Matrix

### Must Have (MVP) ✅ ALL COMPLETED
- Story 1.1: Basic narrative generation ✅ COMPLETED
- Stories 1.2, 1.3: Yesterday and custom date ranges ✅ COMPLETED
- Story 2.1: LMStudio integration ✅ COMPLETED  
- Story 5.1: File output ✅ COMPLETED
- Stories 8.1, 8.2: Basic error handling ✅ COMPLETED

**🎯 NOTE**: Story 3.1 (Basic segmentation) was moved to "Should Have" as it's not essential for basic functionality.

### Should Have (v1.0)
- Story 2.2, 2.3: LLM configuration
- Story 3.1: Basic segmentation (for large time periods) ✅ COMPLETED
- Story 4.1, 4.2: Basic filtering
- Story 6.1: Configuration files
- Story 7.1: Progress reporting
- Story 9.1, 9.2, 9.3: Additional time range options (--hours, --weeks, --business-hours, --date)
- Story 9.4: Multi-bucket ActivityWatch enhancement ✅ COMPLETED
- Story 9.5: Segment structure preservation ✅ COMPLETED

### Could Have (v1.1+)
- Story 3.2, 3.3: Advanced segmentation
- Story 4.3: Focus areas
- Story 5.2, 5.3: Multiple formats and templates
- Story 6.2, 6.3: Advanced configuration
- Story 7.2, 7.3: Performance optimizations

### Won't Have (Future)
- Story 10.1, 10.2, 10.3: Advanced integrations
- Web interface
- Real-time notifications
- Multi-user support
