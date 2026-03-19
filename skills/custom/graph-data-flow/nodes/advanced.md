# Advanced Nodes

## Payload Shape Rule

- In actual `createNode` / `updateNode` calls, keep common node fields at `values.*` and put advanced-node-specific settings under `values.config.*`.
- Exception: `output` may be authored as top-level `values.value`, and the tool layer will normalize it into `values.config.value`.
- Important: `output` is for called workflow / subflow return values, not a generic ordinary-workflow terminal node.
- In the tables below, `content`, `arguments`, `value`, `target`, and similar fields mean `values.config.<field>` unless explicitly noted otherwise.

## 1. JavaScript Script Node

### 节点用途
执行JavaScript脚本进行复杂逻辑处理，支持参数传递和超时控制。

### 当前项目状态
当前项目未安装 NocoBase JavaScript workflow plugin，因此 `script` 节点当前不可用。
在本项目中不要创建 `script` 节点；只有在用户明确说明插件已安装后才可使用。

### 标准 type
`script`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'script'` |
| `content` | string | ✅ 必填 | - | JavaScript脚本内容 |
| `arguments` | array | 可选 | `[]` | 传递给脚本的参数数组 |
| `arguments[].name` | string | ✅ 必填 | - | 参数名称 |
| `arguments[].value` | any | ✅ 必填 | - | 参数值，支持变量引用 |
| `timeout` | number | 可选 | `0` | 脚本执行超时时间（毫秒），0表示无超时限制 |
| `continue` | boolean | 可选 | `false` | 抛出异常时是否继续执行工作流 |

### 结构约束

1. **脚本执行环境**：
   - 通过 `args` 对象访问传递的参数
   - 返回值成为节点结果
   - 支持所有 JavaScript 语法

2. **变量引用**：`arguments[].value` 支持工作流变量

### 拓扑约束
- 无分支约束
- 需设置 `upstreamId` 指向上游节点（首个节点除外）
- 返回脚本执行结果供下游节点使用

### 完整配置示例

```json
{
  "key": "execute_script",
  "type": "script",
  "title": "执行脚本",
  "upstreamId": null,
  "content": "return args.a + args.b;",
  "timeout": 5000,
  "continue": false,
  "arguments": [
    { "name": "a", "value": "{{$context.valueA}}" },
    { "name": "b", "value": "{{$context.valueB}}" }
  ]
}
```

### 常见错误

#### 错误1：缺少 content 字段
```json
{
  "type": "script",
  "arguments": [{ "name": "a", "value": 1 }]
}
```
**问题**：未设置 `content`，脚本无法执行
**修正**：添加 `content` 字段

#### 错误2：arguments 中 name 重复
```json
{
  "type": "script",
  "arguments": [
    { "name": "a", "value": 1 },
    { "name": "a", "value": 2 }
  ]
}
```
**问题**：参数名称重复会导致冲突
**修正**：确保每个参数的 `name` 唯一

### Practical Validation Checklist

- [ ] `content` 已设置
- [ ] `arguments` 中的 `name` 唯一
- [ ] `timeout` 已根据需要设置
- [ ] `continue` 已根据业务需求设置
- [ ] `upstreamId` 已正确设置（首个节点除外）

---

## 2. Manual Node (Manual Approval)

### 节点用途
人工审批/干预节点，需要指定人员处理才能继续流程。

### 标准 type
`manual`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'manual'` |
| `assignees` | array | ✅ 必填 | `[]` | 指定处理任务的用户ID数组 |
| `mode` | number | 可选 | `1` | 多人分配模式 |
| `title` | string | 可选 | 节点标题 | 任务标题 |
| `schema` | object | 可选 | `null` | 用户界面配置（Schema） |
| `forms` | object | 可选 | `{}` | 表单配置对象 |

### mode 字段可选值

| 值 | 说明 |
|----|------|
| `0` | 协作模式（单人共享处理） |
| `1` | 全部需要处理（全部审批） |
| `-1` | 任意一人可处理（任意审批） |
| 正数 | 百分比全部完成 |
| 负数 | 百分比任意完成 |

### forms 子字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `forms[].type` | string | ✅ 必填 | 表单类型：`custom`/`create`/`update` |
| `forms[].actions` | array | 可选 | 表单操作配置 |
| `forms[].options` | object | 可选 | 表单选项 |

### 拓扑约束
- 无分支约束
- 需设置 `upstreamId` 指向上游节点（首个节点除外）
- 需要人工干预才能继续

### 完整配置示例

```json
{
  "key": "manual_approval",
  "type": "manual",
  "title": "审批节点",
  "upstreamId": null,
  "assignees": [1, 2, 3],
  "mode": 1,
  "title": "请审批此申请",
  "forms": {
    "approval_form": {
      "type": "update",
      "actions": [1],
      "options": {}
    }
  }
}
```

### 常见错误

#### 错误1：assignees 为空数组
```json
{
  "type": "manual",
  "assignees": []
}
```
**问题**：空数组会导致任务无法分配
**修正**：添加至少一个处理人

### Practical Validation Checklist

- [ ] `assignees` 已设置且非空
- [ ] `mode` 已根据业务需求设置
- [ ] `forms` 配置正确（type、actions）
- [ ] `upstreamId` 已正确设置（首个节点除外）

---

## 3. Calculation Node

### 节点用途
基于计算引擎计算表达式并获取结果值，支持使用上游节点的变量。

### 标准 type
`calculation`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'calculation'` |
| `engine` | string | ✅ 必填 | `'formula.js'` | 计算引擎 |
| `expression` | string | ✅ 必填 | - | 计算表达式，支持变量引用 |

### engine 字段可选值

| 值 | 说明 |
|----|------|
| `formula.js` | 兼容Excel公式语法 |
| `math.js` | 支持数学运算、矩阵、单位等 |

### 拓扑约束
- 无分支约束
- 需设置 `upstreamId` 指向上游节点（首个节点除外）
- 返回计算结果供下游节点使用

### 完整配置示例

```json
{
  "key": "calculate_total",
  "type": "calculation",
  "title": "计算总额",
  "upstreamId": null,
  "engine": "math.js",
  "expression": "{{$context.price}} * {{$context.quantity}}"
}
```

### 常见错误

#### 错误1：expression 为空
```json
{
  "type": "calculation",
  "engine": "math.js",
  "expression": ""
}
```
**问题**：空表达式无法计算
**修正**：设置有效的计算表达式

### Practical Validation Checklist

- [ ] `engine` 已设置
- [ ] `expression` 已设置且有效
- [ ] `upstreamId` 已正确设置（首个节点除外）

---

## 4. Variable Node

### 节点用途
设置/传递变量值，用于在节点之间传递数据。

### 标准 type
`variable`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'variable'` |
| `target` | string | 可选 | `null` | 目标变量节点的key，用于赋值给已存在的变量 |
| `value` | any | 可选 | - | 变量值，支持变量引用 |

### 结构约束

1. **两种使用方式**：
   - 设置新变量：不设置 `target`
   - 赋值给现有变量：设置 `target`

2. **变量引用**：`value` 支持工作流变量

### 拓扑约束
- 无分支约束
- 需设置 `upstreamId` 指向上游节点（首个节点除外）
- 返回设置的变量值供下游节点使用

### 完整配置示例

```json
{
  "key": "set_variable",
  "type": "variable",
  "title": "设置变量",
  "upstreamId": null,
  "value": "{{$jobsMapByNodeKey.query_user.id}}"
}
```

### 完整配置示例（赋值给目标节点）

```json
{
  "key": "pass_to_target",
  "type": "variable",
  "title": "传递变量",
  "upstreamId": null,
  "target": "target_node_key",
  "value": "{{$jobsMapByNodeKey.calculation.result}}"
}
```

### 常见错误

#### 错误1：value 和 target 都为空
```json
{
  "type": "variable",
  "value": "",
  "target": null
}
```
**问题**：节点无实际作用
**修正**：设置 `value` 或同时设置 `target` 和 `value`

### Practical Validation Checklist

- [ ] `value` 已设置
- [ ] `target` 已正确设置（如需要）
- [ ] `upstreamId` 已正确设置（首个节点除外）

---

## 5. Output Node

### 节点用途
设置被调用工作流（called workflow / subflow）的返回值，用于向调用方返回数据。

### 标准 type
`output`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'output'` |
| `value` | any | ✅ 必填 | - | 返回给调用方的值，支持变量引用 |

### 结构约束

1. **使用范围**：仅用于被其他工作流调用的 called workflow / subflow
2. **返回值类型**：支持任意类型（对象、数组、字符串、数字等）
3. **变量引用**：`value` 支持工作流变量

### 拓扑约束
- 通常作为 called workflow / subflow 的最后一个节点
- 需设置 `upstreamId` 指向上游节点
- 不要把它当作普通 workflow 的通用结束/响应节点

### 完整配置示例

```json
{
  "key": "set_output",
  "type": "output",
  "title": "返回子流程结果",
  "upstreamId": 1001,
  "value": "{{$jobsMapByNodeKey.calculation.result}}"
}
```

### 常见错误

#### 错误1：value 为空
```json
{
  "type": "output",
  "value": ""
}
```
**问题**：输出空值可能不符合业务需求
**修正**：设置有效的输出值

### Practical Validation Checklist

- [ ] `value` 已设置
- [ ] `upstreamId` 已正确设置
- [ ] 当前流程确实是 called workflow / subflow
- [ ] 作为子流程返回节点使用，而不是普通工作流通用终点

---

## 6. JSON Variable Mapping Node

### 节点用途
将任意JSON数据映射为结构化变量，供后续节点使用。

### 标准 type
`json-variable-mapping`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'json-variable-mapping'` |
| `dataSource` | string | ✅ 必填 | - | JSON数据源，支持变量引用 |
| `parseArray` | boolean | 可选 | `false` | 是否解析数组中的元素 |
| `variables` | array | ✅ 必填 | `[]` | 变量映射列表 |

### variables 数组元素

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `variables[].key` | string | ✅ 必填 | 变量键名（内部唯一标识） |
| `variables[].path` | string | ✅ 必填 | JSON中的键路径 |
| `variables[].title` | string | ✅ 必填 | 变量显示标题 |
| `variables[].alias` | string | 可选 | 路径别名 |
| `variables[].children` | array | 可选 | `[]` | 子变量数组 |

### 结构约束

1. **parseArray 行为**：
   - `false`（默认）：直接使用路径
   - `true`：数组中的每个元素会生成形如 `arrayKey.0`、`arrayKey.1` 的路径

2. **路径格式**：支持点分隔符（如 `user.name`）

### 拓扑约束
- 无分支约束
- 需设置 `upstreamId` 指向上游节点（首个节点除外）
- 返回映射后的变量供下游节点使用

### 完整配置示例

```json
{
  "key": "map_json_data",
  "type": "json-variable-mapping",
  "title": "映射用户数据",
  "upstreamId": null,
  "dataSource": "{{$context.apiResponse}}",
  "parseArray": true,
  "variables": [
    {
      "key": "userId",
      "path": "user.id",
      "title": "用户ID"
    },
    {
      "key": "userName",
      "path": "user.name",
      "title": "用户姓名"
    }
  ]
}
```

### 常见错误

#### 错误1：dataSource 为空
```json
{
  "type": "json-variable-mapping",
  "dataSource": "",
  "variables": [{ "path": "user.id", "title": "ID" }]
}
```
**问题**：空数据源无法解析
**修正**：设置有效的 `dataSource`

### Practical Validation Checklist

- [ ] `dataSource` 已设置
- [ ] `variables` 已设置且非空
- [ ] 每个 `variables` 元素都有 `path` 和 `title`
- [ ] `upstreamId` 已正确设置（首个节点除外）

---

## 7. JSON Query Node

### 节点用途
从复杂JSON数据中转换或计算值。

### 标准 type
`json-query`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'json-query'` |
| `engine` | string | ✅ 必填 | `'jmespath'` | 查询引擎 |
| `source` | string | ✅ 必填 | - | JSON数据源，支持变量引用 |
| `expression` | string | ✅ 必填 | - | 查询表达式 |
| `model` | array | 可选 | `[]` | 属性映射列表 |

### engine 字段可选值

| 值 | 说明 |
|----|------|
| `jmespath` | JMESPath查询语法 |
| `jsonpathplus` | JSONPath Plus 语法 |
| `jsonata` | JSONata 语法 |

### model 数组元素

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `model[].path` | string | ✅ 必填 | 结果对象中的属性路径 |
| `model[].alias` | string | 可选 | 属性别名 |
| `model[].label` | string | ✅ 必填 | 属性显示标签 |

### 结构约束

1. **查询结果映射**：当查询结果为对象或对象数组时，可通过 `model` 配置将特定属性映射为变量

### 拓扑约束
- 无分支约束
- 需设置 `upstreamId` 指向上游节点（首个节点除外）
- 返回查询结果供下游节点使用

### 完整配置示例

```json
{
  "key": "query_json_data",
  "type": "json-query",
  "title": "解析用户数据",
  "upstreamId": null,
  "engine": "jmespath",
  "source": "{{$context.apiResponse}}",
  "expression": "users[?status=='active'].{id: userId, name: fullName}",
  "model": [
    {
      "path": "id",
      "alias": "userId",
      "label": "用户ID"
    },
    {
      "path": "name",
      "alias": "userName",
      "label": "用户姓名"
    }
  ]
}
```

### 常见错误

#### 错误1：expression 语法错误
```json
{
  "type": "json-query",
  "engine": "jmespath",
  "expression": "users[?status=='active'"
}
```
**问题**：表达式语法错误（缺少闭合括号）
**修正**：修正表达式语法

### Practical Validation Checklist

- [ ] `engine` 已设置
- [ ] `source` 已设置
- [ ] `expression` 已设置且语法正确
- [ ] `upstreamId` 已正确设置（首个节点除外）

---

## 8. Date Calculation Node

### 节点用途
基于日期计算引擎进行日期时间计算。

### 标准 type
`dateCalculation`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'dateCalculation'` |
| `input` | any | ✅ 必填 | `'{{$system.now}}'` | 输入值，支持 date 或 number 类型 |
| `inputType` | string | 可选 | `'date'` | 输入类型：`date` 或 `number` |
| `steps` | array | 可选 | `[]` | 计算步骤数组 |

### steps 数组元素

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `steps[].function` | string | ✅ 必填 | 函数名称 |
| `steps[].arguments` | object | ✅ 必填 | 函数参数 |

### 支持的日期计算函数

| 函数名 | 参数 | 输出类型 |
|--------|------|----------|
| `add` | `{number, unit}` | date |
| `subtract` | `{number, unit}` | date |
| `diff` | `{date, unit, isAbs, round}` | number |
| `get` | `{unit}` | number |
| `startOfTime` | `{unit}` | date |
| `endOfTime` | `{unit}` | date |
| `isLeapYear` | `{}` | boolean |
| `format` | `{format}` | string |
| `transDuration` | `{unitBefore, unitAfter, round}` | number |
| `toTimestamp` | `{unit}` | number |
| `tsToDate` | `{unit}` | date |
| `changeTimezone` | `{timezone}` | date |

### 支持的时间单位

`year`, `quarter`, `month`, `week`, `day`, `hour`, `minute`, `second`, `millisecond`

### 拓扑约束
- 无分支约束
- 需设置 `upstreamId` 指向上游节点（首个节点除外）
- 返回计算结果供下游节点使用

### 完整配置示例

```json
{
  "key": "calculate_date",
  "type": "dateCalculation",
  "title": "日期计算",
  "upstreamId": null,
  "input": "{{$context.orderDate}}",
  "inputType": "date",
  "steps": [
    {
      "function": "add",
      "arguments": {
        "number": 7,
        "unit": "day"
      }
    }
  ]
}
```

### 常见错误

#### 错误1：input 为空
```json
{
  "type": "dateCalculation",
  "steps": [{ "function": "add", "arguments": { "number": 1, "unit": "day" } }]
}
```
**问题**：未设置 `input`
**修正**：设置有效的 `input` 值

### Practical Validation Checklist

- [ ] `input` 已设置
- [ ] `steps` 已设置且函数名称正确
- [ ] `steps[].arguments` 参数完整
- [ ] `upstreamId` 已正确设置（首个节点除外）

---

## Practical Validation Checklist (All Advanced Nodes)

- For `script`, ensure `content` is set and `arguments` have unique names.
- For `manual`, ensure `assignees` is non-empty and `mode` aligns with business requirements.
- For `calculation`, ensure `expression` is valid for selected `engine`.
- For `variable`, ensure either `value` is set or both `target` and `value` are set.
- For `json-variable-mapping`, ensure `dataSource` is set and `variables` have required fields.
- For `json-query`, ensure `expression` syntax is correct for selected `engine`.
- For `dateCalculation`, ensure `input` is set and `steps` use valid function names.
