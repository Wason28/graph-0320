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

Repo behavior:
- treat `getPage` as an accessible-first route read
- prefer current-user accessible route data, not management-only detail APIs
- if direct accessible detail is restricted or unavailable, the repo may fall back to accessible route listing plus local ID matching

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
- `officialTemplate` optional for official runtime-supported management/CRUD templates
  - supported standalone names in current runtime: `basic_crud`, `table_list`, `filter_form`, `create_form`, `details_with_pagination`
  - auto-seeded fields are currently restricted to scalar/non-association fields for stable rendering
  - `details` and `edit_form` should stay inside record-context UI, not a top-level page route
  - `basic_crud` is the preferred default for a real management page in this repo
- `pageSchema` optional for page routes

Repo behavior:
- when `type = "page"`, the service can either auto-wrap `pageSchema.properties` into the standard page shell, or accept a full `Page` root schema directly
- `pageSchema.properties` can be used to seed inner blocks
- a full `pageSchema` with `x-component: "Page"` can be used when you already know the tab/block structure you want
- runtime `projectId` may be inserted automatically
- the created route receives a `schemaUid`; if you passed a full `Page` root schema, that UID is reused
- the page route children are aligned to the actual page schema tabs
- builder-only schema keys such as `x-toolbar`, `x-settings`, `x-initializer`, and `x-async` are stripped during create-time seeding
- nested `x-uid` values inside seeded `pageSchema.properties` are regenerated automatically

Recommended usage:
- if the page is a management/CRUD page, prefer `createPage` with `officialTemplate`
- if the page should be a directly usable management page, start with `officialTemplate.name = "basic_crud"` before considering custom schema patching
- if the page is new and the structure is straightforward but not template-covered, prefer `createPage` with `pageSchema.properties`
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
- you need to verify seeded page content under async tab nodes

Important:
- pass `include_async_node=true` when verifying newly created page content under tabs, otherwise tab children can appear missing

### `getUiSchemaProperties`

Fetches the properties tree for a schema UID.

Use it when:
- you only need block/layout children rather than the full schema payload
- you want to know whether a child branch already exists before editing
- you want a safer insertion plan for new blocks

### `updateUiSchema`

Updates UI schema content by `schema_uid`.

Repo endpoint shape:
- use `uiSchemas:patch` with body containing `'x-uid': schema_uid`
- when the patch introduces brand-new child nodes, the repo may use `uiSchemas:insertAdjacent` under the hood instead of forcing everything through one root patch

Use it when:
- route-level tools are insufficient
- the task clearly requires schema-level editing
- you already know which schema UID to patch

### `insertUiSchemaAdjacent`

Inserts a schema node adjacent to an existing schema UID.

Use it when:
- you are adding a brand-new block or child node
- creating the branch through one root patch would be risky
- you know the parent/anchor UID and insertion position

## Supporting Data Tool

### `fetchCollectionData`

Can be used to inspect real collection data when page design depends on actual records or values.

Prefer collection metadata from context first; only fetch live data when it materially improves the page decision.

## Recommended Tool Sequence

1. `listPages` when existing navigation matters
2. `createPage` or `updatePage` for route-level operations
3. `getPage` when you need one route's details such as `schemaUid`
4. `getUiSchema` / `getUiSchemaProperties` then `updateUiSchema` or `insertUiSchemaAdjacent` when deep page customization is required

## Decision Rule

- New management/list/form/details page + official shape available -> `createPage` with `officialTemplate`
- New page + simple non-business structure -> `createPage` with `pageSchema`
- Existing page + route/menu tweak -> `updatePage`
- Existing page + layout/block change -> `getPage` -> inspect schema -> patch existing nodes or insert new nodes safely

## Important Contract

When you need deep refinement:
1. `createPage` or `getPage`
2. read `schemaUid`
3. `getUiSchema` or `getUiSchemaProperties`
4. patch only the required existing branch, and use insertion when creating new child nodes

Do not assume route creation alone produces a finished CRUD/table/form/details page.
Do not ignore `officialTemplate` when the requested page shape is already covered by runtime official templates.
Do not assume route detail reads can use management-only route APIs; stay within the accessible route model unless the repo explicitly exposes more.
