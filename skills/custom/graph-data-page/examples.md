# Examples

## Example 1: Orders Management Page

Goal:
- menu item "Orders"
- one main management page
- typical CRUD behavior

Approach:
1. check whether the route already exists with `listPages`
2. create a `page` route titled "Orders"
3. seed a first version with `pageSchema.properties` if a simple initial layout is enough
4. verify the route from accessible page data, then inspect `schemaUid` and patch UI schema if deeper CRUD structure is required

## Example 2: WMS Module Group

Goal:
- one top-level "Warehouse" menu group
- child pages for products, inventory, outbound orders

Approach:
1. create a `group` route
2. create child `page` routes under that group
3. keep each page focused on one main operational collection

## Example 3: External Documentation Link

Goal:
- add a help/documentation menu item

Approach:
1. create a `link` route
2. store target URL in `options.href`

## Example 4: Existing Page Refinement

Goal:
- modify an existing page to better match collection fields

Approach:
1. `listPages`
2. `getPage`
3. `getUiSchema`
4. patch the schema with `updateUiSchema`

## Example 5: Details + Child Records

Goal:
- one order details page with child order-items information

Approach:
- use a details-oriented page pattern
- if deeper composition is needed, patch UI schema rather than inventing unsupported high-level tools

## Example 6: What "complete page creation" means in this repo

If the user asks:
"Create a usable customer management page"

The LLM should not invent nonexistent page-builder tools. A correct complete path is:
1. decide the route title/type
2. create the page route with `createPage`
3. if needed, inspect `schemaUid`
4. patch UI schema so the page actually matches the requested management pattern
5. summarize what page was created and what still depends on later refinement

## Example 7: Complete CRUD Page Strategy

If the user asks:
"Create an inventory management page with list, refresh, and edit capabilities"

The correct strategy is:
1. prefer `createPage` with `officialTemplate.name = "basic_crud"`
2. pass the target collection and visible fields
3. verify the created route and fetch `schemaUid` if deeper checking is needed
4. patch UI schema only if the official template still misses a task-specific structure
5. explain what was created and whether any deeper refinement is still blocked or pending

Official renderable table target:
- `TableBlockProvider` as `x-decorator`
- `CardItem` as `x-component`
- `ActionBar` for global actions
- `TableV2` for rows/columns
- `CollectionField` with `x-collection-field` for actual fields

Do not generate:
- `CollectionTable`
- `useCreateBlockDecoratorProps`
- provider names in `x-component` position

## Example 8: Complete Details Page Strategy

If the user asks:
"Create an order details page"

The correct strategy is:
1. prefer `createPage` with `officialTemplate.name = "details_with_pagination"`
2. pass the target collection and visible fields
3. fetch current schema only when you need to verify or extend the generated details layout
4. optionally add child/related content if the requirement explicitly mentions it

## Example 9: Complete Form Page Strategy

If the user asks:
"Create a customer entry page"

The correct strategy is:
1. prefer `createPage` with `officialTemplate.name = "create_form"`
2. pass the target collection and visible fields
3. fetch current schema only if you need deeper customization
4. keep the response honest about whether the official form already covers the requirement or still needs follow-up schema edits

Important:
- `details` and `edit_form` should not be used as top-level standalone pages in this repo
- use them only inside record-context containers such as row actions or details-page actions
