# Tools Reference

## Route Tools

### `listPages`

Lists desktop routes.

Use it to:
- inspect existing pages or groups
- avoid duplicate route creation
- find parent routes before creating children

### `getPage`

Gets one route by ID.

Use it to:
- inspect a route before editing
- confirm `schemaUid`, route type, or options

### `createPage`

Creates a desktop route.

Supported route types in this repo:
- `page`
- `group`
- `link`

Important fields:
- `type`
- `title`
- `parentId` optional
- `icon` optional
- `hideInMenu` optional
- `options` optional
- `pageSchema` optional for page routes

Repo behavior:
- when `type = "page"`, the service auto-creates a page container schema
- `pageSchema.properties` can be used to seed inner blocks
- runtime `projectId` may be inserted automatically
- the created route also receives a generated `schemaUid`
- the standard NocoBase page route also carries one hidden `tabs` child route bound to the page schema
- the generated page schema starts with a `Page -> Grid` shell keyed by `tabSchemaName`
- builder-only schema keys such as `x-toolbar`, `x-settings`, `x-initializer`, and `x-async` are stripped during create-time seeding
- nested `x-uid` values inside seeded `pageSchema.properties` are regenerated automatically

Recommended usage:
- if the page is new and the structure is straightforward, prefer `createPage` with `pageSchema.properties`
- if the page already exists or needs deep structural editing, switch to `getUiSchema` / `updateUiSchema`

Minimal shape of a page route payload:

```javascript
{
  values: {
    type: "page",
    title: "Orders",
    icon: "ShoppingCartOutlined",
    hideInMenu: false,
    pageSchema: {
      properties: {
        // seeded inner blocks go here
      }
    }
  }
}
```

### `updatePage`

Updates an existing route.

Parameters:
- `route_id`
- `values`

Use it to:
- rename a route
- move it under another parent
- adjust menu visibility
- update route options

### `deletePage`

Deletes a route by ID.

Use carefully because it changes navigation structure.

## UI Schema Tools

### `getUiSchema`

Fetches a UI schema by `schema_uid`.

Repo endpoint shape:
- prefer `/uiSchemas:getJsonSchema/{schema_uid}`

Use it when:
- the user wants to modify an existing page layout in place
- you need to inspect an existing page schema before patching

### `updateUiSchema`

Updates UI schema content by `schema_uid`.

Repo endpoint shape:
- use `uiSchemas:patch` with body containing `'x-uid': schema_uid`

Use it when:
- route-level tools are insufficient
- the task clearly requires schema-level editing
- you already know which schema UID to patch

## Supporting Data Tool

### `fetchCollectionData`

Can be used to inspect real collection data when page design depends on actual records or values.

Prefer collection metadata from context first; only fetch live data when it materially improves the page decision.

## Recommended Tool Sequence

1. `listPages` when existing navigation matters
2. `createPage` or `updatePage` for route-level operations
3. `getPage` when you need route details such as `schemaUid`
4. `getUiSchema` then `updateUiSchema` when deep page customization is required

## Decision Rule

- New page + simple structure -> `createPage` with `pageSchema`
- Existing page + route/menu tweak -> `updatePage`
- Existing page + layout/block change -> `getPage` -> `getUiSchema` -> `updateUiSchema`

## Important Contract

When you need deep refinement:
1. `createPage` or `getPage`
2. read `schemaUid`
3. `getUiSchema`
4. patch only the required branch

Do not assume route creation alone produces a finished CRUD/table/form/details page.
