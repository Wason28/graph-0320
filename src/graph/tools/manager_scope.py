from __future__ import annotations

import json
from typing import Any

from langchain_core.messages import ToolMessage


MANAGER_ENFORCEMENT = {
    "data_structure": {
        "manager": "call_data_structure_manager",
        "tools": {
            "listCollections",
            "list_collections",
            "fetch_collection_data",
            "create_collection",
            "update_collection",
            "delete_collection",
            "listFields",
            "list_fields",
            "getField",
            "get_field",
            "createField",
            "create_field",
            "updateField",
            "update_field",
            "deleteField",
            "delete_field",
            "readGraphDataStructureDoc",
            "read_graph_data_structure_doc",
        },
    },
    "data_flow": {
        "manager": "call_data_flow_manager",
        "tools": {
            "create_flow",
            "update_flow",
            "get_flow",
            "create_node",
            "update_node",
            "delete_node",
            "executeFlow",
            "execute_flow",
            "getFlowExecutions",
            "get_flow_executions",
            "list_flows",
            "delete_flow",
            "readGraphDataFlowDoc",
            "read_graph_data_flow_doc",
        },
    },
    "data_page": {
        "manager": "call_data_page_manager",
        "tools": {
            "listPages",
            "list_pages",
            "getPage",
            "get_page",
            "createPage",
            "create_page",
            "updatePage",
            "update_page",
            "deletePage",
            "delete_page",
            "getUiSchema",
            "get_ui_schema",
            "getUiSchemaProperties",
            "get_ui_schema_properties",
            "updateUiSchema",
            "update_ui_schema",
            "insertUiSchemaAdjacent",
            "insert_ui_schema_adjacent",
            "readGraphDataPageDoc",
            "read_graph_data_page_doc",
        },
    },
}

PROTECTED_TOOL_TO_MANAGER = {
    tool_name: rules["manager"]
    for rules in MANAGER_ENFORCEMENT.values()
    for tool_name in rules["tools"]
}


def get_required_manager(tool_name: str | None) -> str | None:
    if not tool_name:
        return None
    return PROTECTED_TOOL_TO_MANAGER.get(tool_name)


def build_manager_scope_tool_messages(tool_calls: list[dict[str, Any]]) -> list[ToolMessage]:
    errors: list[ToolMessage] = []
    for tool_call in tool_calls:
        tool_name = tool_call.get("name")
        tool_call_id = tool_call.get("id")
        required_manager = get_required_manager(tool_name)
        if not required_manager or not tool_call_id:
            continue
        errors.append(
            ToolMessage(
                content=json.dumps(
                    {
                        "error": (
                            f"Tool '{tool_name}' cannot run directly from the top-level executor. "
                            f"Call '{required_manager}' first and let that manager decide the concrete tool steps."
                        ),
                        "required_manager": required_manager,
                        "tool": tool_name,
                    }
                ),
                tool_call_id=tool_call_id,
            )
        )
    return errors
