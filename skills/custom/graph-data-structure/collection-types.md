# Collection Types

This file summarizes the data-structure collection capabilities described in NocoBase data-modeling docs.

## NocoBase Collection Families

NocoBase documents these collection kinds:
- General collection
- Inheritance collection
- Tree collection
- Calendar collection
- File collection
- Comment collection
- Expression collection
- SQL collection
- View collection
- External connection / external collection

## Main vs External Data Source Support

From the NocoBase docs, support differs by data source type.

### Main database

Supports the full collection family set, including:
- general
- inheritance
- file
- comment
- calendar
- expression
- tree
- SQL
- view

### External database

More limited. In practice, the docs emphasize:
- general
- view

Visual collection management and some special collection capabilities are limited or unavailable on external databases.

## Repo Guidance

The current repo tools are best aligned with ordinary business collections. For most tasks, treat the safe default as:
- use general collections
- only mention special collection types when the user explicitly asks for them
- if a special collection type is requested but the current tool payload is unclear, explain the limitation instead of guessing

## General Collection Notes

General collections are the default and most widely usable kind.

NocoBase also documents primary key choices such as:
- text
- integer
- snowflake ID
- UUID
- Nano ID

In this repo, you should not invent custom primary-key setup unless the user explicitly asks for it and the tool payload is known.

## Inheritance Collection Notes

Inheritance collections support:
- parent collection with shared structure
- child collection inheriting the parent structure
- child-specific fields

Use this only when:
- multiple subtypes share a strong common schema
- the inheritance requirement is explicit

Do not silently model inheritance when a simple relation or ordinary collection layout is enough.

## Special Collection Types to Acknowledge Carefully

These exist in NocoBase docs, but should be treated as advanced/specialized in this repo unless confirmed:
- tree
- calendar
- file
- comment
- expression
- SQL
- external connection

For these, prefer one of two behaviors:
- if the user clearly wants the special type and the payload is known, implement carefully
- otherwise state that the repo currently models safest with general collections
