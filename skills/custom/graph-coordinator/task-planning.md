# Task Planning

## When To Plan

Create todo items only when the work is large enough to benefit from staged execution.

Good cases:
- full application design
- several business modules at once
- multiple domain managers need to be called in sequence

Bad cases:
- a single page request
- one workflow request
- one schema change request
- a simple lookup

## Task Granularity

Tasks should be:
- concrete
- domain-specific
- executable in one manager call

Avoid vague tasks like:
- "设计数据结构"
- "设计用户模块"
- "完成页面设计"

Prefer tasks like:
- "设计订单集合，包含订单号、状态、总金额、下单时间字段"
- "设计订单创建流程，包含时间触发条件和状态更新节点"
- "设计订单管理页，包含表格、筛选和新建按钮"

## Role Mapping

Use these todo roles:
- `product_design`
- `data_structure`
- `data_flow`
- `data_page`
- `coordinator`

## Practical Rule

If the current coordinator execution cannot actually delegate to a role, do not create a todo plan that depends on that role being processed automatically.

If `call_product_design_manager` is available, product-design todo items are valid first-stage tasks for multi-domain work.

## Planning Heuristics

Use the smallest viable plan.

- 1 task:
  - one clear domain request
- 2 to 4 tasks:
  - one business module spanning several domains
- more than 4 tasks:
  - only when the user really asked for a larger system or phased delivery

Avoid exploding one simple user request into a long artificial checklist.

## Dependency Rules

When tasks depend on each other, encode that dependency in the order you execute them and in the task wording.

Examples:
- design order schema before order workflow
- design workflow before workflow-driven page hints
- inspect existing resources before deciding whether to create or update

## Good Task Shapes

Good:
- "设计客户集合及核心字段"
- "设计订单审批流程"
- "设计订单管理页，包含列表、筛选和详情入口"

Bad:
- "处理客户模块"
- "完成所有设计"
- "做一个完整系统"

## Todo Completion Discipline

If you create todo items:
- track which manager consumed them
- mark only the finished ones complete
- do not bulk-complete every item just because one manager returned a good result
