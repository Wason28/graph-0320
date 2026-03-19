# Fallback Rules

## If The Request Is Ambiguous

Prefer the smallest safe response.

Examples:
- explain what additional information is needed
- point the user to the relevant domain: data structure, data flow, or data page
- summarize what can be answered immediately from current context

## If The Request Actually Needs Delegation

Do not force a simple response.

Instead:
- acknowledge the real domain
- hand off to the appropriate manager flow when available

## If A Tool Contract Matters

Be precise.

For example:
- if discussing project creation, mention that `createProject.values.project_id` is required
- if a capability is not available in the current tool list, say so directly
