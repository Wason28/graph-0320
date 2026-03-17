# Tools Reference

## Workflow Lifecycle Management Tools

### Workflow Creation

**Tool Function**: `createFlow`

**Parameters**:
- `values`: Workflow creation parameters, including title, type, enabled status, and trigger options

**Example**:
```javascript
{
  values: {
    "title": "Workflow Title",
    "type": "collection",
    "enabled": true,
    "options": {
      "on": "creating",  // Trigger timing: creating, created, updating, updated, destroying, destroyed
      "collection": "users",  // Trigger collection
      "appends": [],
      "showExecutionDetails": true
    }
  }
}
```

---

### Workflow Activation

**Tool Function**: `enableFlow`

**Parameters**:
- `flowId`: Workflow ID

---

### Workflow Deactivation

**Tool Function**: `disableFlow`

**Parameters**:
- `flowId`: Workflow ID

---

### Get Workflow

**Tool Function**: `getFlow`

**Parameters**:
- `flowId`: Workflow ID

---

### Update Workflow

**Tool Function**: `updateFlow`

**Parameters**:
- `flowId`: Workflow ID
- `values`: Workflow update parameters

---

## Workflow Node Management

### Create Workflow Node

**Tool Function**: `createNode`

**Parameters**:
- `flowId`: Workflow ID
- `values`: Node creation parameters, use corresponding config structure based on node type
  - `upstreamId`: Upstream node ID (optional), **must use upstream node's id value, not key value**. First node doesn't need this, subsequent nodes need to set this to previous node's ID to form chain structure

**Example - Create First Node**:
```javascript
{
  flowId: 123,
  values: {
    "key": "create_user",
    "type": "create",
    "title": "Create User",
    "upstreamId": null,
    "config": {
      "collection": "users",
      "params": {
        "values": {
          "name": "John Doe",
          "email": "johndoe@example.com",
          "status": "active"
        }
      }
    }
  }
}
```

---

### Update Workflow Node

**Tool Function**: `updateNode`

**Parameters**:
- `flowId`: Workflow ID
- `nodeId`: Node ID
- `values`: Node update parameters

---

### Delete Workflow Node

**Tool Function**: `deleteNode`

**Parameters**:
- `flowId`: Workflow ID
- `nodeId`: Node ID

---

## Workflow Execution Management

### Manual Trigger Workflow

**Tool Function**: `executeFlow`

**Parameters**:
- `flowId`: Workflow ID
- `context`: Trigger context data (optional)

---

### Get Execution History

**Tool Function**: `getFlowExecutions`

**Parameters**:
- `flowId`: Workflow ID
- `limit`: Number of records to return (optional, default 10)
- `offset`: Offset (optional, default 0)

---

## Execution Node Results

During workflow execution, each node's output result can be accessed via:

- `{{ $jobsMapByNodeKey.NODE_KEY.fieldName }}` - Access specific node's output field
- `$context.data` - Access trigger context data
- `$execution.createdAt` - Access execution creation time

## Execution Status

- `pending`: Pending execution
- `running`: Executing
- `completed`: Execution completed
- `failed`: Execution failed
- `canceled`: Canceled
