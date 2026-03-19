# Validation Rules

## Core Validation Guidance

Prefer validation on fields that represent business identity or core transaction correctness.

Common choices:
- `required: true` for mandatory business fields
- `unique: true` for identifiers such as code, email, username, document number

## Type-Oriented Guidance

### String-like fields

Useful for:
- names
- codes
- email
- phone
- URL

Typical concerns:
- required
- uniqueness
- length or pattern constraints when the business format is stable

Repo compatibility note:
- Treat email and phone as string-like business fields
- Do not try to create them as `type=email` or `type=phone` in this project

### Number fields

Useful for:
- quantity
- amount
- score
- rate

Typical concerns:
- min / max
- positivity
- integer-only semantics when appropriate

### Date fields

Useful for:
- order date
- expiry date
- completed at

Typical concerns:
- required
- before/after business boundaries

### Association fields

Association fields mainly rely on required validation. Be conservative and explicit.

## Practical Rules

- Mark business-critical foreign keys as required when the relation must always exist
- Mark user-facing identity fields as unique only when the business really demands it
- Do not over-constrain optional or transitional fields
- Prefer stable, understandable validation over clever but brittle rules

## Verification Habit

After creating a critical field:
1. call `listFields(collectionName)`
2. confirm the field exists
3. confirm `required`, `unique`, and `interface` match expectations
