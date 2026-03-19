from __future__ import annotations

from typing import Literal

Intent = Literal["product_design", "data_structure", "data_flow", "data_page", "unknown"]


def _contains_any(text: str, patterns: list[str]) -> bool:
    return any(pattern.lower() in text for pattern in patterns)


def _is_project_scope_request(text: str) -> bool:
    if "项目" not in text and "project" not in text:
        return False

    domain_terms = [
        "产品设计",
        "需求分析",
        "模块规划",
        "数据流程",
        "流程",
        "工作流",
        "workflow",
        "flow",
        "集合",
        "数据表",
        "表结构",
        "字段",
        "field",
        "collection",
        "页面",
        "数据页面",
        "路由",
        "表单",
        "ui",
        "uischema",
        "ui schema",
    ]
    if _contains_any(text, domain_terms):
        return False

    project_terms = [
        "项目列表",
        "列出项目",
        "有哪些项目",
        "项目有哪些",
        "当前项目",
        "当前是哪个项目",
        "切换项目",
        "切换到项目",
        "设置当前项目",
        "project list",
        "list projects",
        "current project",
        "switch project",
        "set current project",
    ]
    return _contains_any(text, project_terms)


def detect_intent(text: str) -> Intent:
    """Lightweight intent detection for auto-routing.

    This intentionally uses heuristics (no extra LLM call) so CLI/MCP runs are fast
    and predictable. The coordinator prompt still exists as the primary source of truth.
    """
    if not text:
        return "unknown"

    t = text.lower()
    if _is_project_scope_request(t):
        return "unknown"

    # Data structure: collections/fields/schema/relationships
    product_design_kw = [
        "产品设计",
        "需求分析",
        "prd",
        "模块规划",
        "功能规划",
        "业务方案",
        "业务设计",
        "scope",
    ]

    # Data structure: collections/fields/schema/relationships
    data_structure_kw = [
        "数据结构",
        "字段",
        "建表",
        "数据表",
        "表结构",
        "业务表",
        "字段表",
        "模型",
        "schema",
        "collection",
        "collections",
        "field",
        "fields",
        "关联",
        "外键",
        "唯一",
        "索引",
    ]

    # Data flow: workflows/triggers/nodes
    data_flow_kw = [
        "数据流程",
        "流程",
        "工作流",
        "workflow",
        "flow",
        "节点",
        "触发",
        "trigger",
        "审批",
        "时序",
        "自动化",
    ]

    # Data page: UI/pages/routes/schema
    data_page_kw = [
        "数据页面",
        "页面",
        "界面",
        "ui",
        "ui schema",
        "uischema",
        "路由",
        "菜单",
        "列表",
        "详情",
        "表单",
        "dashboard",
        "看板",
        "layout",
        "布局",
    ]

    def _hit(kws: list[str]) -> bool:
        return any(k.lower() in t for k in kws)

    if _contains_any(t, ["uischema", "ui schema"]):
        return "data_page"

    # Prefer explicit matches.
    if _hit(product_design_kw):
        return "product_design"
    if _hit(data_structure_kw):
        return "data_structure"
    if _hit(data_flow_kw):
        return "data_flow"
    if _hit(data_page_kw):
        return "data_page"

    return "unknown"
