# Tools Reference

## Collection Tools

### `createCollection`

Use to create a new collection for a project.

Parameters:
- `projectId`: required; used to scope the collection
- `values.name`: required base name, such as `orders`
- `values.title`: recommended display title
- `values.filterTargetKey`: optional, commonly `id`

Behavior in this repo:
- The actual collection name becomes `projectId_<values.name>`
- The tool returns both `baseName` and final `collectionName`
- For later field operations, use the returned full `collectionName`

Example:

```javascript
{
  projectId: "wms_system_v2",
  values: {
    name: "orders",
    title: "Orders",
    filterTargetKey: "id"
  }
}
```

### `listCollections`

Use to inspect all collections under a project prefix.

Parameters:
- `projectId`

Use cases:
- verify whether a collection already exists
- inspect actual full collection names before creating fields

### `updateCollection`

Use to update an existing collection.

Parameters:
- `name`: full collection name, including project prefix
- `values`: collection update payload

### `deleteCollection`

Use to delete a collection.

Parameters:
- `name`: full collection name, including project prefix

## Field Tools

### `createField`

Use to create both scalar fields and association fields.

Parameters:
- `collectionName`: required full collection name
- `name`: field name
- `type`: field type or association type
- `interface`: field UI/interface type
- `uiSchema.title`: recommended human-readable title
- additional relation or validation config as needed

Repo behavior:
- If `interface` is omitted, the tool will auto-fill a default based on `type`
- If `uiSchema.title` is omitted, the tool will auto-fill from `name`
- Even though the tool can auto-fill, you should still provide explicit values whenever possible
- The tool performs a preflight `listFields`-style check and skips creation when the field already exists in metadata
- If the database says the column already exists but metadata cannot verify the field, treat that as metadata drift and stop further `createField` calls for that collection
- If the backend reports `current transaction is aborted`, stop the current field batch immediately

### `listFields`

Use to verify field creation results.

Parameters:
- `collectionName`: full collection name

Recommended checks:
- field exists
- `interface` is not null
- association config looks complete

### `updateField`

Use to patch an existing field.

Parameters:
- `collectionName`: full collection name
- `fieldName`
- updated field payload

Typical repair cases:
- relation field `target` points to the wrong collection
- `interface` / `uiSchema.title` needs correction
- field metadata exists but needs to be brought back in sync with intended schema

Do not claim "repair is impossible" before trying `updateField` plus `listFields`.

### `deleteField`

Use to remove a field.

Parameters:
- `collectionName`: full collection name
- `fieldName`

## Recommended Tool Sequence

1. `listCollections(projectId)` when existing schema matters
2. `createCollection(...)` for each missing entity
3. `listFields(collectionName)` before field creation to discover existing fields
4. `createField(...)` only for missing scalar fields
5. `createField(...)` only for missing association fields after both collections exist
6. `listFields(collectionName)` to verify critical fields

## Safety Rules

- Use `projectId` only in `createCollection`
- Use full prefixed collection names for field tools
- Never blindly batch `createField` without checking the current `listFields` result first
- Prefer verifying relation fields immediately after creation
- If a create call returns already-exists semantics, continue with verification instead of blindly retrying
- If a relation target is wrong, repair it with `updateField`; do not ask the user for the internal metadata table
- If DB column state and `listFields` are inconsistent, treat it as metadata drift and still stay within `listFields` / `updateField` first
- If one `createField` aborts a DB transaction, stop the remaining field creates for that collection
- Never use generic record-query tools to infer where field metadata is stored
- Never ask the user whether fields live in `fields`, `columns`, `attributes`, or similar internal collections
- If field work is requested, operate directly through `createField` / `updateField` / `deleteField` / `listFields`
