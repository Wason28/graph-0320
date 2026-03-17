# Graph Agent - 智能项目管理助手

## 简介
本项目是一个基于 LangGraph 和 CopilotKit 的智能项目管理助手，支持项目管理、记录管理、待办事项跟踪等功能。

## 技术栈

### 后端
- **FastAPI**: 高性能 Python Web 框架
- **LangGraph**: 构建复杂 AI Agent 工作流
- **CopilotKit**: AI Agent 前后端集成框架
- **OpenAI**: LLM 模型支持

### 前端
- **Next.js 16**: React 全栈框架
- **CopilotKit React**: AI 聊天界面组件
- **Tailwind CSS**: 原子化 CSS 框架
- **TypeScript**: 类型安全

## 项目结构

```
graph/
├── src/                    # Python 后端源码
│   ├── api.py             # FastAPI 入口（CopilotKit 集成）
│   ├── config.py          # 配置管理
│   ├── main.py            # 命令行入口
│   └── graph/             # LangGraph 核心逻辑
│       ├── chat_graph.py  # 主工作流定义
│       ├── nodes/         # 节点实现
│       ├── tools/         # 工具定义
│       ├── subgraphs/     # 子图逻辑
│       ├── services/      # 外部服务集成
│       └── types/         # 类型定义
├── frontend/              # Next.js 前端
│   ├── src/
│   │   ├── app/          # 页面和 API 路由
│   │   ├── components/   # React 组件
│   │   └── lib/          # 工具库
│   ├── package.json
│   └── tsconfig.json
├── package.json           # 根 package.json（同时启动前后端）
└── pyproject.toml         # Python 依赖配置
```

## 安装

### 1. 安装 Python 依赖

```bash
# 使用 uv（推荐）
uv sync

# 或使用 pip
pip install -e .
```

### 2. 安装 Node.js 依赖

```bash
# 安装前端依赖
cd frontend
npm install

# 安装根目录依赖（用于同时启动前后端）
cd ..
npm install
```

## 配置

### 1. 创建环境变量文件

```bash
cp .env.example .env
```

也可以使用 `.env.local` 存放本机敏感配置（推荐，不会被 git 跟踪）：

```bash
cp .env.local.example .env.local
```

### 2. 填写必要的环境变量

```bash
# OpenAI 配置
OPENAI_API_KEY=your-openai-api-key
OPENAI_BASE_URL=https://api.openai.com/v1  # 可选
# 示例模型：gpt-5.2（若你的 provider 支持）、gpt-4o 等
OPENAI_MODEL=gpt-5.2

# NocoBase 配置
NOCOBASE_BASE_URL=http://localhost:13000/api
NOCOBASE_TOKEN=your-nocobase-token

# Agent 端口
LANGGRAPH_PORT=8123
```

## 运行

### 方式一：同时启动前后端（推荐）

```bash
npm run dev
```

这会同时启动：
- FastAPI 后端（端口 8123）
- Next.js 前端（端口 3000）

### 方式二：分别启动

```bash
# 终端 1：启动后端
npm run dev:agent
# 或
uv run python -m src.api

# 终端 2：启动前端
npm run dev:ui
# 或
cd frontend && npm run dev
```

### 方式三：命令行模式（仅后端）

```bash
python -m src.main
```

如果你需要在 CLI 中看到 tool_calls / tool_result（用于排查“是否调用了 manager、是否按需加载 skill 文档”等），可以设置：

```bash
GRAPH_CLI_DEBUG_TOOLS=1
```

### 方式四：MCP + SKILL（推荐用于“封装工具/服务/提示词”）

此仓库现在可以以 MCP stdio server 的形式对外暴露既有 graph 工具与服务，同时 coordinator / manager 提示词优先从 `skills/` 加载（skill-first），缺省回退到 `src/graph/prompt_templates`，保持现有逻辑不变。

启动 MCP server：

```bash
# Bash
./run-mcp.sh

# PowerShell
.\run-mcp.ps1
```

MCP server 提供：
- `graphChat`：高层入口，运行一次内部 coordinator loop（适合外部编排器一句话调用）
- 全量 graph tools：原生 snake_case 工具名 + 常用 camelCase/别名（如 `createFlow`、`callDataFlowManager`、`fetchCollections`）

提示：MCP stdio server 运行时通常不会打印日志，会“卡住”在终端等待客户端通过 stdio 发送请求，这是正常现象。
你可以用 `uv run python mcp_smoke_test.py` 做一次本地联通性验证。

## 访问地址

- **前端界面**: http://localhost:3000
- **后端 API 文档**: http://localhost:8123/docs
- **CopilotKit 端点**: http://localhost:8123/

## 功能特性

### 🎯 核心功能

1. **项目管理**
   - 创建、查看、更新、删除项目
   - 获取当前项目信息

2. **记录管理**
   - 数据记录的增删改查
   - 批量操作支持

3. **待办事项**
   - 添加、完成、删除待办事项
   - 优先级和状态管理

4. **数据结构管理**
   - Collection 和 Field 管理
   - 数据模型定义

5. **流程管理**
   - 创建和执行工作流
   - 节点管理

6. **页面管理**
   - 创建和管理应用页面

### 🤖 AI 能力

- **自然语言交互**: 通过聊天界面操作所有功能
- **智能路由**: 自动识别用户意图并调用相应工具
- **上下文理解**: 保持对话上下文，支持多轮对话
- **工具组合**: 智能组合多个工具完成复杂任务

### 🎨 前端特性

- **CopilotSidebar**: 内置聊天侧边栏
- **共享状态**: 前后端状态实时同步
- **动态主题**: AI 可以动态改变界面主题色
- **响应式设计**: 支持各种屏幕尺寸

## 开发

### 运行测试

```bash
pytest
```

### 代码检查

```bash
# Python
ruff check .

# TypeScript
cd frontend && npm run lint
```

### 构建生产版本

```bash
npm run build
```

## Graph 结构

```mermaid
graph TD
    START --> coordinator_node
    coordinator_node -->|tool calls| tool_node
    coordinator_node -->|end| END
    tool_node --> coordinator_node
```

- **coordinator_node**: 协调器节点，负责理解用户意图并调用工具
- **tool_node**: 工具节点，执行具体的工具调用

## API 端点

### CopilotKit 端点（前端使用）

- `POST /`: CopilotKit 运行时端点
- `POST /events`: 事件流端点
- `POST /messages`: 消息端点

### 传统 API 端点

- `POST /invoke`: 直接调用 agent（保留用于测试）

## 环境变量说明

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| OPENAI_API_KEY | OpenAI API 密钥 | 必填 |
| OPENAI_BASE_URL | OpenAI API 地址 | https://api.openai.com/v1 |
| OPENAI_MODEL | 使用的模型 | gpt-5.2 |
| OPENAI_TEMPERATURE | 温度参数 | 0 |
| OPENAI_USE_RESPONSES_API | 是否使用 Responses API（部分 provider 必需，例如 codexzh） | 空（不启用） |
| NOCOBASE_BASE_URL | NocoBase API 地址 | http://localhost:13000/api |
| NOCOBASE_TOKEN | NocoBase 认证令牌 | 可选 |
| LANGGRAPH_PORT | 后端服务端口 | 8123 |
| AGENT_URL | 前端连接的后端地址 | http://localhost:8123 |

## 故障排除

### Agent 连接问题

如果看到 "I'm having trouble connecting to my tools"：

1. 确认后端服务正在运行（端口 8123）
2. 检查 OPENAI_API_KEY 是否正确设置
3. 查看后端日志是否有错误

### 前端无法连接后端

1. 确认 `frontend/.env.local` 中的 `AGENT_URL` 正确
2. 检查端口 8123 是否被占用
3. 确认防火墙设置

### Python 依赖问题

```bash
cd agent
uv lock && uv sync
```

## 文档

- [LangGraph 文档](https://langchain-ai.github.io/langgraph/)
- [CopilotKit 文档](https://docs.copilotkit.ai)
- [Next.js 文档](https://nextjs.org/docs)
- [FastAPI 文档](https://fastapi.tiangolo.com/)

## License

MIT
