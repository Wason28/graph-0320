import sys
from types import ModuleType
from unittest.mock import AsyncMock, patch

import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from src.graph.mcp.server import _build_tool_wrapper, create_server


class _ToolWithSchema:
    description = "Fake graph tool"
    args_schema = None


@pytest.mark.asyncio
async def test_build_tool_wrapper_forwards_runtime_metadata():
    tool = _ToolWithSchema()

    with patch(
        "src.graph.mcp.server.invoke_graph_tool",
        AsyncMock(return_value={"ok": True}),
    ) as mock_invoke:
        wrapper = _build_tool_wrapper("callDataFlowManager", tool)
        result = await wrapper(
            {"todoIds": ["todo-1"]},
            token="token-1",
            project_id="proj-1",
            thread_id="thread-1",
            metadata={"source": "mcp"},
        )

    assert result == {"ok": True}
    mock_invoke.assert_awaited_once_with(
        "callDataFlowManager",
        {"todoIds": ["todo-1"]},
        token="token-1",
        project_id="proj-1",
        thread_id="thread-1",
        metadata={"source": "mcp"},
    )


@pytest.mark.asyncio
async def test_graph_chat_passes_runtime_config_and_returns_tool_trace():
    fake_result = {
        "messages": [
            HumanMessage(content="设计一个订单页面"),
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_1",
                        "name": "call_data_page_manager",
                        "args": {"todoIds": ["todo-1"], "context": {"project_id": "proj-1"}},
                    }
                ],
            ),
            ToolMessage(content='{"ok": true}', tool_call_id="tc_1"),
            AIMessage(content="页面设计已完成。"),
        ]
    }

    fake_graph = AsyncMock()
    fake_graph.ainvoke = AsyncMock(return_value=fake_result)

    class _FakeMCP:
        def tool(self):
            def decorator(fn):
                setattr(self, fn.__name__, fn)
                return fn

            return decorator

    fake_fastmcp_module = ModuleType("mcp.server.fastmcp")
    fake_fastmcp_module.FastMCP = lambda name: _FakeMCP()

    fake_mcp_server_module = ModuleType("mcp.server")
    fake_mcp_server_module.fastmcp = fake_fastmcp_module

    fake_mcp_module = ModuleType("mcp")
    fake_mcp_module.server = fake_mcp_server_module

    fake_chat_graph_module = ModuleType("src.graph.chat_graph")
    fake_chat_graph_module.graph = fake_graph

    with patch.dict(
        sys.modules,
        {
            "mcp": fake_mcp_module,
            "mcp.server": fake_mcp_server_module,
            "mcp.server.fastmcp": fake_fastmcp_module,
            "src.graph.chat_graph": fake_chat_graph_module,
        },
    ), patch("src.graph.mcp.server.TOOL_REGISTRY", {}), patch(
        "src.graph.mcp.server.GRAPH_SERVICE_REGISTRY", {}
    ):
        mcp = create_server()
        response = await mcp.graphChat(
            "设计一个订单页面",
            context={"project_id": "proj-from-context"},
            thread_id="thread-42",
            token="token-42",
            metadata={"source": "mcp"},
        )

    fake_graph.ainvoke.assert_awaited_once()
    _, kwargs = fake_graph.ainvoke.await_args
    assert kwargs["config"] == {
        "configurable": {"thread_id": "thread-42"},
        "metadata": {
            "token": "token-42",
            "project_id": "proj-from-context",
            "source": "mcp",
        },
    }
    assert response["answer"] == "页面设计已完成。"
    assert response["tool_calls"] == [
        {
            "id": "tc_1",
            "name": "call_data_page_manager",
            "args": {"todoIds": ["todo-1"], "context": {"project_id": "proj-1"}},
            "type": "tool_call",
        }
    ]
    assert response["tool_messages"] == [{"tool_call_id": "tc_1", "content": '{"ok": true}'}]
