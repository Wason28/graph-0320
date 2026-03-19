# Field Catalog

This file summarizes the field families documented by NocoBase for data modeling.

## Field Families in NocoBase Docs

### Basic fields

- single line text
- long text
- phone
- email
- URL
- integer
- number
- percentage
- password
- color
- icon

### Choice fields

- checkbox
- select
- multiple select
- radio group
- checkbox group
- China region

### Media fields

- media
- markdown
- markdown (Vditor)
- rich text
- attachment
- attachment (URL)

### Date and time fields

- datetime (with time zone)
- datetime (without time zone)
- unix timestamp
- date
- time

### Geometric fields

- point
- line
- circle
- polygon

### Advanced fields

- UUID
- Nano ID
- sort
- formula
- sequence
- JSON
- collection selector
- encryption

### System info fields

- created at
- updated at
- created by
- updated by
- table OID
- space

### Association fields

- one-to-one
- one-to-many
- many-to-one
- many-to-many
- many-to-many array

## Repo Modeling Guidance

The current repo tools can create many field payloads, but the most reliable paths are:
- standard scalar fields
- ordinary validation flags
- standard associations

Important compatibility note:
- NocoBase docs may describe phone/email as field families in the UI/catalog sense
- In this repo's schema-write path, do not emit `type=phone` or `type=email`
- Model both as ordinary `string` fields unless you have verified a plugin/runtime that supports something more specific

Treat the following as advanced and require extra care before generating payloads:
- geometric fields
- encryption
- formula
- sequence
- collection selector
- many-to-many array
- system info fields with special behavior
- file/media fields that depend on additional collections or plugins

## Safe Default Strategy

When the user does not explicitly ask for uncommon field types:
- prefer standard scalar fields
- use associations for true relational modeling
- use JSON only for flexible payloads
- do not guess advanced plugin-specific field payloads

## When to Load More Specific Docs

- load `field-types.md` for practical `type` / `interface` pairs
- load `validation.md` for rule design
- load `associations.md` for relation design
