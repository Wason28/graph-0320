# Collection Modeling

## What a Collection Represents

A collection is the main business entity container in NocoBase, similar to a table. In this repo, it is also the boundary for project-level organization.

Typical examples:
- `customers`
- `orders`
- `products`
- `inventory_items`

## Collection Design Guidelines

### Prefer one collection per stable business entity

Good:
- `orders`
- `order_items`
- `warehouses`

Avoid:
- one giant collection mixing multiple entity types
- using JSON blobs to hide important business fields that should be queryable

### Distinguish entity collections from lookup collections

Entity collections:
- orders
- shipments
- invoices

Lookup/reference collections:
- order_statuses
- product_categories
- warehouse_zones

Create dedicated lookup collections when:
- options are reused in multiple places
- options have metadata of their own
- values need governance instead of hard-coded choices

### Favor general collections first

NocoBase supports many collection kinds, but the current repo tools are optimized for standard business collections. Unless the user clearly asks for special collection types and the tool payload is known, prefer general collections.

## Naming Rules

- Use lowercase English names
- Use underscores between words
- Use plural nouns for collections when that improves clarity
- Keep names implementation-safe and stable

Good:
- `purchase_orders`
- `stock_movements`
- `customer_addresses`

Avoid:
- Chinese identifiers
- spaces or hyphens
- overly generic names like `data`, `info`, `item2`

## Repo Prefix Rule

This repo scopes collections by project.

Example:
- `projectId = wms_system_v2`
- base collection name = `orders`
- actual collection name = `wms_system_v2_orders`

Implication:
- plan schema in base names for readability
- execute field operations using the full prefixed name

## Suggested Build Order

1. Core master data collections
2. Transaction collections
3. Child/detail collections
4. Lookup collections
5. Relation fields

This reduces relation failures and makes verification easier.
