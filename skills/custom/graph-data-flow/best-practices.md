# Best Practices

## Payload Wrapper Rule

- For `createNode` / `updateNode`, keep shared node fields at `values.*` and place node-specific settings under `values.config.*`.
- For `createFlow` / `updateFlow`, keep trigger-specific settings under `values.config.*`.
- After writes, use `getFlow` or `listFlows` to confirm the saved workflow still has complete trigger config and a valid node chain.

## Node Configuration Completeness Constraint (Important)

**When configuring nodes, must use all available parameters as completely as possible to ensure configuration comprehensiveness.**

Specific requirements:
- **Parameter Completeness**: For each configured node, check and include all relevant parameters, avoid missing necessary configuration items
- **Collection Relationships**: Ensure correct configuration of collection names, association fields, and other collection relationship parameters
- **Default Value Awareness**: Understand each parameter's default value, explicitly set key parameters to avoid unexpected behavior
- **Configuration Validation**: Before submitting configuration, validate against complete parameter list for node type

**Example Comparison**:

❌ **Incomplete Configuration**:
```json
{
  "type": "query",
  "collection": "users",
  "params": {
    "filter": { "status": "active" }
  }
}
```

✅ **Complete Configuration**:
```json
{
  "type": "query",
  "collection": "users",
  "multiple": true,
  "failOnEmpty": false,
  "params": {
    "filter": { "status": "active" },
    "sort": [{ "field": "createdAt", "direction": "desc" }],
    "page": 1,
    "pageSize": 20,
    "appends": ["profile", "roles"]
  }
}
```

---

## Node Connection

Use variable reference syntax `{{ $jobsMapByNodeKey.NODE_KEY.fieldName }}` to connect upstream and downstream nodes.

---

## Error Handling

Reasonably use `failOnEmpty` parameter in Query nodes to control error handling behavior.

---

## Performance Considerations

- For large data updates, use `individualHooks: false` for batch updates
- Reasonably use `params.appends` to preload associated data
- Use pagination parameters to avoid querying too much data at once

---

## Naming Conventions

- Give nodes meaningful titles
- Use clear collection name format `dataSource:collectionName`
- **Collection Name Usage Note**: In workflow configuration, **must use `name` field** as `collection` parameter value, not `collection_name` field.

---

## Design Principles

- **Single Responsibility**: Each workflow focuses on solving specific business problems
- **Modularity**: Break complex processes into multiple simple nodes
- **Fault Tolerance**: Reasonably set error handling and retry mechanisms
- **Maintainability**: Use clear node naming and comments
