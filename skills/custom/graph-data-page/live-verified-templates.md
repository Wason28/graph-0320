# Live Verified Page Templates

Last updated: 2026-03-20

This file records the current page-template baseline for this repo.

## Standalone-safe templates

- `basic_crud`
  - status: live schema smoke passed
  - shape: filter block + table block + popup create/edit/details actions
  - latest smoke page: `354362042679296`
- `table_list`
  - status: live schema smoke passed
  - shape: table block
  - latest smoke page: `354362044776448`
- `filter_form`
  - status: live schema smoke passed
  - shape: filter form block
  - latest smoke page: `354362044776450`
- `create_form`
  - status: live schema smoke passed
  - shape: create form block
  - latest smoke page: `354362046873600`
- `details_with_pagination`
  - status: live schema smoke passed; browser checked as non-error
  - shape: details block + pagination
  - latest smoke page: `354362046873602`

## Not standalone-safe

- `details`
  - status: rejected in runtime as top-level `officialTemplate`
  - reason: standalone rendering was not stable in live validation
  - allowed use: only inside verified record-context containers
- `edit_form`
  - status: rejected in runtime as top-level `officialTemplate`
  - reason: requires record context
  - allowed use: only inside verified record-context containers

## Field seeding rule

- auto-seeded official template fields are restricted to scalar/non-association fields
- association fields must not be auto-seeded into standalone official templates unless separately verified

## Current preferred defaults

- for a real management page: `basic_crud`
- for a focused details page: `details_with_pagination`
- for a focused creation page: `create_form`
