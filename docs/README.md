# ActivityWatch Narrator Documentation

## Architecture Decision Records (ADRs)

This directory contains Architecture Decision Records documenting key technical decisions made during the development of ActivityWatch Narrator.

### ADR Index

| ADR | Title | Status | Date |
|-----|-------|--------|------|
| [001](adr/001-cli-interface-standardization.md) | CLI Interface Standardization | ACCEPTED | 2025-09-22 |
| [002](adr/002-error-handling-strategy.md) | Error Handling Strategy | ACCEPTED | 2025-09-22 |
| [003](adr/003-user-requested-feature-integration.md) | User-Requested Feature Integration | ACCEPTED | 2025-09-22 |
| [004](adr/004-architecture-implementation-alignment.md) | Architecture Implementation Alignment | ACCEPTED | 2025-09-22 |

### ADR Format

Each ADR follows the standard format:
- **Status**: Current state (PROPOSED, ACCEPTED, DEPRECATED, SUPERSEDED)
- **Context**: The situation that prompted the decision
- **Decision**: The choice that was made
- **Consequences**: Positive and negative outcomes of the decision

### Key Decisions Summary

1. **CLI Syntax**: Using `--llm-provider` instead of `--llm` to prevent confusion with model selection
2. **Error Handling**: Python exceptions over functional Result types for idiomatic error handling  
3. **Feature Integration**: User feedback drives formal story creation and priority
4. **Architecture**: Documentation aligned with working implementation over original complex design

### Related Documentation

- [`../plan.md`](../plan.md) - User stories and project roadmap
- [`../design.md`](../design.md) - Architecture design and implementation details  
- [`../AGENT.md`](../AGENT.md) - Development rules and patterns

### Contributing

When making significant architectural decisions:
1. Create a new ADR following the established format
2. Number sequentially (005, 006, etc.)
3. Update this README index
4. Reference the ADR in relevant code and documentation
