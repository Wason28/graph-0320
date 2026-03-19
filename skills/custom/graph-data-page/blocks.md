# Blocks

## Block Concept

NocoBase pages are composed from blocks. The docs divide them into:
- data blocks
- filter blocks
- other blocks

In practice, page design usually means deciding:
- which main data block to show
- whether filters are needed
- whether actions belong on the page or inside the block
- whether the page also needs association/child record content

## Common Page Composition Patterns

### CRUD management page

- one main table/list block
- optional filter block
- global actions like create, refresh, filter
- row actions like view, edit, delete

### Detail page

- one details block
- optional related child table/list block
- optional pagination when the details block is backed by list-style fetching

### Entry/edit page

- one form block
- submit-oriented actions

### Dashboard-ish page

- multiple blocks with summary + list/detail combinations

## Repo Guidance

This repo does not yet expose high-level block builder tools such as "create table block" directly.

So use the following strategy:
- if route-level creation is enough, create/update the route with a page schema seed
- if the user needs block-level customization on an existing page, inspect and patch UI schema
- do not invent nonexistent block tools

## NocoBase-Derived Structural Facts

From NocoBase UI schema docs:
- table blocks commonly use `TableBlockProvider` + `TableV2` + an `ActionBar`
- details blocks commonly use `DetailsBlockProvider` + `Details` + `Grid` + optional `Pagination`
- form blocks commonly use `FormBlockProvider` + `FormV2` + `Grid` + submit/update actions
- filter form blocks commonly use `FilterFormBlockProvider` + `FormV2` + filter actions

Use these as structural targets when patching UI schema in this repo.
