# Data Operations Nodes

## Payload Shape Rule

- In actual `createNode` / `updateNode` calls, keep common node fields at `values.*` (`key`, `type`, `title`, `upstreamId`, `branchIndex`).
- Put data-operation-specific settings under `values.config.*`.
- In the tables below, `collection` means `values.config.collection`, and `params.*` means `values.config.params.*`.

## 1. Create Node

### 节点用途
在指定数据表中创建新记录，支持字段值配置和关联数据预加载。

### 标准 type
`create`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'create'` |
| `collection` | string | ✅ 必填 | - | 目标数据表标识，格式：`dataSourceName:collectionName` 或 `collectionName` |
| `usingAssignFormSchema` | boolean | 可选 | `false` | 是否使用表单Schema配置模式 |
| `assignFormSchema` | object | 条件必填 | `{}` | 表单配置对象，当 `usingAssignFormSchema=true` 时使用 |
| `params.values` | object | 条件必填 | `{}` | 字段值键值对，当 `usingAssignFormSchema=false` 时使用 |
| `params.appends` | string[] | 可选 | `[]` | 预加载关联字段路径数组 |

### 结构约束

1. **两种配置模式互斥**：
   - 新模式 (`usingAssignFormSchema: true`)：使用 `assignFormSchema` 配置字段值
   - 旧模式 (`usingAssignFormSchema: false`)：使用 `params.values` 配置字段值

2. **collection 格式**：
   - 支持简单格式：`users`
   - 支持数据源格式：`main:users`

3. **params.values 结构**：
   - 键为字段名，值为字段值
   - 支持变量表达式：`"{{$jobsMapByNodeKey.query.id}}"`

4. **params.appends 格式**：
   - 支持单层关联：`["profile"]`
   - 支持嵌套关联：`["profile", "roles", "posts.author"]`

### 拓扑约束
- 无分支约束
- 需设置 `upstreamId` 指向上游节点（首个节点除外）

### 完整配置示例（新模式 - 推荐）

```json
{
  "key": "create_order",
  "type": "create",
  "title": "创建订单",
  "upstreamId": null,
  "collection": "orders",
  "usingAssignFormSchema": true,
  "assignFormSchema": {
    "name": "grid",
    "type": "void",
    "x-component": "Grid",
    "x-initializer": "assignFieldValuesForm:configureFields",
    "properties": {
      "field_customer": {
        "type": "void",
        "x-component": "Grid.Row",
        "properties": {
          "customer": {
            "type": "string",
            "title": "客户",
            "x-component": "CollectionField",
            "x-decorator": "FormItem",
            "x-collection-field": "orders.customer",
            "default": "{{$context.data.customerId}}"
          }
        }
      }
    }
  },
  "params": {
    "appends": ["customer", "items"]
  }
}
```

### 完整配置示例（旧模式）

```json
{
  "key": "create_user",
  "type": "create",
  "title": "创建用户",
  "upstreamId": 1001,
  "collection": "users",
  "usingAssignFormSchema": false,
  "params": {
    "values": {
      "nickname": "{{$context.data.userName}}",
      "email": "{{$context.data.userEmail}}",
      "status": "active",
      "roleId": "{{$jobsMapByNodeKey.query_role.id}}"
    },
    "appends": ["profile", "roles"]
  }
}
```

### 常见错误

#### 错误1：使用旧字段名
```json
{
  "type": "create",
  "collection": "users",
  "params": {
    "values": { "name": "John" }
  }
}
```
**问题**：缺少 `usingAssignFormSchema` 字段，UI回显可能异常
**修正**：显式设置 `usingAssignFormSchema: false`

#### 错误2：两种模式混用
```json
{
  "type": "create",
  "collection": "users",
  "usingAssignFormSchema": true,
  "params": {
    "values": { "name": "John" }
  }
}
```
**问题**：`usingAssignFormSchema: true` 时 `params.values` 不会生效
**修正**：使用 `assignFormSchema` 或设置 `usingAssignFormSchema: false`

#### 错误3：最小配置
```json
{
  "type": "create",
  "collection": "users"
}
```
**问题**：缺少完整字段，UI回显不稳定
**修正**：补充 `usingAssignFormSchema`、`params.appends` 等字段

### Practical Validation Checklist

- [ ] `collection` 字段已设置且格式正确
- [ ] `usingAssignFormSchema` 已显式设置（推荐 `false` 以便直接配置 values）
- [ ] `params.values` 或 `assignFormSchema` 已配置字段值
- [ ] `params.appends` 已设置（无关联时设为 `[]`）
- [ ] 变量引用语法正确：`{{$jobsMapByNodeKey.nodeKey.field}}`
- [ ] `upstreamId` 已正确设置（首个节点除外）

---

## 2. Update Node

### 节点用途
更新指定数据表中符合条件的记录，支持批量更新和逐条更新两种模式。

### 标准 type
`update`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'update'` |
| `collection` | string | ✅ 必填 | - | 目标数据表标识，格式：`dataSourceName:collectionName` 或 `collectionName` |
| `usingAssignFormSchema` | boolean | 可选 | `false` | 是否使用表单Schema配置模式 |
| `assignFormSchema` | object | 条件必填 | `{}` | 表单配置对象，当 `usingAssignFormSchema=true` 时使用 |
| `params.filter` | object | ✅ 必填 | - | 过滤条件，用于筛选要更新的记录 |
| `params.values` | object | 条件必填 | `{}` | 要更新的字段值键值对，当 `usingAssignFormSchema=false` 时使用 |
| `params.individualHooks` | boolean | 可选 | `false` | 更新模式：`false`=批量更新，`true`=逐条更新 |

### 结构约束

1. **filter 必须有值**：避免全表更新的风险
2. **两种配置模式互斥**：
   - 新模式 (`usingAssignFormSchema: true`)：使用 `assignFormSchema` 配置字段值
   - 旧模式 (`usingAssignFormSchema: false`)：使用 `params.values` 配置字段值

3. **individualHooks 模式差异**：

| 值 | 模式 | 性能 | 触发工作流 | 审计日志 | 适用场景 |
|---|------|------|----------|---------|---------|
| `false` (默认) | 批量更新 | 高性能 | 否 | 否 | 大量数据更新 |
| `true` | 逐条更新 | 较慢 | 是 | 是 | 少量数据、需要触发联动 |

4. **返回结果**：返回更新的记录数量（number），不提供记录数据给下游

### 拓扑约束
- 无分支约束
- 需设置 `upstreamId` 指向上游节点（首个节点除外）
- **注意**：update节点不提供记录数据给下游节点使用（与create节点不同）

### 完整配置示例（批量更新）

```json
{
  "key": "update_order_status",
  "type": "update",
  "title": "更新订单状态",
  "upstreamId": 1001,
  "collection": "orders",
  "usingAssignFormSchema": false,
  "params": {
    "filter": {
      "id": "{{$context.data.orderId}}"
    },
    "values": {
      "status": "completed",
      "completedAt": "{{$nDate.now}}"
    },
    "individualHooks": false
  }
}
```

### 完整配置示例（逐条更新 - 触发联动工作流）

```json
{
  "key": "update_user_points",
  "type": "update",
  "title": "逐条更新用户积分",
  "upstreamId": 2001,
  "collection": "users",
  "usingAssignFormSchema": false,
  "params": {
    "filter": {
      "status": "active"
    },
    "values": {
      "points": "{{$jobsMapByNodeKey.calc_points.newPoints}}"
    },
    "individualHooks": true
  }
}
```

### 常见错误

#### 错误1：filter 为空导致全表更新
```json
{
  "type": "update",
  "collection": "users",
  "params": {
    "filter": {},
    "values": { "status": "inactive" }
  }
}
```
**问题**：空 filter 会更新所有记录，极其危险
**修正**：必须设置明确的过滤条件

#### 错误2：缺少 usingAssignFormSchema 字段
```json
{
  "type": "update",
  "collection": "users",
  "params": {
    "filter": { "id": 1 },
    "values": { "status": "active" }
  }
}
```
**问题**：UI回显可能异常
**修正**：显式设置 `usingAssignFormSchema: false`

#### 错误3：期望获取更新后的记录数据
```json
{
  "type": "update",
  "key": "update_record",
  "collection": "users",
  "params": { "filter": { "id": 1 }, "values": { "status": "active" } }
}
```
下游节点引用：`{{$jobsMapByNodeKey.update_record.name}}`

**问题**：update节点只返回更新数量，不返回记录数据
**修正**：如需获取更新后的记录，需要额外添加query节点

### Practical Validation Checklist

- [ ] `collection` 字段已设置且格式正确
- [ ] `params.filter` 已设置明确的过滤条件（禁止空对象）
- [ ] `usingAssignFormSchema` 已显式设置（推荐 `false`）
- [ ] `params.values` 已配置要更新的字段值
- [ ] `params.individualHooks` 已根据业务需求设置
- [ ] 明确 update 节点不提供记录数据给下游
- [ ] `upstreamId` 已正确设置（首个节点除外）

---

## 3. Destroy Node

### 节点用途
删除指定数据表中符合条件的记录，支持变量过滤条件。

### 标准 type
`destroy`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'destroy'` |
| `collection` | string | ✅ 必填 | - | 目标数据表标识，格式：`dataSourceName:collectionName` 或 `collectionName` |
| `params.filter` | object | ✅ 必填 | - | 过滤条件，用于筛选要删除的记录 |

### 结构约束

1. **filter 必须有值**：避免全表删除的风险（极其危险）
2. **filter 支持变量**：可使用 `{{$context.data.id}}` 等变量表达式
3. **filter 支持复杂条件**：支持 `$and`、`$or` 逻辑运算符

### 拓扑约束
- 无分支约束
- 需设置 `upstreamId` 指向上游节点（首个节点除外）
- **注意**：destroy节点只返回删除数量，不返回被删除的记录数据

### 完整配置示例

```json
{
  "key": "delete_inactive_users",
  "type": "destroy",
  "title": "删除非活跃用户",
  "upstreamId": 1001,
  "collection": "users",
  "params": {
    "filter": {
      "$and": [
        { "status": "inactive" },
        { "lastLoginAt": { "$lt": "2023-01-01" } }
      ]
    }
  }
}
```

### 完整配置示例（使用变量）

```json
{
  "key": "delete_order",
  "type": "destroy",
  "title": "删除订单",
  "upstreamId": 2001,
  "collection": "orders",
  "params": {
    "filter": {
      "id": "{{$context.data.orderId}}"
    }
  }
}
```

### 常见错误

#### 错误1：filter 为空导致全表删除
```json
{
  "type": "destroy",
  "collection": "users",
  "params": {
    "filter": {}
  }
}
```
**问题**：空 filter 会删除所有记录，极其危险
**修正**：必须设置明确的过滤条件

#### 错误2：缺少 params 字段
```json
{
  "type": "destroy",
  "collection": "users"
}
```
**问题**：缺少 params.filter，可能导致意外行为
**修正**：显式设置 `params.filter`

#### 错误3：期望获取被删除的记录数据
```json
{
  "type": "destroy",
  "key": "delete_record",
  "collection": "users",
  "params": { "filter": { "id": 1 } }
}
```
下游节点引用：`{{$jobsMapByNodeKey.delete_record.name}}`

**问题**：destroy节点只返回删除数量，不返回被删除的记录数据
**修正**：如需获取被删除的记录数据，需要在删除前先query

### 与 Update 节点的差异

| 特性 | Destroy 节点 | Update 节点 |
|------|-------------|-------------|
| `params.filter` | 有 | 有 |
| `params.values` | 无 | 有 |
| `params.individualHooks` | 无 | 有 |
| `usingAssignFormSchema` | 无 | 有 |
| 返回结果 | 删除记录数 | 更新记录数 |

### Practical Validation Checklist

- [ ] `collection` 字段已设置且格式正确
- [ ] `params.filter` 已设置明确的过滤条件（禁止空对象）
- [ ] 明确 destroy 节点只返回删除数量，不返回记录数据
- [ ] `upstreamId` 已正确设置（首个节点除外）
- [ ] 生产环境建议先query确认要删除的记录

---

## 4. Query Node

### 节点用途
查询指定数据表中的记录，支持过滤、排序、分页和关联预加载。查询结果可供下游节点使用。

### 标准 type
`query`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'query'` |
| `collection` | string | ✅ 必填 | - | 目标数据表标识，格式：`dataSourceName:collectionName` 或 `collectionName` |
| `multiple` | boolean | ✅ 必填 | `false` | 结果类型：`false`=单条记录，`true`=多条记录数组 |
| `failOnEmpty` | boolean | 可选 | `false` | 查询结果为空时是否让工作流失败退出 |
| `params.filter` | object | 可选 | - | 过滤条件，支持变量表达式 |
| `params.sort` | array | 可选 | `[]` | 排序规则数组 |
| `params.page` | number | 可选 | `1` | 页码 |
| `params.pageSize` | number | 可选 | `20` | 每页记录数 |
| `params.appends` | string[] | 可选 | `[]` | 预加载的关联字段路径数组 |

### 结构约束

1. **multiple 决定返回类型**：
   - `false`（默认）：返回单条记录对象或 `null`
   - `true`：返回记录数组（可能为空数组）

2. **failOnEmpty 行为**：
   - `false`（默认）：结果为空时继续执行
   - `true`：结果为空时节点失败，工作流终止

3. **sort 数组元素结构**：
   ```json
   { "field": "createdAt", "direction": "desc" }
   ```
   - `field`: 字段名（必填）
   - `direction`: `asc` 或 `desc`（可选，默认 `asc`）

4. **appends 自动处理**：会自动添加父级字段路径（如 `comments.author` 会同时添加 `comments`）

### 拓扑约束
- 无分支约束
- 需设置 `upstreamId` 指向上游节点（首个节点除外）
- **重要**：query节点返回的记录数据可供下游节点通过 `{{$jobsMapByNodeKey.nodeKey.fieldName}}` 引用

### 完整配置示例（查询单条记录）

```json
{
  "key": "query_user",
  "type": "query",
  "title": "查询用户",
  "upstreamId": null,
  "collection": "users",
  "multiple": false,
  "failOnEmpty": true,
  "params": {
    "filter": {
      "id": "{{$context.data.userId}}"
    },
    "appends": ["profile", "roles"]
  }
}
```

### 完整配置示例（查询多条记录）

```json
{
  "key": "query_active_users",
  "type": "query",
  "title": "查询活跃用户",
  "upstreamId": 1001,
  "collection": "users",
  "multiple": true,
  "failOnEmpty": false,
  "params": {
    "filter": {
      "status": "active"
    },
    "sort": [
      { "field": "createdAt", "direction": "desc" }
    ],
    "page": 1,
    "pageSize": 10,
    "appends": ["profile", "posts"]
  }
}
```

### 常见错误

#### 错误1：multiple 设置错误导致下游处理异常
```json
{
  "type": "query",
  "collection": "users",
  "multiple": false,
  "params": { "filter": { "status": "active" } }
}
```
下游节点：`{{$jobsMapByNodeKey.query_users.length}}`

**问题**：`multiple: false` 返回单条记录，没有 `length` 属性
**修正**：需要多条记录时设置 `multiple: true`

#### 错误2：failOnEmpty 导致工作流意外终止
```json
{
  "type": "query",
  "collection": "users",
  "multiple": false,
  "failOnEmpty": true,
  "params": { "filter": { "status": "active" } }
}
```
**问题**：如果查询结果为空，工作流会失败终止
**修正**：仅在业务要求必须有结果时设置 `failOnEmpty: true`

#### 错误3：缺少 appends 导致关联数据为空
```json
{
  "type": "query",
  "collection": "orders",
  "params": { "filter": { "id": 1 } }
}
```
下游节点：`{{$jobsMapByNodeKey.query_order.customer.name}}`

**问题**：未预加载 `customer` 关联，下游引用为空
**修正**：添加 `params.appends: ["customer"]`

### 下游引用方式

```json
// 单条记录 (multiple: false)
{{$jobsMapByNodeKey.query_user.name}}
{{$jobsMapByNodeKey.query_user.profile.avatar}}

// 多条记录 (multiple: true)
{{$jobsMapByNodeKey.query_users[0].name}}
// 在循环节点中遍历
{{$jobsMapByNodeKey.query_users}}
```

### Practical Validation Checklist

- [ ] `collection` 字段已设置且格式正确
- [ ] `multiple` 已根据业务需求显式设置
- [ ] `failOnEmpty` 已根据业务需求设置
- [ ] `params.filter` 已设置（无条件时可省略）
- [ ] `params.sort` 已设置（需要排序时）
- [ ] `params.appends` 已设置需要的关联字段
- [ ] `upstreamId` 已正确设置（首个节点除外）
- [ ] 下游节点引用方式与 `multiple` 设置匹配

---

## 5. SQL Action Node

### 节点用途
在数据库中执行原生SQL语句，支持变量替换。适用于复杂查询或批量操作场景。

### 标准 type
`sql`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'sql'` |
| `dataSource` | string | ✅ 必填 | `'main'` | 数据源名称，必须是数据库类型 |
| `sql` | string | ✅ 必填 | - | SQL语句，支持变量表达式 |
| `withMeta` | boolean | 可选 | `false` | 是否在结果中包含查询元信息 |

### 结构约束

1. **dataSource 必须是数据库类型**：非数据库类型数据源会执行失败
2. **sql 支持变量替换**：可使用 `{{$context.data.field}}` 等变量表达式
3. **withMeta 返回格式**：
   - `false`（默认）：返回 `[result]`
   - `true`：返回 `[result, meta]`

### 拓扑约束
- 无分支约束
- 需设置 `upstreamId` 指向上游节点（首个节点除外）
- 返回结果可供下游节点使用

### 完整配置示例

```json
{
  "key": "sql_query_users",
  "type": "sql",
  "title": "SQL查询用户",
  "upstreamId": null,
  "dataSource": "main",
  "sql": "SELECT * FROM users WHERE status = '{{$context.data.status}}' ORDER BY created_at DESC LIMIT 10",
  "withMeta": false
}
```

### 完整配置示例（带元信息）

```json
{
  "key": "sql_update_batch",
  "type": "sql",
  "title": "批量更新SQL",
  "upstreamId": 1001,
  "dataSource": "main",
  "sql": "UPDATE orders SET status = 'processed' WHERE created_at < '{{$context.data.cutoffDate}}'",
  "withMeta": true
}
```

### 常见错误

#### 错误1：使用非数据库数据源
```json
{
  "type": "sql",
  "dataSource": "api_source",
  "sql": "SELECT * FROM users"
}
```
**问题**：非数据库类型数据源无法执行SQL
**修正**：确保 `dataSource` 指向数据库类型的数据源

#### 错误2：SQL注入风险
```json
{
  "type": "sql",
  "sql": "SELECT * FROM users WHERE name = '{{$context.data.name}}'"
}
```
**问题**：直接拼接变量可能导致SQL注入
**修正**：使用参数化查询或确保输入已转义

#### 错误3：缺少 dataSource 字段
```json
{
  "type": "sql",
  "sql": "SELECT * FROM users"
}
```
**问题**：未显式设置 `dataSource`，依赖默认值
**修正**：显式设置 `dataSource: "main"`

### 下游引用方式

```json
// 查询结果（数组）
{{$jobsMapByNodeKey.sql_query_users[0].id}}
{{$jobsMapByNodeKey.sql_query_users[0].name}}

// 带 withMeta 的结果
{{$jobsMapByNodeKey.sql_update_batch[0]}}  // result
{{$jobsMapByNodeKey.sql_update_batch[1]}}  // meta
```

### Practical Validation Checklist

- [ ] `dataSource` 已设置且为数据库类型
- [ ] `sql` 语句已正确编写
- [ ] 变量引用语法正确
- [ ] `withMeta` 已根据需要设置
- [ ] `upstreamId` 已正确设置（首个节点除外）
- [ ] 注意SQL注入风险，建议使用参数化查询

---

## 6. Aggregate Node

### 节点用途
对数据表记录或关联记录进行聚合计算，支持计数、求和、平均值、最大值、最小值等操作。

### 标准 type
`aggregate`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'aggregate'` |
| `aggregator` | string | ✅ 必填 | `'count'` | 聚合函数：`count`/`sum`/`avg`/`min`/`max` |
| `associated` | boolean | ✅ 必填 | `false` | 目标类型：`false`=数据表数据，`true`=关联数据 |
| `collection` | string | 条件必填 | - | 数据表标识（当 `associated=false` 时必填） |
| `association` | object | 条件必填 | - | 关联配置（当 `associated=true` 时必填） |
| `params.field` | string | ✅ 必填 | - | 聚合字段名称 |
| `params.distinct` | boolean | 可选 | `false` | 是否去重（仅 `count` 时有效） |
| `params.filter` | object | 可选 | - | 过滤条件 |
| `precision` | number | 可选 | `2` | 结果精度（小数位数，范围0-14） |

### 结构约束

1. **aggregator 可选值**：
   - `count` - 计数
   - `sum` - 求和
   - `avg` - 平均值
   - `min` - 最小值
   - `max` - 最大值

2. **associated 决定目标类型**：
   - `false`（默认）：对数据表数据进行聚合，需设置 `collection`
   - `true`：对关联数据进行聚合，需设置 `association`

3. **association 结构**：
   - `name`: 关联字段名称
   - `associatedKey`: 主键数据路径（如 `{{$context.data.id}}`）
   - `associatedCollection`: 关联数据表名称

4. **distinct 仅 count 有效**：仅在 `aggregator='count'` 时可见

5. **precision 范围**：0-14，服务端会做边界处理

### 拓扑约束
- 无分支约束
- 需设置 `upstreamId` 指向上游节点（首个节点除外）
- 返回聚合结果（number）可供下游节点使用

### 完整配置示例（数据表聚合）

```json
{
  "key": "count_active_posts",
  "type": "aggregate",
  "title": "统计活跃文章数",
  "upstreamId": null,
  "aggregator": "count",
  "associated": false,
  "collection": "posts",
  "params": {
    "field": "id",
    "distinct": true,
    "filter": { "status": "published" }
  },
  "precision": 0
}
```

### 完整配置示例（关联数据聚合）

```json
{
  "key": "sum_user_orders",
  "type": "aggregate",
  "title": "计算用户订单总额",
  "upstreamId": 1001,
  "aggregator": "sum",
  "associated": true,
  "collection": "users",
  "association": {
    "name": "orders",
    "associatedKey": "{{$context.data.userId}}",
    "associatedCollection": "orders"
  },
  "params": {
    "field": "amount",
    "filter": { "status": "paid" }
  },
  "precision": 2
}
```

### 常见错误

#### 错误1：associated 与 collection/association 不匹配
```json
{
  "type": "aggregate",
  "aggregator": "sum",
  "associated": false,
  "association": {
    "name": "orders",
    "associatedKey": "{{$context.data.userId}}"
  }
}
```
**问题**：`associated: false` 时不应设置 `association`
**修正**：设置 `associated: true` 或移除 `association`

#### 错误2：distinct 用于非 count 聚合
```json
{
  "type": "aggregate",
  "aggregator": "sum",
  "params": {
    "field": "amount",
    "distinct": true
  }
}
```
**问题**：`distinct` 仅对 `count` 有效
**修正**：移除 `distinct` 或改用 `aggregator: "count"`

#### 错误3：聚合字段类型不匹配
```json
{
  "type": "aggregate",
  "aggregator": "sum",
  "params": {
    "field": "status"
  }
}
```
**问题**：`sum` 需要数值类型字段
**修正**：选择数值类型字段或改用 `count`

### 下游引用方式

```json
// 聚合结果（number）
{{$jobsMapByNodeKey.count_posts}}
{{$jobsMapByNodeKey.sum_amount}}
```

### Practical Validation Checklist

- [ ] `aggregator` 已正确设置
- [ ] `associated` 与 `collection`/`association` 匹配
- [ ] `params.field` 字段类型与 `aggregator` 匹配
- [ ] `params.distinct` 仅在 `count` 时使用
- [ ] `precision` 已设置（默认2）
- [ ] `upstreamId` 已正确设置（首个节点除外）

---

## Practical Validation Checklist (All Data Operations)

- For `create`, set `usingAssignFormSchema` explicitly and configure `params.values` or `assignFormSchema`.
- For `update` and `destroy`, always provide explicit `params.filter`; never run with empty filter in production.
- For `query`, decide `multiple` and `failOnEmpty` explicitly to avoid ambiguous downstream behavior.
- For `sql`, ensure `dataSource` is database type and avoid SQL injection risks.
- For `aggregate`, set `precision` and verify `params.field` data type matches selected `aggregator`.
- Keep `appends` shallow to control query performance.
