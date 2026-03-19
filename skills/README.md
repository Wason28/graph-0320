# Skills Overview

`skills/` 是这个项目的技能入口层，目标是把领域规范从大 prompt 中拆出来，改成可维护、可逐层披露、可复用的知识包。

## Directory Layout

- `SKILL.md`
  - 根入口，目前主要用于兼容旧引用。
- `custom/`
  - 项目当前实际使用的技能集合。
- `public/`
  - 对外兼容或迁移期保留的技能入口。

## Current Skills

### Core Production Skills

- `custom/graph-coordinator/`
  - 协调器技能，负责项目选择、任务拆解、模块路由、执行循环、回复风格。
  - 适合总控编排，不承载具体模块细节规范。
- `custom/graph-data-structure/`
  - 数据结构技能，覆盖 collection / field / association / validation 建模。
  - 已支持按需加载文档。
- `custom/graph-data-flow/`
  - 数据流程技能，当前最完整，来源对齐 `nocobase-main` 工作流规范。
  - 已支持按需加载文档，是其它模块补齐时的参考基线。
- `custom/graph-data-page/`
  - 数据页面技能，覆盖 routes / blocks / views / ui schema / 页面模板。
  - 已支持按需加载文档，并按当前仓库可用工具做了约束对齐。

### Supporting Skills

- `custom/graph-product-design/`
  - 产品设计前置技能，用于把自然语言需求收敛成模块化建设任务。
- `custom/graph-simple-response/`
  - 轻量直接回复兜底技能。
  - 这是 fallback，不是重点扩展对象。

### Compatibility Skills

- `public/nocobase-workflow-builder/`
  - 历史兼容入口，实际内容已迁移到 `custom/graph-data-flow/`。

## Maturity Notes

- `graph-data-flow`
  - 规范最厚，最接近完整 NocoBase 工作流知识。
- `graph-data-page`
  - 已补强到可支持完整页面创建，但后续仍可以继续做摘要化和执行验证。
- `graph-data-structure`
  - 已具备 skill-first + 逐层披露能力，仍可继续补更多建模示例。
- `graph-coordinator`
  - 已从单文件 wrapper 升级为多文件技能。

## Design Rules

- 优先使用 `custom/` 下技能，不再扩展旧的大 prompt 模板。
- 技能内容尽量拆成多文件，避免把全部规范直接塞进 system prompt。
- 详细规范优先走按需加载；system prompt 只保留入口、约束和选择策略。
- 技能描述必须和运行时实际工具保持一致，避免出现 skill 写了但 tool 不存在的情况。

## Recommended Reading Order

1. `custom/graph-coordinator/SKILL.md`
2. `custom/graph-data-structure/SKILL.md`
3. `custom/graph-data-flow/SKILL.md`
4. `custom/graph-data-page/SKILL.md`

如果要继续补技能，建议优先检查：

1. skill 文档是否和运行时 tool 名一致
2. 是否支持逐层披露
3. 是否有来自 `nocobase-main` 的规范遗漏
4. 是否有可执行验证或测试覆盖
