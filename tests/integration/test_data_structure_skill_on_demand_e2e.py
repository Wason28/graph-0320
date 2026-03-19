import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.messages import AIMessage, ToolMessage

from src.graph.tools.routing_tools import call_data_structure_manager


def message_content(message):
    if hasattr(message, "content"):
        return message.content
    if isinstance(message, dict):
        return message.get("content", "")
    return ""


@pytest.mark.asyncio
async def test_call_data_structure_manager_loads_skill_docs_on_demand():
    captured_model_inputs = []

    async def fake_ainvoke(messages, config=None):
        captured_model_inputs.append(messages)

        if len(captured_model_inputs) == 1:
            system_prompt = message_content(messages[0])

            assert "On-Demand Loading" in system_prompt
            assert "readGraphDataStructureDoc" in system_prompt
            assert "collection-types.md" in system_prompt
            assert "field-catalog.md" in system_prompt
            assert "Main vs External Data Source Support" not in system_prompt

            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_read_collection_types",
                        "name": "readGraphDataStructureDoc",
                        "args": {"doc": "collection-types.md"},
                    }
                ],
            )

        system_prompt = message_content(messages[0])
        assert "## Loaded Skill Docs" in system_prompt
        assert "### collection-types.md" in system_prompt
        assert "Main vs External Data Source Support" in system_prompt
        assert "Inheritance Collection Notes" in system_prompt

        assert any(
            isinstance(message, ToolMessage)
            and message.tool_call_id == "tc_read_collection_types"
            and "Main vs External Data Source Support" in message.content
            and "Inheritance Collection Notes" in message.content
            for message in messages
        )

        return AIMessage(
            content="Loaded collection type guidance on demand and confirmed inheritance collections should be used only when explicitly required."
        )

    mock_llm = MagicMock()
    mock_llm.bind_tools.return_value = mock_llm
    mock_llm.ainvoke = AsyncMock(side_effect=fake_ainvoke)

    full_context = {"project_id": "proj_1", "collections": []}
    todo_list = {
        "items": [
            {
                "id": "todo-1",
                "content": "Design the product and warehouse schema.",
                "role": "data_structure",
                "status": "pending",
            }
        ]
    }
    runtime_config = {
        "configurable": {"thread_id": "test-thread"},
        "metadata": {"token": "test-token"},
    }

    with (
        patch("src.graph.subgraphs.data_structure_subgraph.ChatOpenAI", return_value=mock_llm),
        patch(
            "src.graph.tools.routing_tools.build_context_with_collections",
            AsyncMock(return_value=full_context),
        ),
        patch("src.graph.tools.routing_tools.load_todolist", return_value=todo_list),
    ):
        raw_response = await call_data_structure_manager.ainvoke(
            {
                "todoIds": ["todo-1"],
                "context": {"project_id": "proj_1"},
            },
            config=runtime_config,
        )

    response = json.loads(raw_response)

    assert mock_llm.ainvoke.await_count == 2
    assert response["success"] is True
    assert response["verification"]["performed"] is False
    assert response["results"][0]["todoId"] == "todo-1"
    assert response["results"][0]["verification"]["status"] == "not_verified"
    assert "inheritance collections" in response["results"][0]["result"]


@pytest.mark.asyncio
async def test_call_data_structure_manager_preloads_relevant_skill_docs_into_system_prompt():
    captured_model_inputs = []

    async def fake_ainvoke(messages, config=None):
        captured_model_inputs.append(messages)
        system_prompt = message_content(messages[0])

        assert "## Preloaded Skill Docs" in system_prompt
        assert "### collection-modeling.md" in system_prompt
        assert "### field-types.md" in system_prompt
        assert "### associations.md" in system_prompt
        assert "# Collection Modeling" in system_prompt
        assert "# Associations" in system_prompt

        return AIMessage(
            content="Created collections and relation modeling guidance from preloaded docs."
        )

    mock_llm = MagicMock()
    mock_llm.bind_tools.return_value = mock_llm
    mock_llm.ainvoke = AsyncMock(side_effect=fake_ainvoke)

    full_context = {"project_id": "proj_1", "collections": []}
    todo_list = {
        "items": [
            {
                "id": "todo-1",
                "content": "设计订单和客户两个实体，定义金额和下单时间字段，并建立一对多关系",
                "role": "data_structure",
                "status": "pending",
            }
        ]
    }
    runtime_config = {
        "configurable": {"thread_id": "test-thread"},
        "metadata": {"token": "test-token"},
    }

    with (
        patch("src.graph.subgraphs.data_structure_subgraph.ChatOpenAI", return_value=mock_llm),
        patch(
            "src.graph.tools.routing_tools.build_context_with_collections",
            AsyncMock(return_value=full_context),
        ),
        patch("src.graph.tools.routing_tools.load_todolist", return_value=todo_list),
    ):
        raw_response = await call_data_structure_manager.ainvoke(
            {
                "todoIds": ["todo-1"],
                "context": {"project_id": "proj_1"},
            },
            config=runtime_config,
        )

    response = json.loads(raw_response)

    assert mock_llm.ainvoke.await_count == 1
    assert response["success"] is True
    assert response["results"][0]["todoId"] == "todo-1"
    assert response["results"][0]["verification"]["status"] == "not_verified"


@pytest.mark.asyncio
async def test_call_data_structure_manager_system_prompt_forbids_internal_field_storage_questions():
    captured_model_inputs = []

    async def fake_ainvoke(messages, config=None):
        captured_model_inputs.append(messages)
        system_prompt = message_content(messages[0])

        assert "Do not ask the user which internal collection/table stores field definitions" in system_prompt
        assert "Do not use generic record-query tools to guess where field metadata is stored" in system_prompt
        assert "If the user asks for core/common fields, create a practical starter field set directly" in system_prompt
        assert "Use `updateField` to repair wrong relation targets" in system_prompt
        assert "If a relation field points to the wrong collection, patch its `target` with `updateField`" in system_prompt

        return AIMessage(content="我会直接使用 createField 和 listFields 完成字段创建与校验。")

    mock_llm = MagicMock()
    mock_llm.bind_tools.return_value = mock_llm
    mock_llm.ainvoke = AsyncMock(side_effect=fake_ainvoke)

    full_context = {
        "project_id": "proj_1",
        "collections": [{"name": "proj_1_wms_stock_out_orders", "title": "出库单", "fields": []}],
    }
    todo_list = {
        "items": [
            {
                "id": "todo-1",
                "content": "给出库单添加核心字段",
                "role": "data_structure",
                "status": "pending",
            }
        ]
    }
    runtime_config = {
        "configurable": {"thread_id": "test-thread"},
        "metadata": {"token": "test-token"},
    }

    with (
        patch("src.graph.subgraphs.data_structure_subgraph.ChatOpenAI", return_value=mock_llm),
        patch(
            "src.graph.tools.routing_tools.build_context_with_collections",
            AsyncMock(return_value=full_context),
        ),
        patch("src.graph.tools.routing_tools.load_todolist", return_value=todo_list),
    ):
        raw_response = await call_data_structure_manager.ainvoke(
            {
                "todoIds": ["todo-1"],
                "context": {"project_id": "proj_1"},
            },
            config=runtime_config,
        )

    response = json.loads(raw_response)

    assert mock_llm.ainvoke.await_count == 1
    assert response["success"] is True
    assert "createField" in response["results"][0]["result"]


@pytest.mark.asyncio
async def test_call_data_structure_manager_runs_deterministic_verification_after_mutation():
    captured_model_inputs = []

    async def fake_ainvoke(messages, config=None):
        captured_model_inputs.append(messages)
        if len(captured_model_inputs) == 1:
            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_create_field",
                        "name": "createField",
                        "args": {
                            "collectionName": "proj_1_orders",
                            "name": "status",
                            "type": "string",
                            "interface": "input",
                        },
                    }
                ],
            )
        return AIMessage(content="已完成字段创建。")

    mock_llm = MagicMock()
    mock_llm.bind_tools.return_value = mock_llm
    mock_llm.ainvoke = AsyncMock(side_effect=fake_ainvoke)

    full_context = {
        "project_id": "proj_1",
        "collections": [{"name": "proj_1_orders", "title": "Orders", "fields": []}],
    }
    todo_list = {
        "items": [
            {
                "id": "todo-1",
                "content": "给订单表新增状态字段",
                "role": "data_structure",
                "status": "pending",
            }
        ]
    }
    runtime_config = {
        "configurable": {"thread_id": "test-thread"},
        "metadata": {"token": "test-token"},
    }

    with (
        patch("src.graph.subgraphs.data_structure_subgraph.ChatOpenAI", return_value=mock_llm),
        patch(
            "src.graph.tools.routing_tools.build_context_with_collections",
            AsyncMock(return_value=full_context),
        ),
        patch("src.graph.tools.routing_tools.load_todolist", return_value=todo_list),
        patch("src.graph.services.field_service.FieldService.create_field", AsyncMock(return_value={"name": "status"})),
        patch("src.graph.services.field_service.FieldService.fetch_fields", AsyncMock(return_value=[{"name": "status"}])),
    ):
        raw_response = await call_data_structure_manager.ainvoke(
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
    assert response["results"][0]["verification"]["targets"][0]["fieldName"] == "status"
