from unittest.mock import AsyncMock, patch

import pytest
from langchain_core.messages import AIMessage

from src.graph.chat_graph import coordinator_node_with_routing


@pytest.mark.asyncio
async def test_chat_graph_routes_backend_tool_calls_to_tool_node():
    coordinator_result = {
        "messages": [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_backend_1",
                        "name": "call_data_flow_manager",
                        "args": {
                            "todoIds": ["todo-1"],
                            "context": {"project_id": "proj_1"},
                        },
                    }
                ],
            )
        ],
        "currentNode": "coordinator_node",
    }

    with patch(
        "src.graph.chat_graph.coordinator_node",
        AsyncMock(return_value=coordinator_result),
    ) as mock_coordinator:
        command = await coordinator_node_with_routing(
            {"messages": [], "copilotkit": {"actions": []}},
            {"configurable": {"thread_id": "thread-1"}},
        )

    mock_coordinator.assert_awaited_once()
    assert command.goto == "tool_node"
    assert command.update == coordinator_result
