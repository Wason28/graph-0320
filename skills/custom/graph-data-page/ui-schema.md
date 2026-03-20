# UI Schema

## When UI Schema Editing Is Appropriate

Use UI schema editing when:
- the page already exists and needs structural changes
- route-level settings are insufficient
- the user explicitly asks for block layout or field/action composition changes

## Safe Workflow

1. list or get the route with `listPages` / `getPage`
2. locate `schemaUid`
3. inspect the current schema with `getUiSchema` or `getUiSchemaProperties`
4. patch only the necessary existing part
5. when adding a brand-new child node, prefer `insertUiSchemaAdjacent`
6. write back with `updateUiSchema` only for the parts that already exist

## Preferred Editing Scope

Prefer editing:
- block `properties`
- field ordering/visibility fragments
- action areas or child block placement

Avoid editing:
- top-level route metadata that belongs in `updatePage`
- unrelated schema branches
- generated IDs unless necessary

## Caution

- avoid rewriting the entire schema unless necessary
- preserve unrelated properties
- be careful with `x-uid` values and nested properties
- if you are adding brand-new child nodes, prefer an insertion-safe strategy rather than assuming one root patch can create missing branches
- prefer small, explainable edits

## Repo Behavior

When creating a page route, this repo already seeds a page schema:
- outer page component
- inner grid block container

That means not every page needs manual schema editing from scratch.

## Practical Rule for LLM

- If the user asks for "create a page" and the layout is simple, start with `createPage`
- If the user asks for "configure fields/actions/layout of an existing page", use UI schema inspection/update
- Treat route verification as accessibility-aware; if route detail is restricted, confirm existence from accessible route data before moving to schema editing
- When verifying a newly created page route, prefer `getUiSchema(include_async_node=true)` so async tab content is visible in the returned schema
