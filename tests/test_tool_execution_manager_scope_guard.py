from unittest.mock import AsyncMock, patch

import pytest
from langchain_core.messages import ToolMessage

from src.graph.subgraphs.tool_execution import invoke_tool_execution


@pytest.mark.asyncio
async def test_invoke_tool_execution_blocks_protected_domain_tool_without_manager():
    tool_calls = [
        {
            "id": "tc_create_field",
            "name": "createField",
            "args": {
                "collectionName": "proj_1_orders",
                "name": "status",
            },
        }
    ]

    with patch(
        "src.graph.subgraphs.tool_execution.create_tool_execution_subgraph",
        AsyncMock(),
    ) as mock_create_subgraph:
        result = await invoke_tool_execution(tool_calls, [])

    mock_create_subgraph.assert_not_called()
    assert len(result) == 1
    assert isinstance(result[0], ToolMessage)
    assert "call_data_structure_manager" in result[0].content


@pytest.mark.asyncio
async def test_invoke_tool_execution_allows_manager_tool():
    tool_calls = [
        {
            "id": "tc_manager",
            "name": "call_data_structure_manager",
            "args": {
                "todoIds": ["todo-1"],
                "context": {"project_id": "proj_1"},
            },
        }
    ]

    fake_subgraph = AsyncMock()
    fake_subgraph.ainvoke = AsyncMock(
        return_value={
            "tool_results": [ToolMessage(content='{"ok": true}', tool_call_id="tc_manager")]
        }
    )

    with patch(
        "src.graph.subgraphs.tool_execution.create_tool_execution_subgraph",
        return_value=fake_subgraph,
    ) as mock_create_subgraph:
        result = await invoke_tool_execution(tool_calls, [])

    mock_create_subgraph.assert_called_once()
    assert len(result) == 1
    assert result[0].tool_call_id == "tc_manager"

