# Graph Agent

一个面向 NocoBase 场景的 LangGraph 智能代理项目。

它把产品设计、数据建模、工作流编排、数据页面生成和项目上下文管理整合到一个后端 graph 中，并同时暴露三种入口：

- Web API / CopilotKit 前后端联调
- 本地 CLI 对话式调试
- MCP stdio server 供外部编排器或 IDE 调用

## 当前定位

这个仓库不是一个单纯的聊天机器人 demo，而是一个围绕 NocoBase 元数据与业务配置做自动化操作的 agent runtime：

- 通过 `ProjectService`、`CollectionService`、`FieldService`、`FlowService`、`PageService`、`RecordService` 直接访问 NocoBase API
- 通过 LangGraph coordinator + tool loop 进行多轮工具调用
- 通过 manager 路由把复杂任务分发到产品设计、数据结构、数据流程、数据页面四个领域子图
- 通过 `skills/` 实现 skill-first 提示词组织，并支持按需加载文档
- 通过 MCP registry 暴露 snake_case、camelCase 和兼容别名工具名

## 主要能力

### 1. 项目与上下文管理

- 项目列表、创建、更新、删除
- 设置和读取当前项目
- `CURRENT_PROJECT_ID` 会持久化到 `.env.local`
- 运行时上下文会在工具执行后自动回写到 graph state

### 2. 数据结构管理

- 创建、更新、删除 collection
- 创建、更新、删除 field
- 支持围绕 NocoBase 建模约束的 skill-first 指导

### 3. 数据流程管理

- 创建、更新、查询、删除 workflow
- 创建、更新、删除 workflow node
- 查询 workflow execution 历史
- 对 `executeFlow` 增加了更明确的保护：`collection` 类型流程不会再误走手动执行
- 对执行锁定、`workflow not triggered` 等错误返回结构化提示

### 4. 数据页面管理

- 页面路由创建、更新、删除
- UI schema 获取与更新
- 页面技能文档支持按需加载，避免把大段规范全部塞进 system prompt

### 5. 产品设计与总控编排

- coordinator 根据意图自动路由到对应 manager
- 对管理器与底层实现工具做了边界限制，避免跨层误调用
- 支持简单回复、任务拆解、项目选择建议等流程

### 6. MCP 集成

- 暴露 `graphChat` 高层入口
- 暴露全量 graph tools
- 暴露 graph service catalog 和 service call wrapper
- 兼容 `createFlow` / `create_flow` / `callDataFlowManager` 这类多命名风格

## 仓库结构

```text
.
├── src/
│   ├── api.py                         # FastAPI + CopilotKit / AG-UI 入口
│   ├── config.py                      # 环境变量加载与运行时配置
│   ├── main.py                        # CLI 入口
│   └── graph/
│       ├── chat_graph.py              # LangGraph 主图与工具执行节点
│       ├── nodes/coordinator.py       # coordinator 决策与路由逻辑
│       ├── subgraphs/                 # data_flow / data_page / data_structure / product_design
│       ├── tools/                     # 项目、记录、结构、流程、页面、路由等工具
│       ├── services/                  # NocoBase API service 封装
│       ├── mcp/                       # MCP server 与 registry
│       ├── utils/                     # prompt、上下文、日志、重试、skill 解析等
│       └── types/                     # state / todo 类型定义
├── skills/                            # skill-first 提示词与分领域规范
│   ├── custom/graph-coordinator/
│   ├── custom/graph-data-structure/
│   ├── custom/graph-data-flow/
│   ├── custom/graph-data-page/
│   ├── custom/graph-product-design/
│   └── custom/graph-simple-response/
├── frontend/                          # Next.js + CopilotKit React 前端
├── tests/                             # 单测与集成测试
├── run-cli.sh / run-cli.ps1           # CLI 启动脚本
├── run-mcp.sh / run-mcp.ps1           # MCP 启动脚本
└── pyproject.toml / package.json      # Python / Node 依赖与脚本
```

## 技术栈

### 后端

- Python 3.10 - 3.12
- LangGraph
- LangChain / langchain-openai
- FastAPI
- CopilotKit + AG-UI LangGraph endpoint
- MCP
- httpx
- python-dotenv

### 前端

- Next.js 16
- React 19
- CopilotKit React UI
- TypeScript
- Tailwind CSS 4

## 环境变量与配置约定

`src/config.py` 当前的加载顺序是：

1. `.env.local`（优先，覆盖同名变量）
2. `.env`（团队共享默认值）

建议这样使用：

- `.env`：可共享、非敏感默认配置
- `.env.local`：本机密钥、调试开关、`CURRENT_PROJECT_ID`
- `.env.example` / `.env.local.example`：模板文件

最常用变量：

```bash
# OpenAI / OpenAI-compatible provider
OPENAI_API_KEY=
OPENAI_BASE_URL=
OPENAI_MODEL=gpt-5.2
OPENAI_TEMPERATURE=0
OPENAI_PROXY=
OPENAI_USE_RESPONSES_API=

# NocoBase
NOCOBASE_BASE_URL=http://localhost:13000/api
NOCOBASE_TOKEN=
NOCOBASE_TIMEOUT=30000

# App
LANGGRAPH_PORT=8123
CURRENT_PROJECT_ID=

# Optional debugging
GRAPH_CLI_DEBUG_TOOLS=1
LANGSMITH_TRACING=false
LANGSMITH_API_KEY=
LANGSMITH_PROJECT=default
```

备注：

- 如果 LangSmith tracing 被打开但 key 是占位值，`src/config.py` 会自动关闭 tracing，避免本地测试时产生噪音报错。
- 当前项目切换工具会把 `CURRENT_PROJECT_ID` 写入 `.env.local`，避免和 `.env` 的团队默认值混用。

## 安装

### 1. Python 依赖

推荐使用 `uv`：

```bash
uv sync
```

也可以使用 `pip`：

```bash
pip install -e .
```

### 2. 前端依赖

根目录：

```bash
npm install
```

如果只想单独处理前端，也可以：

```bash
cd frontend
npm install
```

## 启动方式

### 1. 一键同时启动前后端

```bash
npm run dev
```

会同时启动：

- FastAPI agent：`http://localhost:8123`
- Next.js 前端：`http://localhost:3000`

### 2. 只启动后端 API

```bash
npm run dev:agent
```

或：

```bash
uv run python -m src.api
```

### 3. 运行 CLI

```bash
uv run python -m src.main
```

如果要观察工具调用过程：

```bash
GRAPH_CLI_DEBUG_TOOLS=1 uv run python -m src.main
```

### 4. 运行 MCP Server

```bash
./run-mcp.sh
```

Windows PowerShell：

```powershell
.\run-mcp.ps1
```

MCP server 以 stdio 方式工作，终端看起来像“挂起等待”是正常现象。

## API / CLI / MCP 入口说明

### FastAPI

`src/api.py` 会把 graph 暴露为 CopilotKit / AG-UI endpoint：

- `/`：LangGraph agent endpoint
- FastAPI docs：`/docs`

### CLI

`src/main.py` 提供交互式对话循环，适合本地验证：

- 查看 tool calls / tool results
- 复现 manager 路由问题
- 检查多轮上下文与项目切换行为

### MCP

`src/graph/mcp/server.py` 与 `src/graph/mcp/registry.py` 提供：

- `graphChat`
- 全量 graph tools
- graph service catalog
- graph service operation 调用

并自动注册：

- native 名称
- snake_case 镜像
- camelCase 镜像
- 部分历史兼容别名，如 `fetchCollections`

## Graph 运行方式

主图定义在 `src/graph/chat_graph.py`：

```mermaid
graph TD
    START --> coordinator_node
    coordinator_node -->|backend tool calls| tool_node
    coordinator_node -->|no backend tool calls| END
    tool_node --> coordinator_node
```

核心机制：

- `coordinator_node` 负责理解请求、决定是否走 manager、是否直接调工具
- `tool_execution_node` 统一执行 backend tools
- 工具结果会被转成 `ToolMessage` 回灌到下一轮推理
- 项目切换成功后，graph context 会自动更新 `project_id`
- frontend tools 与 backend tools 会分流处理

## Skill-first 设计

`skills/` 是这个仓库的重点演进方向，不再依赖单一超长 prompt。

当前主要技能：

- `skills/custom/graph-coordinator/`
- `skills/custom/graph-data-structure/`
- `skills/custom/graph-data-flow/`
- `skills/custom/graph-data-page/`
- `skills/custom/graph-product-design/`
- `skills/custom/graph-simple-response/`

设计原则：

- system prompt 保持薄
- 详细规范按需加载
- skill 文档与运行时 tool 名保持一致
- 通过测试约束 skill-first 行为不漂移

## 测试

测试覆盖集中在：

- manager 边界与路由
- skill-first 加载行为
- MCP registry 别名与调用路径
- NocoBase endpoint 对齐
- flow 节点规范化与执行错误处理
- project / page / field / tool utils 等基础行为

常用命令：

```bash
# 全量测试
.venv-linux/bin/python -m pytest -q

# 或当前环境
pytest
```

部分针对性命令：

```bash
.venv-linux/bin/python -m pytest -q tests/test_flow_execution_endpoints.py
.venv-linux/bin/python -m pytest -q tests/test_project_tools.py
.venv-linux/bin/python -m pytest -q tests/test_mcp_registry_aliases.py
```

## 常用脚本

```bash
npm run dev        # 同时启动前后端
npm run dev:agent  # 启动后端
npm run dev:ui     # 启动前端
npm run build      # 构建前端
npm run lint       # 前端 lint
uv run python -m src.main      # CLI
uv run python -m src.api       # API
uv run python -m src.graph.mcp # MCP server
```

## 已知实现约束

- `collection` 类型 workflow 不能通过 `executeFlow` 直接手动触发，应通过真实记录变更触发
- 某些 workflow 在首次执行后会进入 revision lock，更新配置时需要新 revision
- MCP 共享工具注册表会拦截必须经 manager 调用的工具，避免直接越级执行
- 仓库目前存在较多进行中的改动，提交前建议按功能分批整理

## 推荐提交流程

当前仓库改动较多，建议不要直接把全部工作区一次性提交。

推荐做法：

1. 先按主题拆分提交，例如：`README / docs`、`flow fixes`、`env cleanup`、`skills`
2. 先检查变更范围：
   ```bash
   git status
   git diff -- README.md src/graph/tools/project_tools.py src/graph/tools/flow_tools.py src/graph/utils/tool_utils.py tests/test_project_tools.py tests/test_flow_execution_endpoints.py tests/test_tool_utils_http_error.py
   ```
3. 确认后再分批暂存：
   ```bash
   git add README.md src/graph/tools/project_tools.py src/graph/tools/flow_tools.py src/graph/utils/tool_utils.py tests/test_project_tools.py tests/test_flow_execution_endpoints.py tests/test_tool_utils_http_error.py
   ```
4. 提交示例：
   ```bash
   git commit -m "docs: refresh README and clarify flow/env behavior"
   ```

## 许可证

仓库中目前未看到明确 license 文件；如果准备对外分发，建议补充 `LICENSE`。
