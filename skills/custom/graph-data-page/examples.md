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
4. if deeper CRUD structure is required, inspect `schemaUid` and patch UI schema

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
1. create the route with `createPage`
2. use a shell template only if needed for immediate route creation
3. fetch `schemaUid`
4. patch the UI schema toward a table-oriented block structure
5. explain that CRUD behavior in this repo is completed through schema refinement, not by imaginary high-level tools

## Example 8: Complete Details Page Strategy

If the user asks:
"Create an order details page"

The correct strategy is:
1. create the route
2. fetch current schema
3. patch a details-oriented block
4. optionally add child/related content if the requirement explicitly mentions it

## Example 9: Complete Form Page Strategy

If the user asks:
"Create a customer entry page"

The correct strategy is:
1. create the route
2. fetch current schema
3. patch a form-oriented block
4. keep the response honest about whether this is a route shell or a refined data entry page
