# Control Flow Nodes

## Payload Shape Rule

- In actual `createNode` / `updateNode` calls, keep common node fields at `values.*` and put control-flow-specific settings under `values.config.*`.
- In the tables below, `mode`, `rejectOnFalse`, `engine`, `condition`, and similar fields mean `values.config.<field>`.

## 1. Parallel Branch Node

### 节点用途
并行运行多个分支流程，支持多种执行模式控制分支结果的处理方式。

### 标准 type
`parallel`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'parallel'` |
| `mode` | string | 可选 | `'all'` | 分支执行模式 |

### mode 字段可选值

| 值 | 说明 | 行为 |
|----|------|------|
| `all` | 全部成功 | 所有分支成功后继续，任一分支失败则工作流失败 |
| `any` | 任一成功 | 任一分支成功后继续，忽略其他分支结果 |
| `race` | 竞速模式 | 任一分支成功或失败后立即决定 |
| `allSettled` | 全部完成 | 忽略失败，等待所有分支结束后继续 |

### 拓扑约束

1. **分支数量由下游节点定义**：配置中不包含分支数量字段，由后续节点的 `branchIndex` 隐式定义
2. **下游节点必须设置 branchIndex**：每个分支的第一个节点需设置不同的 `branchIndex`（从0开始）
3. **下游节点必须设置 upstreamId**：指向 parallel 节点的 id

### 完整配置示例

```json
{
  "key": "parallel_tasks",
  "type": "parallel",
  "title": "并行执行任务",
  "upstreamId": null,
  "mode": "all"
}
```

### 分支连接示例

```json
[
  {
    "key": "parallel_main",
    "type": "parallel",
    "mode": "all"
  },
  {
    "key": "branch_0_task",
    "type": "query",
    "upstreamId": "<parallelNodeId>",
    "branchIndex": 0
  },
  {
    "key": "branch_1_task",
    "type": "request",
    "upstreamId": "<parallelNodeId>",
    "branchIndex": 1
  }
]
```

### 常见错误

#### 错误1：下游节点缺少 branchIndex
```json
{
  "type": "query",
  "upstreamId": "<parallelNodeId>"
}
```
**问题**：未设置 `branchIndex`，无法确定属于哪个分支
**修正**：添加 `branchIndex` 字段

### Practical Validation Checklist

- [ ] `mode` 已根据业务需求设置
- [ ] 下游分支节点已设置 `branchIndex`
- [ ] 下游分支节点已设置 `upstreamId` 指向 parallel 节点

---

## 2. Loop Node

### 节点用途
对多组数据执行相同操作，支持遍历数组、按次数循环或遍历字符串字符。

### 标准 type
`loop`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'loop'` |
| `target` | string/number | ✅ 必填 | `1` | 循环目标（数组、数字次数或字符串） |
| `condition` | object/false | 可选 | `false` | 循环条件配置 |
| `exit` | number | 可选 | `0` | 循环内节点失败时的处理方式 |

### condition 子字段

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `checkpoint` | number | 可选 | `0` | 检查时机：0=每次开始前，1=每次结束后 |
| `continueOnFalse` | boolean | 可选 | `false` | 条件不满足时是否跳过继续下一项 |
| `calculation` | object | 条件必填 | - | 基础计算配置 |
| `expression` | string | 条件必填 | - | 表达式 |

### exit 字段可选值

| 值 | 说明 |
|----|------|
| `0` | 退出工作流 |
| `1` | 退出循环，继续工作流 |
| `2` | 继续下一项循环 |

### 拓扑约束

1. **循环内节点连接**：循环内的第一个节点需设置 `upstreamId` 指向 loop 节点
2. **循环变量访问**：
   - `{{$scopes.loop.item}}` - 当前循环项
   - `{{$scopes.loop.index}}` - 当前索引（从0开始）
3. **循环限制**：受 `WORKFLOW_LOOP_LIMIT` 保护，超出限制会导致节点错误

### 完整配置示例

```json
{
  "key": "loop_users",
  "type": "loop",
  "title": "遍历用户数组",
  "upstreamId": null,
  "target": "{{$context.users}}",
  "condition": false,
  "exit": 0
}
```

### 带条件的循环示例

```json
{
  "key": "loop_with_condition",
  "type": "loop",
  "title": "条件循环",
  "upstreamId": null,
  "target": "{{$context.items}}",
  "condition": {
    "checkpoint": 0,
    "continueOnFalse": false,
    "calculation": {
      "group": {
        "type": "and",
        "calculations": [
          { "calculator": "lt", "operands": ["{{$scopes.loop.index}}", 10] }
        ]
      }
    }
  },
  "exit": 1
}
```

### 常见错误

#### 错误1：target 为空或无效
```json
{
  "type": "loop",
  "target": null
}
```
**问题**：`target` 为空会导致循环无法执行
**修正**：确保 `target` 是有效的数组、数字或字符串

#### 错误2：循环内引用变量错误
```json
{
  "type": "update",
  "collection": "users",
  "params": {
    "filter": { "id": "{{$loop.item.id}}" }
  }
}
```
**问题**：应使用 `$scopes.loop.item` 而非 `$loop.item`
**修正**：使用 `{{$scopes.loop.item.id}}`

### Practical Validation Checklist

- [ ] `target` 已设置且为有效值
- [ ] `condition` 根据需要设置
- [ ] `exit` 已根据业务需求设置
- [ ] 循环内变量引用使用 `$scopes.loop.item` 和 `$scopes.loop.index`

---

## 3. Condition Node

### 节点用途
根据布尔计算结果决定"继续"或"退出"，或分支为"是"和"否"两个分支。

### 标准 type
`condition`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'condition'` |
| `rejectOnFalse` | boolean | ✅ 必填 | `false` | 条件为假时的行为 |
| `engine` | string | 可选 | `'basic'` | 计算引擎 |
| `calculation` | object | 条件必填 | - | 基础计算配置（engine=basic时） |
| `expression` | string | 条件必填 | - | 表达式（engine非basic时） |

### rejectOnFalse 行为

| 值 | 说明 | 拓扑要求 |
|----|------|----------|
| `true` | 条件为假时退出流程 | 只需"是"分支 |
| `false` | 分支为"是"和"否" | 必须创建两个下游分支节点 |

### 拓扑约束（rejectOnFalse=false 时）

1. **必须创建两个下游节点**：
   - YES 分支：`branchIndex=1`
   - NO 分支：`branchIndex=0`
2. **两个分支节点都必须设置 upstreamId**：指向 condition 节点的 id
3. **不要留下无分支的 condition 节点**

### 完整配置示例

```json
{
  "key": "check_inventory",
  "type": "condition",
  "title": "检查库存",
  "upstreamId": null,
  "rejectOnFalse": false,
  "engine": "basic",
  "calculation": {
    "group": {
      "type": "and",
      "calculations": [
        { "calculator": "gt", "operands": ["{{$context.stock}}", 0] }
      ]
    }
  }
}
```

### 分支连接示例

```json
[
  {
    "key": "check_stock",
    "type": "condition",
    "rejectOnFalse": false,
    "engine": "basic",
    "calculation": {
      "group": {
        "type": "and",
        "calculations": [
          { "calculator": "gt", "operands": ["{{$context.stock}}", 0] }
        ]
      }
    }
  },
  {
    "key": "yes_create_order",
    "type": "create",
    "upstreamId": "<conditionNodeId>",
    "branchIndex": 1
  },
  {
    "key": "no_notify",
    "type": "notification",
    "upstreamId": "<conditionNodeId>",
    "branchIndex": 0
  }
]
```

### Practical Validation Checklist

- [ ] `rejectOnFalse` 已显式设置
- [ ] `engine` 已设置（默认 `basic`）
- [ ] `calculation` 或 `expression` 已配置
- [ ] 当 `rejectOnFalse=false` 时，已创建两个下游分支节点
- [ ] YES 分支使用 `branchIndex=1`，NO 分支使用 `branchIndex=0`

---

## 4. Multi-Conditions Node

### 节点用途
多分支条件判断（switch模式），根据不同条件执行不同分支。

### 标准 type
`multi-conditions`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'multi-conditions'` |
| `conditions` | array | ✅ 必填 | `[{uid}]` | 条件配置数组 |
| `continueOnNoMatch` | boolean | 可选 | `false` | 无条件匹配时是否继续 |

### conditions 数组元素

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `uid` | string | ✅ 必填 | 条件唯一标识 |
| `title` | string | 可选 | 条件标签 |
| `engine` | string | 可选 | 计算引擎：`basic`/`math.js`/`formula.js` |
| `calculation` | object | 条件必填 | 基础计算配置（engine=basic时） |
| `expression` | string | 条件必填 | 表达式（engine非basic时） |

### 拓扑约束

1. **分支映射**：
   - condition 索引 `1..n` 映射到 `branchIndex=1..n`
   - 默认/无匹配分支使用 `branchIndex=0`
2. **每个条件对应一个分支**：需为每个条件创建对应的下游节点
3. **默认分支**：当 `continueOnNoMatch=false` 时，建议创建 `branchIndex=0` 的默认分支

### 完整配置示例

```json
{
  "key": "multi_check",
  "type": "multi-conditions",
  "title": "多条件判断",
  "upstreamId": null,
  "conditions": [
    {
      "uid": "cond1",
      "title": "已批准",
      "engine": "basic",
      "calculation": {
        "group": {
          "type": "and",
          "calculations": [
            { "calculator": "equal", "operands": ["{{$context.status}}", "approved"] }
          ]
        }
      }
    },
    {
      "uid": "cond2",
      "title": "已拒绝",
      "engine": "basic",
      "calculation": {
        "group": {
          "type": "and",
          "calculations": [
            { "calculator": "equal", "operands": ["{{$context.status}}", "rejected"] }
          ]
        }
      }
    }
  ],
  "continueOnNoMatch": false
}
```

### 常见错误

#### 错误1：conditions 为空数组
```json
{
  "type": "multi-conditions",
  "conditions": []
}
```
**问题**：空条件数组无意义
**修正**：添加至少一个条件

### Practical Validation Checklist

- [ ] `conditions` 已设置且非空
- [ ] 每个条件都有唯一的 `uid`
- [ ] `continueOnNoMatch` 已根据业务需求设置
- [ ] 下游分支节点已正确设置 `branchIndex`

---

## 5. End Node

### 节点用途
立即结束流程并设置结束状态。

### 标准 type
`end`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'end'` |
| `endStatus` | number | ✅ 必填 | `1` | 结束状态 |

### endStatus 字段可选值

| 值 | 常量 | 说明 |
|----|------|------|
| `1` | `JOB_STATUS.RESOLVED` | 成功 |
| `-1` | `JOB_STATUS.FAILED` | 失败 |

### 拓扑约束
- 作为分支终点，无下游节点
- 需设置 `upstreamId` 指向上游节点

### 完整配置示例

```json
{
  "key": "end_success",
  "type": "end",
  "title": "成功结束",
  "upstreamId": 1001,
  "endStatus": 1
}
```

### Practical Validation Checklist

- [ ] `endStatus` 已设置
- [ ] 作为分支终点使用

---

## 6. Delay Node

### 节点用途
延迟一段时间后继续或退出流程，可用于设置等待或超时。

### 标准 type
`delay`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'delay'` |
| `duration` | number | ✅ 必填 | `1` | 延时时长数值 |
| `unit` | number | 可选 | `60000` | 时间单位（毫秒） |
| `endStatus` | number | 可选 | `1` | 超时后的状态 |

### unit 字段可选值

| 值 | 单位 |
|----|------|
| `1000` | 秒 |
| `60000` | 分钟 |
| `3600000` | 小时 |
| `86400000` | 天 |
| `604800000` | 周 |

### endStatus 字段可选值

| 值 | 说明 |
|----|------|
| `1` | 成功并继续 |
| `-1` | 失败并退出 |

### 拓扑约束
- 仅适用于异步工作流
- 需设置 `upstreamId` 指向上游节点

### 完整配置示例

```json
{
  "key": "delay_5min",
  "type": "delay",
  "title": "延迟5分钟",
  "upstreamId": null,
  "duration": 5,
  "unit": 60000,
  "endStatus": 1
}
```

### 常见错误

#### 错误1：duration 为0或负数
```json
{
  "type": "delay",
  "duration": 0
}
```
**问题**：`duration` 应为正数
**修正**：设置有效的延时时长

### Practical Validation Checklist

- [ ] `duration` 已设置为正数
- [ ] `unit` 已根据需要设置
- [ ] `endStatus` 已根据业务需求设置
- [ ] 工作流为异步模式

---

## Practical Validation Checklist (All Control Flow Nodes)

- For `parallel`, ensure downstream nodes have distinct `branchIndex` values.
- For `loop`, validate `target` resolves to an array, number, or string at runtime.
- For `condition` with `rejectOnFalse=false`, always create both YES (`branchIndex=1`) and NO (`branchIndex=0`) branches.
- For `multi-conditions`, map condition indices to `branchIndex` correctly; add default branch (`branchIndex=0`) if needed.
- For `end`, confirm `endStatus` aligns with workflow success/failure semantics.
- For `delay`, verify workflow is async and `duration` is positive.
```

---

## Practical Validation Checklist

- Ensure branch topology is valid before running: `parallel`/`multi-conditions` depend on downstream `branchIndex`.
- Use `condition.rejectOnFalse=true` only when a false result should terminate workflow immediately.
- If `condition.rejectOnFalse=false`, verify both `branchIndex=1` and `branchIndex=0` downstream nodes exist.
- For `loop`, define clear `exit` strategy and avoid unbounded target data.
- For `delay`, verify workflow is async and unit/duration produce expected wait time.
