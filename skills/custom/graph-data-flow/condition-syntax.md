# Condition Syntax

Condition configuration follows NocoBase's filter syntax, supports logical operators and comparison operators.

## Basic Syntax Structure

- `$and`: Logical AND, all conditions must be satisfied
- `$or`: Logical OR, any condition satisfied is sufficient
- Comparison operators: `$eq` (equals), `$ne` (not equals), `$gt` (greater than), `$lt` (less than), `$gte` (greater than or equal), `$lte` (less than or equal)
- String operators: `$includes` (contains), `$startsWith` (starts with), `$endsWith` (ends with)
- Null operators: `$empty` (is empty), `$notEmpty` (not empty)

---

## Condition Examples

### Simple Equality Condition
```json
{
  "condition": {
    "$and": [
      { "status": { "$eq": "published" } }
    ]
  }
}
```

### Logical AND Condition
```json
{
  "condition": {
    "$and": [
      { "status": { "$eq": "active" } },
      { "priority": { "$gt": 5 } }
    ]
  }
}
```

### Logical OR Condition
```json
{
  "condition": {
    "$or": [
      { "status": { "$eq": "published" } },
      { "status": { "$eq": "draft" } }
    ]
  }
}
```

### Complex Nested Condition
```json
{
  "condition": {
    "$and": [
      { "status": { "$eq": "active" } },
      {
        "$or": [
          { "priority": { "$gt": 7 } },
          { "category": { "$eq": "urgent" } }
        ]
      }
    ]
  }
}
```

### Condition Combined with Variable Reference
```json
{
  "condition": {
    "$and": [
      { "status": { "$eq": "{{ $context.data.status }}" } },
      { "priority": { "$gt": "{{ $jobsMapByNodeKey.previous_node.threshold }}" } }
    ]
  }
}
```

---

## Usage in Different Tools

### In createFlow (Trigger Condition)
```javascript
{
  projectId: "proj_1",
  values: {
    title: "Status Change Trigger Workflow",
    type: "collection",
    enabled: true,
    config: {
      collection: "orders",
      mode: 2,
      changed: ["status"],
      condition: { "$and": [ { "status": { "$eq": "completed" } } ] },
      appends: []
    }
  }
}
```

### In updateNode (Filter Records to Update)
```javascript
{
  flowId: 123,
  values: {
    key: "update_inventory",
    type: "update",
    title: "Update Inventory",
    config: {
      collection: "inventory",
      params: {
        filter: { "$and": [ { "product_id": "{{ $jobsMapByNodeKey.get_order.product_id }}" } ] },
        values: { "quantity": "{{ $jobsMapByNodeKey.calculate_quantity.new_quantity }}" }
      }
    }
  }
}
```

---

## Common Errors and Solutions

### Syntax Error
```json
// Wrong
{ "condition": { "status": "active" } }

// Correct
{ "condition": { "$and": [ { "status": { "$eq": "active" } } ] } }
```

### Variable Reference Error
```json
// Wrong
{ "priority": { "$gt": "{{ $jobsMapByNodeKey.wrong_node.key }}" } }

// Correct
{ "priority": { "$gt": "{{ $jobsMapByNodeKey.correct_node.key }}" } }
```
