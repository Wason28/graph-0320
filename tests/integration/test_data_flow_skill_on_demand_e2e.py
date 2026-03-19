import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.messages import AIMessage, ToolMessage

from src.graph.tools.routing_tools import call_data_flow_manager


def message_content(message):
    if hasattr(message, "content"):
        return message.content
    if isinstance(message, dict):
        return message.get("content", "")
    return ""


@pytest.mark.asyncio
async def test_call_data_flow_manager_loads_skill_docs_on_demand():
    captured_model_inputs = []

    async def fake_ainvoke(messages, config=None):
        captured_model_inputs.append(messages)

        if len(captured_model_inputs) == 1:
            system_prompt = message_content(messages[0])

            assert "On-Demand Loading" in system_prompt
            assert "readGraphDataFlowDoc" in system_prompt
            assert "nodes/overview.md" in system_prompt
            assert "Node Types Overview" not in system_prompt
            assert "Complete Node Type List" not in system_prompt

            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_read_overview",
                        "name": "readGraphDataFlowDoc",
                        "args": {"doc": "nodes/overview.md"},
                    }
                ],
            )

        system_prompt = message_content(messages[0])
        assert "## Loaded Skill Docs" in system_prompt
        assert "### nodes/overview.md" in system_prompt
        assert "Node Types Overview" in system_prompt
        assert "dateCalculation" in system_prompt

        assert any(
            isinstance(message, ToolMessage)
            and message.tool_call_id == "tc_read_overview"
            and "Node Types Overview" in message.content
            and "dateCalculation" in message.content
            for message in messages
        )

        return AIMessage(
            content="Loaded the node overview on demand and confirmed that `dateCalculation` is a supported node type."
        )

    mock_llm = MagicMock()
    mock_llm.bind_tools.return_value = mock_llm
    mock_llm.ainvoke = AsyncMock(side_effect=fake_ainvoke)

    full_context = {
        "project_id": "proj_1",
        "collections": [
            {
                "name": "orders",
                "title": "Orders",
                "fields": [
                    {
                        "name": "status",
                        "uiSchema": {"title": "Status"},
                    }
                ],
            }
        ],
    }
    todo_list = {
        "items": [
            {
                "id": "todo-1",
                "content": "Design a workflow for completed orders.",
                "role": "data_flow",
                "status": "pending",
            }
        ]
    }
    runtime_config = {
        "configurable": {"thread_id": "test-thread"},
        "metadata": {"token": "test-token"},
    }

    with (
        patch("src.graph.subgraphs.data_flow_subgraph.ChatOpenAI", return_value=mock_llm),
        patch(
            "src.graph.tools.routing_tools.build_context_with_collections",
            AsyncMock(return_value=full_context),
        ),
        patch("src.graph.tools.routing_tools.load_todolist", return_value=todo_list),
    ):
        raw_response = await call_data_flow_manager.ainvoke(
            {
                "todoIds": ["todo-1"],
                "context": {"project_id": "proj_1"},
            },
            config=runtime_config,
        )

    response = json.loads(raw_response)

    assert mock_llm.ainvoke.await_count == 2
    assert len(captured_model_inputs) == 2
    assert response["success"] is True
    assert response["successCount"] == 1
    assert response["errorCount"] == 0
    assert response["verification"]["status"] == "not_verified"
    assert response["results"][0]["todoId"] == "todo-1"
    assert response["results"][0]["verification"]["performed"] is False
    assert "dateCalculation" in response["results"][0]["result"]


@pytest.mark.asyncio
async def test_call_data_flow_manager_preloads_relevant_skill_docs_into_system_prompt():
    captured_model_inputs = []

    async def fake_ainvoke(messages, config=None):
        captured_model_inputs.append(messages)
        system_prompt = message_content(messages[0])

        assert "## Preloaded Skill Docs" in system_prompt
        assert "### nodes/triggers.md" in system_prompt
        assert "### nodes/data-operations.md" in system_prompt
        assert "Schedule Event Trigger" in system_prompt
        assert "## 2. Update Node" in system_prompt

        return AIMessage(
            content="Created a workflow with a schedule trigger and an update node."
        )

    mock_llm = MagicMock()
    mock_llm.bind_tools.return_value = mock_llm
    mock_llm.ainvoke = AsyncMock(side_effect=fake_ainvoke)

    full_context = {
        "project_id": "proj_1",
        "collections": [
            {
                "name": "orders",
                "title": "Orders",
                "fields": [
                    {
                        "name": "status",
                        "uiSchema": {"title": "Status"},
                    }
                ],
            }
        ],
    }
    todo_list = {
        "items": [
            {
                "id": "todo-1",
                "content": "设计一个由时间触发器和更新节点两个节点组成的数据流程",
                "role": "data_flow",
                "status": "pending",
            }
        ]
    }
    runtime_config = {
        "configurable": {"thread_id": "test-thread"},
        "metadata": {"token": "test-token"},
    }

    with (
        patch("src.graph.subgraphs.data_flow_subgraph.ChatOpenAI", return_value=mock_llm),
        patch(
            "src.graph.tools.routing_tools.build_context_with_collections",
            AsyncMock(return_value=full_context),
        ),
        patch("src.graph.tools.routing_tools.load_todolist", return_value=todo_list),
    ):
        raw_response = await call_data_flow_manager.ainvoke(
            {
                "todoIds": ["todo-1"],
                "context": {"project_id": "proj_1"},
            },
            config=runtime_config,
        )

    response = json.loads(raw_response)

    assert mock_llm.ainvoke.await_count == 1
    assert len(captured_model_inputs) == 1
    assert response["success"] is True
    assert response["successCount"] == 1
    assert response["errorCount"] == 0
    assert response["results"][0]["verification"]["status"] == "not_verified"


@pytest.mark.asyncio
async def test_call_data_flow_manager_runs_deterministic_verification_after_mutation():
    captured_model_inputs = []

    async def fake_ainvoke(messages, config=None):
        captured_model_inputs.append(messages)
        if len(captured_model_inputs) == 1:
            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_create_flow",
                        "name": "create_flow",
                        "args": {
                            "projectId": "proj_1",
                            "values": {"title": "订单归档流程", "type": "schedule", "config": {"mode": 0}},
                        },
                    }
                ],
            )
        return AIMessage(content="已完成流程创建。")

    mock_llm = MagicMock()
    mock_llm.bind_tools.return_value = mock_llm
    mock_llm.ainvoke = AsyncMock(side_effect=fake_ainvoke)

    full_context = {
        "project_id": "proj_1",
        "collections": [
            {
                "name": "orders",
                "title": "Orders",
                "fields": [{"name": "status", "uiSchema": {"title": "Status"}}],
            }
        ],
    }
    todo_list = {
        "items": [
            {
                "id": "todo-1",
                "content": "创建一个定时归档流程",
                "role": "data_flow",
                "status": "pending",
            }
        ]
    }
    runtime_config = {
        "configurable": {"thread_id": "test-thread"},
        "metadata": {"token": "test-token"},
    }

    with (
        patch("src.graph.subgraphs.data_flow_subgraph.ChatOpenAI", return_value=mock_llm),
        patch(
            "src.graph.tools.routing_tools.build_context_with_collections",
            AsyncMock(return_value=full_context),
        ),
        patch("src.graph.tools.routing_tools.load_todolist", return_value=todo_list),
        patch("src.graph.services.flow_service.FlowService.create_flow", AsyncMock(return_value={"id": 101})),
        patch(
            "src.graph.services.flow_service.FlowService.get_flow",
            AsyncMock(
                return_value={
                    "id": 101,
                    "type": "schedule",
                    "config": {
                        "mode": 0,
                        "startsOn": "2026-01-01T00:00:00.000Z",
                        "repeat": None,
                        "endsOn": None,
                        "limit": None,
                    },
                    "nodes": [{"id": 1001, "type": "update", "title": "更新订单", "upstreamId": None}],
                }
            ),
        ),
    ):
        raw_response = await call_data_flow_manager.ainvoke(
            {
                "todoIds": ["todo-1"],
                "context": {"project_id": "proj_1"},
            },
            config=runtime_config,
        )

    response = json.loads(raw_response)

    assert mock_llm.ainvoke.await_count == 2
    assert response["verification"]["performed"] is True
    assert response["verification"]["status"] == "passed"
    assert response["results"][0]["verification"]["targets"][0]["flowId"] == 101


@pytest.mark.asyncio
async def test_call_data_flow_manager_can_enable_existing_flow_via_update_flow():
    captured_model_inputs = []

    async def fake_ainvoke(messages, config=None):
        captured_model_inputs.append(messages)
        if len(captured_model_inputs) == 1:
            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_update_flow",
                        "name": "update_flow",
                        "args": {
                            "flowId": 101,
                            "values": {"enabled": True},
                        },
                    }
                ],
            )
        return AIMessage(content="已启用流程 101。")

    mock_llm = MagicMock()
    mock_llm.bind_tools.return_value = mock_llm
    mock_llm.ainvoke = AsyncMock(side_effect=fake_ainvoke)

    full_context = {
        "project_id": "proj_1",
        "collections": [
            {
                "name": "orders",
                "title": "Orders",
                "fields": [{"name": "status", "uiSchema": {"title": "Status"}}],
            }
        ],
    }
    todo_list = {
        "items": [
            {
                "id": "todo-1",
                "content": "启用订单归档流程 101",
                "role": "data_flow",
                "status": "pending",
            }
        ]
    }
    runtime_config = {
        "configurable": {"thread_id": "test-thread"},
        "metadata": {"token": "test-token"},
    }

    with (
        patch("src.graph.subgraphs.data_flow_subgraph.ChatOpenAI", return_value=mock_llm),
        patch(
            "src.graph.tools.routing_tools.build_context_with_collections",
            AsyncMock(return_value=full_context),
        ),
        patch("src.graph.tools.routing_tools.load_todolist", return_value=todo_list),
        patch("src.graph.services.flow_service.FlowService.update_flow", AsyncMock(return_value={"id": 101, "enabled": True})) as mock_update_flow,
        patch(
            "src.graph.services.flow_service.FlowService.get_flow",
            AsyncMock(
                return_value={
                    "id": 101,
                    "type": "schedule",
                    "enabled": True,
                    "config": {
                        "mode": 0,
                        "startsOn": "2026-01-01T00:00:00.000Z",
                        "repeat": None,
                        "endsOn": None,
                        "limit": None,
                    },
                    "nodes": [{"id": 1001, "type": "update", "title": "更新订单", "upstreamId": None}],
                }
            ),
        ),
    ):
        raw_response = await call_data_flow_manager.ainvoke(
            {
                "todoIds": ["todo-1"],
                "context": {"project_id": "proj_1"},
            },
            config=runtime_config,
        )

    response = json.loads(raw_response)

    mock_update_flow.assert_awaited_once_with(101, {"enabled": True, "config": {}})
    assert response["success"] is True
    assert response["verification"]["performed"] is True
    assert response["verification"]["status"] == "passed"
    assert "已启用流程 101" in response["results"][0]["result"]


@pytest.mark.asyncio
async def test_call_data_flow_manager_can_execute_and_monitor_flow():
    captured_model_inputs = []

    async def fake_ainvoke(messages, config=None):
        captured_model_inputs.append(messages)
        if len(captured_model_inputs) == 1:
            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_execute_flow",
                        "name": "executeFlow",
                        "args": {
                            "flowId": 101,
                            "context": {"orderId": "SO-1"},
                            "autoRevision": True,
                        },
                    }
                ],
            )
        if len(captured_model_inputs) == 2:
            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_get_execs",
                        "name": "getFlowExecutions",
                        "args": {"flowId": 101, "limit": 5, "offset": 0},
                    }
                ],
            )
        return AIMessage(content="流程已执行，并已读取最近执行记录。")

    mock_llm = MagicMock()
    mock_llm.bind_tools.return_value = mock_llm
    mock_llm.ainvoke = AsyncMock(side_effect=fake_ainvoke)

    full_context = {
        "project_id": "proj_1",
        "collections": [
            {
                "name": "orders",
                "title": "Orders",
                "fields": [{"name": "status", "uiSchema": {"title": "Status"}}],
            }
        ],
    }
    todo_list = {
        "items": [
            {
                "id": "todo-1",
                "content": "执行订单归档流程并查看最近执行记录",
                "role": "data_flow",
                "status": "pending",
            }
        ]
    }
    runtime_config = {
        "configurable": {"thread_id": "test-thread"},
        "metadata": {"token": "test-token"},
    }

    with (
        patch("src.graph.subgraphs.data_flow_subgraph.ChatOpenAI", return_value=mock_llm),
        patch(
            "src.graph.tools.routing_tools.build_context_with_collections",
            AsyncMock(return_value=full_context),
        ),
        patch("src.graph.tools.routing_tools.load_todolist", return_value=todo_list),
        patch(
            "src.graph.services.flow_service.FlowService.execute_flow",
            AsyncMock(return_value={"execution": {"id": 9001, "status": 0}}),
        ) as mock_execute_flow,
        patch(
            "src.graph.services.flow_service.FlowService.get_flow_executions",
            AsyncMock(return_value=[{"id": 9001, "status": 0}]),
        ) as mock_get_executions,
    ):
        raw_response = await call_data_flow_manager.ainvoke(
            {
                "todoIds": ["todo-1"],
                "context": {"project_id": "proj_1"},
            },
            config=runtime_config,
        )

    response = json.loads(raw_response)

    mock_execute_flow.assert_awaited_once_with(101, {"orderId": "SO-1"}, True)
    mock_get_executions.assert_awaited_once_with(101, 5, 0)
    assert mock_llm.ainvoke.await_count == 3
    assert response["success"] is True
    assert response["verification"]["performed"] is False
    assert "流程已执行" in response["results"][0]["result"]
