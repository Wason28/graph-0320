from unittest.mock import AsyncMock, patch

import pytest

from src.graph.mcp.registry import invoke_graph_tool


@pytest.mark.asyncio
async def test_invoke_graph_tool_blocks_protected_domain_tool():
    with patch("src.graph.mcp.registry.TOOL_REGISTRY", {"createField": object()}):
        with pytest.raises(PermissionError) as exc_info:
            await invoke_graph_tool(
                "createField",
                {"collectionName": "proj_1_orders", "name": "status"},
                token="token-1",
                project_id="proj_1",
            )

    assert "call_data_structure_manager" in str(exc_info.value)


@pytest.mark.asyncio
async def test_invoke_graph_tool_allows_manager_tool():
    fake_tool = AsyncMock()
    fake_tool.ainvoke = AsyncMock(return_value='{"ok": true}')

    with patch("src.graph.mcp.registry.TOOL_REGISTRY", {"callDataFlowManager": fake_tool}):
        result = await invoke_graph_tool(
            "callDataFlowManager",
            {"todoIds": ["todo-1"], "context": {"project_id": "proj_1"}},
            token="token-1",
            project_id="proj_1",
            thread_id="thread-1",
            metadata={"source": "mcp"},
        )

    assert result == {"ok": True}
    fake_tool.ainvoke.assert_awaited_once()

