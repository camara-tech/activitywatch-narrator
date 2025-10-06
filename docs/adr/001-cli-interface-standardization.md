# ADR-001: CLI Interface Standardization

## Status
**ACCEPTED** - 2025-09-22

## Context
We discovered a mismatch between the CLI interface design in `design.md` and the actual implementation:

- **Design specified**: `--llm ollama`, `--llm lmstudio`
- **Actually implemented**: `--llm-provider lmstudio`
- **Issue**: Documentation didn't match implementation, causing confusion

Additionally, we need to choose between manual argument parsing and a robust CLI framework like Click.

## Decision
1. **Keep `--llm-provider` syntax** to prevent confusion with future model selection (e.g., `--model llama3.1`)
2. **Migrate to Click library** for enhanced argument parsing, validation, and help generation
3. **Update design.md** to reflect the chosen `--llm-provider` syntax

## Consequences

### Positive
- Clear separation between provider (`--llm-provider lmstudio`) and model selection
- Robust argument parsing and validation with Click
- Better help text generation and error messages
- Consistent documentation that matches implementation

### Negative
- Additional dependency on Click library
- Migration effort required from manual parsing
- Learning curve for Click-specific patterns

### Implementation Tasks
- [ ] Add Click dependency to project
- [ ] Migrate CLI parsing from manual `sys.argv` to Click decorators
- [ ] Update tests to work with Click-based CLI
- [ ] Enhance help text and argument validation

## References
- Story 2.2, 2.3: LLM configuration improvements in plan.md
- CLI Interface Design section in design.md
