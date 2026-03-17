# 迁移报告 (最终版)

## 项目结构
- 创建了 `grap_01` 项目，包含 `src`、`tests`、`docs` 目录。
- 使用 `pyproject.toml` 管理依赖。

## 配置
- 将 `src/config/index.ts` 迁移为 `src/config.py`，使用 `python-dotenv` 加载环境变量。
- 创建了 `.env.example` 文件，列出了必需的环境变量。

## 代码迁移
以下 TypeScript 文件已被移植到 Python：

### Graph 逻辑
- `src/graph/chat_graph.ts` -> `src/graph/chat_graph.py` (主图定义)
- `src/graph/tool_execution_subgraph.ts` -> `src/graph/subgraphs/tool_execution.py` (工具执行子图)
- `src/graph/product_design_subgraph.ts` -> `src/graph/subgraphs/product_design_subgraph.py` (产品设计子图)
- `src/graph/data_structure_subgraph.ts` -> `src/graph/subgraphs/data_structure_subgraph.py` (数据结构子图)
- `src/graph/data_flow_subgraph.ts` -> `src/graph/subgraphs/data_flow_subgraph.py` (数据流程子图)
- `src/graph/data_page_subgraph.ts` -> `src/graph/subgraphs/data_page_subgraph.py` (数据页面子图)
- `src/nodes/coordinator.ts` -> `src/graph/nodes/coordinator.py` (协调器节点)

### 工具类 (Utils)
- `src/utils/tool-dependency-resolver.ts` -> `src/graph/utils/tool_dependency_resolver.py` (工具依赖解析)
- `src/utils/todolist-storage.ts` -> `src/graph/utils/todolist_storage.py` (待办事项存储)
- `src/utils/tool-utils.ts` -> `src/graph/utils/tool_utils.py` (工具通用函数)
- `src/utils/logger.ts` -> `src/graph/utils/logger.py` (日志模块)
- `src/utils/context-utils.ts` -> `src/graph/utils/context_utils.py` (上下文构建)
- `src/utils/collection-utils.ts` -> `src/graph/utils/collection_utils.py` (集合元数据格式化)
- `src/prompt_builder/*` -> `src/graph/utils/prompt_builder.py` (简化版 Prompt 构建器)

### 类型定义 (Types)
- `src/types/state.ts` -> `src/graph/types/state.py` (Graph 状态定义)
- `src/types/todolist.ts` -> `src/graph/types/todolist.py` (待办事项类型)

### 工具函数 (Tools)
- `src/tools/project-tools.ts` -> `src/graph/tools/project_tools.py` (项目管理工具)
- `src/tools/record-tools.ts` -> `src/graph/tools/record_tools.py` (记录管理工具)
- `src/tools/todolist-tools.ts` -> `src/graph/tools/todolist_tools.py` (待办事项工具)
- `src/tools/sequential-thinking-tools.ts` -> `src/graph/tools/sequential_thinking_tools.py` (顺序思维工具)
- `src/tools/collection-tools.ts` -> `src/graph/tools/collection_tools.py` (集合管理工具)
- `src/tools/field-tools.ts` -> `src/graph/tools/field_tools.py` (字段管理工具)
- `src/tools/flow-tools.ts` -> `src/graph/tools/flow_tools.py` (工作流管理工具)
- `src/tools/page-tools.ts` -> `src/graph/tools/page_tools.py` (页面管理工具)
- `src/tools/routing-tools.ts` -> `src/graph/tools/routing_tools.py` (子图路由工具)

### 服务类 (Services)
- `src/services/api-service.ts` -> `src/graph/services/api_service.py` (基础 API 服务)
- `src/services/record-service.ts` -> `src/graph/services/record_service.py` (记录服务)
- `src/services/project-service.ts` -> `src/graph/services/project_service.py` (项目服务)
- `src/services/collection-service.ts` -> `src/graph/services/collection_service.py` (集合服务)
- `src/services/field-service.ts` -> `src/graph/services/field_service.py` (字段服务)
- `src/services/flow-service.ts` -> `src/graph/services/flow_service.py` (工作流服务)
- `src/services/page-service.ts` -> `src/graph/services/page_service.py` (页面服务)

### 提示词 (Prompts)
- 迁移了所有 Prompt Templates 到 `src/graph/prompt_templates/` 目录，包括：
  - `chat`, `chitchat`, `create_app`
  - `data_flow`, `data_page`, `data_structure`
  - `intent`, `modify_app`, `product_design`, `simple`

## 说明
- Python 实现使用了 `httpx` 进行异步 API 调用。
- 使用 `pydantic` 模型定义工具 Schema。
- `langgraph` 的 Python 库结构与 JS 版本略有不同，但逻辑保持一致。
- 子图（Subgraphs）逻辑已完整迁移，支持复杂的任务处理流程。
