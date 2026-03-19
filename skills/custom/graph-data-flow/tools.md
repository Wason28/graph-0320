# Tools Reference

## Workflow Lifecycle Management Tools

### Workflow Creation

**Tool Function**: `createFlow`

**Parameters**:
- `projectId`: Required project ID. The tool prefixes the workflow key with `projectId_`
- `values`: Workflow creation parameters. Trigger-specific fields must go under `values.config`

**Example**:
```javascript
{
  projectId: "proj_1",
  values: {
    "title": "Workflow Title",
    "type": "collection",
    "enabled": true,
    "config": {
      "collection": "users",
      "mode": 1,
      "condition": {},
      "appends": []
    }
  }
}
```

---

Repo note:
- In this project, workflow persistence is already abstracted by the tool layer and `FlowService`
- You should not ask the user for low-level resource names like `workflows` / `flow_nodes`
- When write tools are available, prefer direct creation in the system over asking whether to output JSON manually
- Workflow enable/disable also goes through `updateFlow`; do not assume separate `enableFlow` / `disableFlow` tools exist
- After create/update/delete, verify the persisted result with `getFlow` or `listFlows`

---

### Workflow Activation / Deactivation

**Tool Function**: `updateFlow`

**Parameters**:
- `flowId`: Workflow ID
- `values.enabled`: `true` to enable, `false` to disable

**Example**:
```javascript
{
  flowId: 123,
  values: {
    enabled: true
  }
}
```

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

**Behavior Notes**:
- Trigger-specific edits still go under `values.config`
- If the tool returns `reason=executed_workflow_revision_locked`, the current executed revision cannot be edited; the next action is `create_or_switch_revision`

---

## Workflow Node Management

### Create Workflow Node

**Tool Function**: `createNode`

**Parameters**:
- `flowId`: Workflow ID
- `values`: Node creation parameters. Keep common fields such as `key`, `type`, `title`, `upstreamId`, `branchIndex` at the root, and put node-specific settings under `values.config`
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
      "usingAssignFormSchema": false,
      "params": {
        "values": {
          "name": "John Doe",
          "email": "johndoe@example.com",
          "status": "active"
        },
        "appends": []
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
- `values`: Node update parameters. Node-specific edits still belong in `values.config`, except `output` may be authored with top-level `value` and is normalized into `config.value`
- `output` is reserved for called workflow / subflow return values; do not use it as a generic "end with payload" node in ordinary workflows

---

### Delete Workflow Node

**Tool Function**: `deleteNode`

**Parameters**:
- `flowId`: Workflow ID
- `nodeId`: Node ID

---

## Direct-vs-JSON Rule

- If `createFlow` / `createNode` / `updateNode` are available, implement the workflow directly.
- If `updateFlow` is available, use it for enable/disable and ordinary workflow edits.
- Only fall back to JSON/node checklist output when:
  - the user explicitly asks for export-only output, or
  - write tools are unavailable in the current manager context.
- Do not ask the user to choose between these two modes by default when direct write is already supported.

## Workflow Execution Management

### Manual Trigger Workflow

Only use this tool if it is present in the current manager tool list.

**Tool Function**: `executeFlow`

**Parameters**:
- `flowId`: Workflow ID
- `context`: Trigger context data (optional). This will be sent to NocoBase as the `values` payload of `workflows:execute`
- `autoRevision`: Whether to auto-create a new revision after the first manual execution (optional)

**Behavior Notes**:
- This tool maps to NocoBase `POST /workflows:execute?filterByTk=<flowId>`
- The request body shape is `{ "values": <context> }`
- Manual execution is most suitable for workflows that support manual triggering or debugging from workflow configuration

**Example**:
```javascript
{
  flowId: 123,
  context: {
    orderId: "SO-2026-0001",
    operator: "admin"
  },
  autoRevision: true
}
```

---

### Get Execution History

Only use this tool if it is present in the current manager tool list.

**Tool Function**: `getFlowExecutions`

**Parameters**:
- `flowId`: Workflow ID
- `limit`: Number of records to return (optional, default 10)
- `offset`: Offset (optional, default 0)

**Behavior Notes**:
- This tool maps to NocoBase `GET /executions:list`
- Records are filtered by `workflowId=<flowId>`
- Results are sorted by `-id` so newer executions come first
- `offset` is converted internally into `page` / `pageSize` for the NocoBase API

**Example**:
```javascript
{
  flowId: 123,
  limit: 20,
  offset: 40
}
```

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
