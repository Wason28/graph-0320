# UI Schema

## When UI Schema Editing Is Appropriate

Use UI schema editing when:
- the page already exists and needs structural changes
- route-level settings are insufficient
- the user explicitly asks for block layout or field/action composition changes

## Safe Workflow

1. get the route with `getPage`
2. locate `schemaUid`
3. fetch the current schema with `getUiSchema`
4. patch only the necessary part
5. write back with `updateUiSchema`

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
- prefer small, explainable edits

## Repo Behavior

When creating a page route, this repo already seeds a page schema:
- outer page component
- inner grid block container

That means not every page needs manual schema editing from scratch.

## Practical Rule for LLM

- If the user asks for "create a page" and the layout is simple, start with `createPage`
- If the user asks for "configure fields/actions/layout of an existing page", use UI schema inspection/update
