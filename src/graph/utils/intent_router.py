from __future__ import annotations

from typing import Literal

Intent = Literal["data_structure", "data_flow", "data_page", "unknown"]


def detect_intent(text: str) -> Intent:
    """Lightweight intent detection for auto-routing.

    This intentionally uses heuristics (no extra LLM call) so CLI/MCP runs are fast
    and predictable. The coordinator prompt still exists as the primary source of truth.
    """
    if not text:
        return "unknown"

    t = text.lower()

    # Data structure: collections/fields/schema/relationships
    data_structure_kw = [
        "数据结构",
        "表",
        "字段",
        "建表",
        "模型",
        "schema",
        "collection",
        "collections",
        "field",
        "fields",
        "关系",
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

    # Prefer explicit matches.
    if _hit(data_structure_kw):
        return "data_structure"
    if _hit(data_flow_kw):
        return "data_flow"
    if _hit(data_page_kw):
        return "data_page"

    return "unknown"

