# Views

## High-Value Data Block Patterns from NocoBase Docs

### Table

Best for:
- CRUD management
- operational backoffice lists
- sortable/filterable datasets

Common capabilities in docs:
- field configuration
- row/global actions
- sorting
- data scope
- quick edit
- checkbox row selection

### Form

Best for:
- create/edit flows
- guided data entry
- trigger-workflow entrypoints

Common capabilities in docs:
- field layout
- linkage rules
- submit actions
- create vs update action patterns

### Details

Best for:
- single-record inspection
- read-oriented business pages
- related-record review when paired with child content

### List / Grid Card

Best for:
- lighter visual browsing
- card-based presentation

### Filter Form

Best for:
- narrowing table/list results
- management pages with operational filtering

NocoBase docs model this as a dedicated filter block pattern rather than just random fields floating above a table.

## Practical Page Selection

- use table for admin-style management pages
- use details for record inspection
- use form for create/edit focused tasks
- combine details + child list when parent/child review matters

## Creation Strategy in This Repo

### Directly creatable in `createPage`

Best candidates:
- simple landing pages
- lightweight page with one markdown/info block
- page whose initial inner layout can be seeded from `pageSchema.properties`

### Usually requires UI schema refinement after route creation

Best candidates:
- mature CRUD table page
- form-heavy data entry page
- details + related child list page
- multi-block dashboard page

For these, the LLM should still be able to create a complete page, but the execution plan should be:
1. create the route/page shell
2. get the route/schema UID
3. inspect current UI schema
4. patch the schema to match the desired block/view structure

## Executable Patterns for LLM

### CRUD page

Recommended execution path:
1. create a `page` route
2. seed a shell if needed through `pageSchema.properties`
3. inspect `schemaUid`
4. patch in a table-oriented block
5. add a filter form block if filtering is core to the request
5. summarize that the page now targets list + row/global action workflows

### Details page

Recommended execution path:
1. create a `page` route
2. inspect `schemaUid`
3. patch in a details-oriented block
4. add related child block structure only if the request explicitly needs it

### Form page

Recommended execution path:
1. create a `page` route
2. inspect `schemaUid`
3. patch in a `FormV2`-oriented block
4. keep field/action expectations aligned with current schema scope

## NocoBase-Derived UI Schema Signals

Useful structural signals from NocoBase docs:
- table block: `TableBlockProvider` + `ActionBar` + `TableV2`
- details block: `DetailsBlockProvider` + `Details` + `Grid` + optional `Pagination`
- form block: `FormBlockProvider` + `FormV2` + `Grid` + create/update actions
- filter block: `FilterFormBlockProvider` + `FormV2` + filter actions

Do not treat `TableV2`, `Details`, or `FormV2` as enough by themselves; the surrounding provider/decorator structure matters for a realistic NocoBase-style page.

## Important Limitation

The current repo tools do not expose every block/view operation as first-class tools.

So in this skill:
- talk about these patterns as design targets
- implement via `createPage` / `updatePage` where possible
- fall back to `getUiSchema` / `updateUiSchema` when deeper view configuration is needed
- use `page-schema-templates.md` when a directly creatable first version is needed
