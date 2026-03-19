# Communication Nodes

## Payload Shape Rule

- In actual `createNode` / `updateNode` calls, keep common node fields at `values.*` and put communication-node-specific settings under `values.config.*`.
- In the tables below, `method`, `url`, `headers`, `params`, `data`, and similar fields mean `values.config.<field>`.

## 1. HTTP Request Node (request)

### 节点用途
向指定URL发送HTTP请求，支持GET/POST/PUT/PATCH/DELETE方法，可使用变量作为请求头、参数和请求体。

### 标准 type
`request`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'request'` |
| `method` | string | ✅ 必填 | `'POST'` | HTTP方法：`GET`/`POST`/`PUT`/`PATCH`/`DELETE` |
| `url` | string | ✅ 必填 | - | 请求URL，支持变量表达式 |
| `contentType` | string | 可选 | `'application/json'` | Content-Type |
| `headers` | array | 可选 | `[]` | 请求头数组，每项包含 `name` 和 `value` |
| `params` | array | 可选 | `[]` | URL查询参数数组，每项包含 `name` 和 `value` |
| `data` | any | 可选 | - | 请求体，结构根据 `contentType` 变化 |
| `timeout` | number | 可选 | `5000` | 超时时间（毫秒），最小值1 |
| `ignoreFail` | boolean | 可选 | `false` | 是否忽略失败请求并继续工作流 |
| `onlyData` | boolean | 可选 | `false` | 是否只返回响应的data部分 |

### contentType 可选值

| 值 | 说明 | data 数据结构 |
|----|------|---------------|
| `application/json` | JSON格式（默认） | JSON对象 |
| `application/x-www-form-urlencoded` | 表单URL编码 | `Array<{name, value}>` |
| `multipart/form-data` | 多部分表单数据 | `Array<{valueType, name, text?, file?}>` |
| `application/xml` | XML格式 | 字符串 |
| `text/plain` | 纯文本格式 | 字符串 |

### 结构约束

1. **GET请求不应有body**：将查询数据放入 `params` 而非 `data`
2. **headers 中 Content-Type 无效**：`Content-Type` 由 `contentType` 字段控制，不应在 `headers` 中设置
3. **timeout 最小值**：服务端会限制最小值为1毫秒

### 拓扑约束
- 无分支约束
- 需设置 `upstreamId` 指向上游节点（首个节点除外）
- 返回响应数据可供下游节点使用

### 完整配置示例

```json
{
  "key": "request_api",
  "type": "request",
  "title": "调用外部API",
  "upstreamId": null,
  "method": "POST",
  "url": "https://api.example.com/users",
  "contentType": "application/json",
  "headers": [
    { "name": "Authorization", "value": "Bearer {{$context.token}}" }
  ],
  "params": [
    { "name": "source", "value": "workflow" }
  ],
  "data": {
    "name": "{{$context.userName}}",
    "email": "{{$context.userEmail}}"
  },
  "timeout": 10000,
  "ignoreFail": false,
  "onlyData": true
}
```

### 常见错误

#### 错误1：GET请求使用body
```json
{
  "type": "request",
  "method": "GET",
  "url": "https://api.example.com/users",
  "data": { "id": 1 }
}
```
**问题**：GET请求不应有请求体
**修正**：将查询参数放入 `params`

#### 错误2：在headers中设置Content-Type
```json
{
  "type": "request",
  "headers": [
    { "name": "Content-Type", "value": "application/xml" }
  ]
}
```
**问题**：`Content-Type` 由 `contentType` 字段控制
**修正**：使用 `contentType` 字段设置

#### 错误3：超时时间过短
```json
{
  "type": "request",
  "timeout": 100
}
```
**问题**：100毫秒超时可能不足以完成请求
**修正**：根据API响应时间设置合理的超时值

### 下游引用方式

```json
// onlyData: true 时
{{$jobsMapByNodeKey.request_api.id}}
{{$jobsMapByNodeKey.request_api.name}}

// onlyData: false 时
{{$jobsMapByNodeKey.request_api.data.id}}
{{$jobsMapByNodeKey.request_api.status}}
```

### Practical Validation Checklist

- [ ] `method` 已正确设置
- [ ] `url` 已设置且支持变量表达式
- [ ] `contentType` 与 `data` 结构匹配
- [ ] GET请求未使用 `data`
- [ ] `timeout` 设置合理
- [ ] `ignoreFail` 根据业务需求设置
- [ ] `upstreamId` 已正确设置（首个节点除外）

---

## 2. Notification Node

### 节点用途
通过配置的通知渠道发送通知消息，支持多种通知类型（邮件、短信、站内信等）。

### 标准 type
`notification`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'notification'` |
| `channelName` | string | ✅ 必填 | - | 通知渠道名称，从channels表获取 |
| `message` | object | ✅ 必填 | - | 消息配置，根据渠道类型动态变化 |
| `ignoreFail` | boolean | 可选 | `false` | 忽略失败并继续工作流 |

### 结构约束

1. **channelName 必须存在**：渠道需在通知管理器中预先配置并启用
2. **message 动态结构**：根据渠道类型显示不同的配置表单
   - 邮件渠道：`to`, `subject`, `content`
   - 短信渠道：`phone`, `templateId`, `params`
   - 站内信：`userId`, `title`, `content`

### 拓扑约束
- 无分支约束
- 需设置 `upstreamId` 指向上游节点（首个节点除外）

### 完整配置示例

```json
{
  "key": "send_notification",
  "type": "notification",
  "title": "发送通知",
  "upstreamId": null,
  "channelName": "email",
  "message": {
    "to": "{{$context.user.email}}",
    "subject": "工作流通知",
    "content": "您好，{{$context.user.nickname}}，您的申请已通过审批。"
  },
  "ignoreFail": false
}
```

### 常见错误

#### 错误1：渠道未配置
```json
{
  "type": "notification",
  "channelName": "sms_channel",
  "message": { "phone": "{{$context.phone}}" }
}
```
**问题**：渠道未在通知管理器中配置
**修正**：确保渠道已配置并启用

#### 错误2：message结构不匹配渠道类型
```json
{
  "type": "notification",
  "channelName": "email",
  "message": { "phone": "{{$context.phone}}" }
}
```
**问题**：邮件渠道需要 `to`、`subject` 等字段
**修正**：根据渠道类型设置正确的message结构

### Practical Validation Checklist

- [ ] `channelName` 已设置且渠道已配置启用
- [ ] `message` 结构与渠道类型匹配
- [ ] `ignoreFail` 根据业务需求设置
- [ ] `upstreamId` 已正确设置（首个节点除外）

---

## 3. Mailer Node

### 节点用途
通过SMTP发送电子邮件，支持HTML和纯文本两种格式。

### 标准 type
`mailer`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'mailer'` |
| `provider` | object | ✅ 必填 | - | SMTP服务器配置 |
| `provider.host` | string | ✅ 必填 | - | SMTP主机地址 |
| `provider.port` | number | ✅ 必填 | `465` | SMTP端口（1-65535） |
| `provider.secure` | boolean | 可选 | `true` | 是否使用安全连接 |
| `provider.auth.user` | string | 可选 | - | SMTP认证用户名 |
| `provider.auth.pass` | string | 可选 | - | SMTP认证密码 |
| `from` | string | ✅ 必填 | - | 发件人地址 |
| `to` | array | ✅ 必填 | `[]` | 收件人邮箱地址数组 |
| `cc` | array | 可选 | `null` | 抄送邮箱地址数组 |
| `bcc` | array | 可选 | `null` | 密送邮箱地址数组 |
| `subject` | string | 可选 | - | 邮件主题 |
| `contentType` | string | 可选 | `'html'` | 内容类型：`html` 或 `text` |
| `html` | string | 条件必填 | - | HTML格式邮件内容 |
| `text` | string | 条件必填 | - | 纯文本格式邮件内容 |
| `ignoreFail` | boolean | 可选 | `false` | 忽略发送失败并继续工作流 |

### 结构约束

1. **contentType 决定内容字段**：
   - `html`：使用 `html` 字段
   - `text`：使用 `text` 字段

2. **provider.secure 与端口关系**：
   - 端口465通常 `secure: true`
   - 端口587通常 `secure: false`

3. **to/cc/bcc 格式**：支持变量表达式，服务端会自动trim和过滤空值

### 拓扑约束
- 无分支约束
- 需设置 `upstreamId` 指向上游节点（首个节点除外）

### 完整配置示例

```json
{
  "key": "send_email",
  "type": "mailer",
  "title": "发送邮件",
  "upstreamId": null,
  "provider": {
    "host": "smtp.example.com",
    "port": 465,
    "secure": true,
    "auth": {
      "user": "noreply@example.com",
      "pass": "password123"
    }
  },
  "from": "NocoBase <noreply@example.com>",
  "to": ["{{$context.user.email}}"],
  "cc": ["manager@example.com"],
  "subject": "审批通知",
  "contentType": "html",
  "html": "<p>您好，您的申请已通过审批。</p>",
  "ignoreFail": false
}
```

### 常见错误

#### 错误1：provider配置缺失
```json
{
  "type": "mailer",
  "to": ["user@example.com"],
  "subject": "Test"
}
```
**问题**：缺少SMTP服务器配置
**修正**：添加完整的 `provider` 配置

#### 错误2：contentType与内容字段不匹配
```json
{
  "type": "mailer",
  "contentType": "text",
  "html": "<p>内容</p>"
}
```
**问题**：`contentType: text` 时 `html` 字段无效
**修正**：使用 `text` 字段或改用 `contentType: html`

### Practical Validation Checklist

- [ ] `provider` 配置完整（host, port, auth）
- [ ] `from` 发件人地址格式正确
- [ ] `to` 收件人列表已设置
- [ ] `contentType` 与内容字段匹配
- [ ] `ignoreFail` 根据业务需求设置
- [ ] `upstreamId` 已正确设置（首个节点除外）

---

## 4. CC Node (Carbon Copy)

### 节点用途
工作流抄送/待办任务，将任务通知发送给指定用户，支持自定义用户界面。

### 标准 type
`cc`

### 核心参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `type` | string | ✅ 必填 | - | 固定值 `'cc'` |
| `users` | array | ✅ 必填 | `[]` | 接收者列表，支持用户ID或筛选条件 |
| `title` | string | 可选 | 节点标题 | 任务标题，支持变量模板 |
| `ccDetail` | string | 条件必填 | - | 用户界面配置（V1旧版） |
| `ccUid` | string | 条件必填 | - | 用户界面配置（V2新版） |
| `taskCardUid` | string | 可选 | - | 任务卡片配置（V2） |

### 结构约束

1. **users 元素格式**：
   - 用户ID：`1` 或 `"user_id"`
   - 筛选条件：`{ "filter": { "role": "admin" } }`

2. **UI配置版本**：
   - V1（旧版）：使用 `ccDetail`（UI Schema）
   - V2（新版）：使用 `ccUid` 和 `taskCardUid`（FlowModel）

3. **空users处理**：空数组时节点成功完成，不创建CC任务记录

### 拓扑约束
- 无分支约束
- 需设置 `upstreamId` 指向上游节点（首个节点除外）

### 完整配置示例

```json
{
  "key": "cc_manager",
  "type": "cc",
  "title": "抄送管理员",
  "upstreamId": null,
  "users": [
    1,
    2,
    { "filter": { "role": "admin" } }
  ],
  "title": "请审核此申请 - {{$context.data.title}}",
  "ccUid": "flow_model_uid_123"
}
```

### 常见错误

#### 错误1：users为空数组
```json
{
  "type": "cc",
  "users": []
}
```
**问题**：空数组不会创建任何CC任务
**修正**：确保users包含有效的用户ID或筛选条件

#### 错误2：筛选条件格式错误
```json
{
  "type": "cc",
  "users": [
    { "roleId": 1 }
  ]
}
```
**问题**：筛选条件应放在 `filter` 字段内
**修正**：使用 `{ "filter": { "roleId": 1 } }` 格式

### Practical Validation Checklist

- [ ] `users` 已设置且非空
- [ ] 用户ID或筛选条件格式正确
- [ ] `title` 已设置（支持变量）
- [ ] UI配置（`ccDetail` 或 `ccUid`）已设置
- [ ] `upstreamId` 已正确设置（首个节点除外）

---

## Practical Validation Checklist (All Communication Nodes)

- `request`: `contentType` controls body schema; for chronic red errors in body form, verify contentType-data pair.
- `request`: `GET` should not send body; put query data into `params`.
- `notification`: ensure channel is configured and enabled in notification manager.
- `mailer`: verify SMTP provider fields before runtime; missing provider often causes silent retry/failure loops.
- `cc`: validate user selectors resolve to actual user IDs in target environment.
