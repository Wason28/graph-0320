# Scope And Modules

## Scope Definition

Turn the request into a manageable product scope.

Separate:
- in-scope business capabilities
- out-of-scope ideas
- assumptions that were necessary because the user was ambiguous

## Module Design

Break the product into concrete business modules.

Good modules are:
- understandable in business language
- not too broad
- meaningful to downstream data structure / flow / page work

Examples:
- customer management
- order management
- inventory operations
- outbound execution
- reporting overview

## For Each Module

Prefer describing:
- purpose
- primary actors
- main actions
- key information involved
- notable business rules

## Boundary Checks

Before finalizing modules, check:

- does each module represent a real business capability?
- is any module too broad and hiding several different jobs?
- is any module merely technical language with no business value?
- would downstream structure / flow / page stages know what to build from this module description?

## Suggested Module Granularity

Prefer modules at the level of:
- order management
- inventory control
- customer follow-up
- outbound execution

Avoid modules at the level of:
- "system"
- "backend"
- "frontend"
- "technical services"

## Avoid

- modules like "technical architecture"
- modules like "backend implementation"
- modules that are just vague labels such as "system management" with no business content
