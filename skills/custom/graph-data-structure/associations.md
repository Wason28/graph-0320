# Associations

## Association Types

Use these exact pairs:

| Relation meaning | `type` | `interface` |
| --- | --- | --- |
| many-to-one | `belongsTo` | `m2o` |
| one-to-many | `hasMany` | `o2m` |
| one-to-one | `hasOne` | `o2o` |
| many-to-many | `belongsToMany` | `m2m` |

Do not mix them.

## When to Use Each

### `belongsTo`

Use when the current collection stores the foreign key and points to one target record.

Examples:
- order belongs to customer
- inventory_item belongs to warehouse
- comment belongs to post

Typical payload shape:

```javascript
{
  collectionName: "wms_system_v2_orders",
  name: "customer",
  type: "belongsTo",
  interface: "m2o",
  target: "wms_system_v2_customers",
  uiSchema: { title: "Customer" }
}
```

### `hasMany`

Use for the inverse side of one-to-many.

Examples:
- customer has many orders
- post has many comments

### `hasOne`

Use when a record owns at most one related record.

Examples:
- user has one profile
- order has one settlement_summary

### `belongsToMany`

Use for peer-to-peer associations that can repeat on both sides.

Examples:
- users and roles
- products and tags

## Association Modeling Rules

- Create both related collections before creating relation fields
- Prefer defining both sides of the relationship when the product needs bidirectional navigation
- Keep relation field names semantically clear
- Use singular names for `belongsTo` / `hasOne`
- Use plural names for `hasMany` / `belongsToMany`

## Foreign Key and Target Key Guidance

NocoBase supports explicit `foreignKey`, `targetKey`, and related options.

Use explicit keys when:
- integrating with an existing schema
- matching a pre-existing identifier field
- the user explicitly asks for custom key behavior

Otherwise, prefer default NocoBase behavior to reduce mistakes.

## Delete Behavior Notes

NocoBase association design may involve `ON DELETE` rules such as:
- `CASCADE`
- `SET NULL`
- `RESTRICT`
- `NO ACTION`

Only specify these when the requirement is explicit. Do not invent delete strategy silently for ordinary CRUD systems.

## Common Mistakes

- creating relation fields before the target collection exists
- using base collection names instead of full prefixed names
- setting `belongsTo` with `o2m`
- creating only one side when the product clearly needs reverse browsing
- treating lookup values as free text when they should be normalized into a related collection

## Repairing Wrong Relation Targets

If verification shows that a relation field points to the wrong target collection:

- keep the field at the schema layer
- call `updateField`
- patch the field's `target` to the correct full prefixed collection name
- re-check with `listFields`

Do not ask the user for internal field-metadata storage tables just to repair a relation target.
