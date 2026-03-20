from unittest.mock import AsyncMock, patch

import pytest
from langchain_core.messages import AIMessage, ToolMessage

from src.graph.chat_graph import tool_execution_node


@pytest.mark.asyncio
async def test_tool_execution_blocks_direct_data_structure_tool_without_manager():
    state = {
        "messages": [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_create_field",
                        "name": "createField",
                        "args": {
                            "collectionName": "orders",
                            "name": "status",
                            "type": "string",
                            "interface": "input",
                        },
                    }
                ],
            )
        ],
        "currentNode": "coordinator_node",
    }

    with patch("src.graph.chat_graph.invoke_tool_execution", AsyncMock()) as mock_invoke:
        result = await tool_execution_node(state)

    mock_invoke.assert_not_awaited()
    assert len(result["messages"]) == 1
    assert isinstance(result["messages"][0], ToolMessage)
    assert "call_data_structure_manager" in result["messages"][0].content


@pytest.mark.asyncio
async def test_tool_execution_allows_manager_tools():
    state = {
        "messages": [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_manager",
                        "name": "call_data_structure_manager",
                        "args": {
                            "todoIds": ["todo-1"],
                            "context": {"project_id": "proj-1"},
                        },
                    }
                ],
            )
        ],
        "currentNode": "coordinator_node",
    }

    with patch(
        "src.graph.chat_graph.invoke_tool_execution",
        AsyncMock(return_value=[ToolMessage(content='{"ok": true}', tool_call_id="tc_manager")]),
    ) as mock_invoke:
        result = await tool_execution_node(state)

    mock_invoke.assert_awaited_once()
    assert result["messages"][0].tool_call_id == "tc_manager"


@pytest.mark.asyncio
async def test_tool_execution_updates_context_after_set_current_project():
    state = {
        "messages": [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_set_project",
                        "name": "set_current_project",
                        "args": {
                            "project_id": "crm_system",
                        },
                    }
                ],
            )
        ],
        "context": {"project_id": "wms_system_v2"},
        "currentNode": "coordinator_node",
    }

    with patch(
        "src.graph.chat_graph.invoke_tool_execution",
        AsyncMock(
            return_value=[
                ToolMessage(
                    content='{"success": true, "project_id": "crm_system"}',
                    tool_call_id="tc_set_project",
                )
            ]
        ),
    ) as mock_invoke:
        result = await tool_execution_node(state)

    mock_invoke.assert_awaited_once()
    assert result["context"]["project_id"] == "crm_system"
    assert result["projectSelectionPending"] is False
    assert result["pendingProjectSuggestions"] == []
    assert result["pendingProjectSelectionSource"] is None
