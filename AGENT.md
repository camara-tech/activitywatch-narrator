# Agent Development Rules & Patterns

## **Core Development Philosophy**
- **TDD First**: Red → Green → Refactor cycle for all features
- **User Story Driven**: Acceptance criteria from docs/plan.md drive implementation  
- **Production Ready**: Every change must be immediately usable
- **Clean Architecture**: Domain → Streams → Adapters → CLI layers maintained
- **Overall Design Strategy**: Follow the architecture diagram in docs/design.md

## **Implementation Workflow**
1. **Read acceptance criteria** from user stories in docs/plan.md
2. **Write failing test** capturing user behavior (Red)
3. **Implement minimal solution** to pass test (Green)  
4. **Refactor for quality** while maintaining tests (Refactor)
5. **Update documentation** and mark completion in todos

## **Architecture Rules**
- **Domain**: Pure functions, immutable models, zero I/O
- **Streams**: Async coordination, business logic composition
- **Adapters**: External integrations (ActivityWatch, LLMs) 
- **CLI**: User interface, argument parsing, error presentation
- **Changing the architecture**: Write an ADR in docs/adr/ before updating docs/design.md

## **Quality Standards**
- **Type Safety**: Full annotations, protocols for interfaces
- **Error Handling**: Python exceptions with graceful degradation
- **Performance**: Async-first I/O, efficient memory usage
- **UX**: Intuitive defaults, progress feedback, helpful errors
- **Testing**: Unit (pure functions) + Integration (end-to-end) + Edge cases

## **Key Patterns**
- **Protocol-Based Design**: Dependency injection with typed interfaces
- **Immutable Models**: Dataclasses with functional updates
- **Progressive Disclosure**: Simple commands simple, complexity available
- **Consistent UX**: Uniform patterns across all CLI interactions

## **Refactoring Guidelines**
- **Remove Complexity**: Prefer simple, obvious solutions
- **Improve UX**: Eliminate confusing flags or unnecessary steps
- **Maintain Tests**: Never break existing functionality
- **Clean Architecture**: Preserve layer separation and dependency flow

## **Story Completion Checklist**
- [ ] All acceptance criteria implemented and tested
- [ ] Integration tests covering CLI usage patterns
- [ ] Help documentation updated with new features  
- [ ] Error handling for edge cases implemented
- [ ] Performance acceptable for expected usage
- [ ] Memory created to document completion