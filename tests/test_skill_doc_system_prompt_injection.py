from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.messages import AIMessage, ToolMessage

from src.graph.subgraphs.data_flow_subgraph import data_flow_node
from src.graph.subgraphs.data_page_subgraph import data_page_node
from src.graph.subgraphs.data_structure_subgraph import data_structure_node


def _message_content(message):
    if hasattr(message, "content"):
        return message.content
    if isinstance(message, dict):
        return message.get("content", "")
    return ""


@pytest.mark.asyncio
async def test_data_flow_loaded_skill_docs_are_reinjected_into_system_prompt():
    captured = {}

    async def fake_ainvoke(messages, **kwargs):
        captured["system_prompt"] = _message_content(messages[0])
        return AIMessage(content="ok")

    mock_model = MagicMock()
    mock_model.bind_tools.return_value = mock_model
    mock_model.ainvoke = AsyncMock(side_effect=fake_ainvoke)

    state = {
        "input": {
            "currentTodos": [{"id": "todo-1", "content": "设计流程", "role": "data_flow", "status": "pending"}],
            "context": {"project_id": "proj_1", "collections": []},
            "additionalContext": {},
        },
        "messages": [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_read_overview",
                        "name": "readGraphDataFlowDoc",
                        "args": {"doc": "nodes/overview.md"},
                    }
                ],
            ),
            ToolMessage(
                content="# Node Types Overview\n\ndateCalculation",
                tool_call_id="tc_read_overview",
            ),
        ],
        "tool_results": [],
        "preloaded_skill_docs": "",
        "output": {"taskIds": [], "success": False, "result": "", "error": None, "verification": {}},
    }

    with patch("src.graph.subgraphs.data_flow_subgraph.get_model", return_value=mock_model):
        result = await data_flow_node(state)

    assert result["output"]["success"] is True
    assert "## Loaded Skill Docs" in captured["system_prompt"]
    assert "### nodes/overview.md" in captured["system_prompt"]
    assert "Node Types Overview" in captured["system_prompt"]


@pytest.mark.asyncio
async def test_data_structure_loaded_skill_docs_are_reinjected_into_system_prompt():
    captured = {}

    async def fake_ainvoke(messages, **kwargs):
        captured["system_prompt"] = _message_content(messages[0])
        return AIMessage(content="ok")

    mock_model = MagicMock()
    mock_model.bind_tools.return_value = mock_model
    mock_model.ainvoke = AsyncMock(side_effect=fake_ainvoke)

    state = {
        "input": {
            "currentTodos": [{"id": "todo-1", "content": "设计数据结构", "role": "data_structure", "status": "pending"}],
            "context": {"project_id": "proj_1", "collections": []},
            "additionalContext": {},
        },
        "messages": [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_read_types",
                        "name": "readGraphDataStructureDoc",
                        "args": {"doc": "collection-types.md"},
                    }
                ],
            ),
            ToolMessage(
                content="# Collection Types\n\nInheritance Collection Notes",
                tool_call_id="tc_read_types",
            ),
        ],
        "tool_results": [],
        "preloaded_skill_docs": "",
        "output": {"taskIds": [], "success": False, "result": "", "error": None, "verification": {}},
    }

    with patch("src.graph.subgraphs.data_structure_subgraph.get_model", return_value=mock_model):
        result = await data_structure_node(state)

    assert result["output"]["success"] is True
    assert "## Loaded Skill Docs" in captured["system_prompt"]
    assert "### collection-types.md" in captured["system_prompt"]
    assert "Inheritance Collection Notes" in captured["system_prompt"]


@pytest.mark.asyncio
async def test_data_page_loaded_skill_docs_are_reinjected_into_system_prompt():
    captured = {}

    async def fake_ainvoke(messages, **kwargs):
        captured["system_prompt"] = _message_content(messages[0])
        return AIMessage(content="ok")

    mock_model = MagicMock()
    mock_model.bind_tools.return_value = mock_model
    mock_model.ainvoke = AsyncMock(side_effect=fake_ainvoke)

    state = {
        "input": {
            "currentTodos": [{"id": "todo-1", "content": "设计页面", "role": "data_page", "status": "pending"}],
            "context": {"project_id": "proj_1", "collections": []},
            "additionalContext": {},
        },
        "messages": [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_read_routes",
                        "name": "readGraphDataPageDoc",
                        "args": {"doc": "routes.md"},
                    }
                ],
            ),
            ToolMessage(
                content="# Routes\n\n## Route Types\n\ngroup\nlink",
                tool_call_id="tc_read_routes",
            ),
        ],
        "tool_results": [],
        "preloaded_skill_docs": "",
        "output": {"taskIds": [], "success": False, "result": "", "error": None, "verification": {}},
    }

    with patch("src.graph.subgraphs.data_page_subgraph.get_model", return_value=mock_model):
        result = await data_page_node(state)

    assert result["output"]["success"] is True
    assert "## Loaded Skill Docs" in captured["system_prompt"]
    assert "### routes.md" in captured["system_prompt"]
    assert "Route Types" in captured["system_prompt"]
