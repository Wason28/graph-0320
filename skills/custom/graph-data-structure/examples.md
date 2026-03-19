# Examples

## Example 1: Blog System

Business entities:
- posts
- comments

Suggested collections:
- `posts`
- `comments`

Suggested relation:
- `comments.post` uses `belongsTo`
- `posts.comments` uses `hasMany`

Suggested sequence:
1. create `posts`
2. create `comments`
3. create scalar fields for `posts`
4. create scalar fields for `comments`
5. create relation fields on both sides
6. verify with `listFields`

## Example 2: WMS Core Model

Business entities:
- warehouses
- products
- inventory_items
- outbound_orders
- outbound_order_items

Typical design:
- `inventory_items` belongs to `warehouses`
- `inventory_items` belongs to `products`
- `outbound_order_items` belongs to `outbound_orders`
- `outbound_order_items` belongs to `products`
- `outbound_orders` has many `outbound_order_items`

Key scalar fields:
- warehouse: `name`, `code`
- product: `name`, `sku`
- inventory_item: `quantity`, `locked_quantity`
- outbound_order: `order_no`, `status`, `completed_at`
- outbound_order_item: `planned_qty`, `actual_qty`

## Example 3: User / Role Modeling

If roles are reusable business records rather than free-form text:
- create `roles`
- create `users`
- create `users.roles` with `belongsToMany`
- create `roles.users` with `belongsToMany`

If the product only needs one role per user:
- use `users.role` with `belongsTo`
- optionally add `roles.users` with `hasMany`

## Example 4: Safe Implementation Pattern

When the user says:
"Design order, customer, and payment data structure"

Preferred workflow:
1. inspect existing collections with `listCollections`
2. create missing collections
3. create scalar fields for customer
4. create scalar fields for order
5. create scalar fields for payment
6. create order -> customer association
7. create payment -> order association
8. verify critical fields with `listFields`

## Example 5: Lookup Table Instead of Free Text

If the user says:
"Order has status"

Choose between:
- plain text / select field, when statuses are small and stable
- separate `order_statuses` collection, when statuses need metadata, workflow control, translations, or reuse

Do not create a separate collection unless that extra structure is actually useful.

## Example 6: Repair a Wrong Relation Target

If verification shows:
- `accommodation_assignments.bed.target = beds`
- but the correct collection is `dormitory_management_system_beds`

Preferred workflow:
1. `listFields("dormitory_management_system_accommodation_assignments")`
2. `updateField(...)` to patch `fieldName="bed"` and set `target="dormitory_management_system_beds"`
3. `listFields(...)` again to verify the repaired target

Do not ask the user where field metadata is stored internally.

## Example 7: Column Exists but Metadata Looks Missing

If create-field returns a duplicate-column style error, but verification suggests metadata is incomplete:
1. verify with `listFields`
2. if the field exists, treat it as already present or patch it with `updateField`
3. if the field still does not appear, stay within schema-level repair logic first and clearly report metadata drift

Do not switch to generic record queries just to hunt for internal metadata tables.
