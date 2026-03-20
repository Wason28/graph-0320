from unittest.mock import AsyncMock, patch

import pytest

from src.graph.mcp.server import _build_tool_wrapper
from src.graph.tools import get_coordinator_tools
from src.graph.tools.record_tools import create_record


def test_coordinator_exposes_create_record_with_values_argument():
    tool = next(tool for tool in get_coordinator_tools() if tool.name == "create_record")
    assert "collectionName" in tool.args
    assert "values" in tool.args
    assert tool.args["values"]["type"] == "object"


@pytest.mark.asyncio
async def test_mcp_wrapper_for_create_record_forwards_values_payload():
    with patch(
        "src.graph.mcp.server.invoke_graph_tool",
        AsyncMock(return_value={"ok": True}),
    ) as mock_invoke:
        wrapper = _build_tool_wrapper("createRecord", create_record)
        result = await wrapper(
            collectionName="wms_system_v2_outbound_management",
            values={"outbound_no": "OUT20260319001", "status": "posted"},
            token="token-1",
            project_id="proj-1",
            thread_id="thread-1",
            metadata={"source": "mcp"},
        )

    assert result == {"ok": True}
    mock_invoke.assert_awaited_once_with(
        "createRecord",
        {
            "collectionName": "wms_system_v2_outbound_management",
            "values": {"outbound_no": "OUT20260319001", "status": "posted"},
        },
        token="token-1",
        project_id="proj-1",
        thread_id="thread-1",
        metadata={"source": "mcp"},
    )
