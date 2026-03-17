# Examples and Use Cases

## Common Use Case Patterns

### 1. Data Creation Flow
Query → Create
First query if data exists, then create new records based on query results.

### 2. Data Update Flow
Query → Update
Query existing records and update their field values.

### 3. Data Cleanup Flow
Query → Destroy
Query records matching conditions and delete them.

### 4. Data Sync Flow
Query → Update/Create
Query data source, update or create records based on conditions.

---

## Example Workflow Building Process

1. Use `createFlow` to create workflow
2. Use `createNode` to add first node (no upstream node)
3. Use `createNode` to add subsequent nodes (set `upstreamId` to previous node's `id`)
4. Use `enableFlow` to activate workflow
5. Use `executeFlow` to test workflow execution
6. Use `getFlowExecutions` to view execution results

---

## Example: WMS Outbound Process

**Business Scenario**: When outbound order status changes to "completed", automatically deduct corresponding inventory quantity.

**Workflow Configuration**:
```javascript
{
  values: {
    title: "Update Inventory After Outbound Order Completed",
    type: "collection",
    enabled: true,
    config: {
      collection: "delivery_orders",
      mode: 2, // UPDATE - Trigger when record is updated
      changed: ["status"], // Only trigger when status field changes
      condition: { "$and": [ { "status": { "$eq": "completed" } } ] },
      appends: ["items"] // Preload item info
    }
  }
}
```

**Node Configuration**:
```javascript
{
  flowId: 123,
  values: {
    key: "update_inventory",
    type: "update",
    upstreamId: null,
    title: "Update Inventory",
    config: {
      collection: "inventory_items",
      params: {
        filter: { productId: "{{ $context.data.items.productId }}" },
        values: { quantity: "{{ $context.data.items.quantity }}" }
      }
    }
  }
}
```
