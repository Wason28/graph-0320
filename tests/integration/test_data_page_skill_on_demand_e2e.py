import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.messages import AIMessage, ToolMessage

from src.graph.tools.routing_tools import call_data_page_manager


def message_content(message):
    if hasattr(message, "content"):
        return message.content
    if isinstance(message, dict):
        return message.get("content", "")
    return ""


def build_renderable_management_page_schema(schema_uid: str = "schema_10", collection: str = "orders"):
    return {
        "x-uid": schema_uid,
        "x-component": "Page",
        "properties": {
            "tab_1": {
                "x-uid": "tab_1",
                "x-component": "Grid",
                "properties": {
                    "row_1": {
                        "x-uid": "row_1",
                        "x-component": "Grid.Row",
                        "properties": {
                            "col_1": {
                                "x-uid": "col_1",
                                "x-component": "Grid.Col",
                                "properties": {
                                    "table_block": {
                                        "x-uid": "block_1",
                                        "x-decorator": "TableBlockProvider",
                                        "x-decorator-props": {
                                            "collection": collection,
                                            "resource": collection,
                                            "action": "list",
                                        },
                                        "x-component": "CardItem",
                                        "properties": {
                                            "actions": {"x-uid": "actions_1", "x-component": "ActionBar"},
                                            "table": {
                                                "x-uid": "table_1",
                                                "x-component": "TableV2",
                                                "x-component-props": {
                                                    "rowKey": "id",
                                                    "useProps": "{{ useTableBlockProps }}",
                                                },
                                                "properties": {
                                                    "status_col": {
                                                        "x-uid": "status_col_1",
                                                        "x-component": "TableV2.Column",
                                                        "x-decorator": "TableV2.Column.Decorator",
                                                        "properties": {
                                                            "status": {
                                                                "x-uid": "field_1",
                                                                "x-component": "CollectionField",
                                                                "x-collection-field": f"{collection}.status",
                                                            }
                                                        },
                                                    }
                                                },
                                            },
                                        },
                                    }
                                },
                            }
                        },
                    }
                },
            }
        },
    }


@pytest.mark.asyncio
async def test_call_data_page_manager_loads_skill_docs_on_demand():
    captured_model_inputs = []

    async def fake_ainvoke(messages, config=None):
        captured_model_inputs.append(messages)

        if len(captured_model_inputs) == 1:
            system_prompt = message_content(messages[0])

            assert "On-Demand Loading" in system_prompt
            assert "readGraphDataPageDoc" in system_prompt
            assert "routes.md" in system_prompt
            assert "blocks.md" in system_prompt
            assert "Route Types" not in system_prompt

            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_read_routes",
                        "name": "readGraphDataPageDoc",
                        "args": {"doc": "routes.md"},
                    }
                ],
            )

        system_prompt = message_content(messages[0])
        assert "## Loaded Skill Docs" in system_prompt
        assert "### routes.md" in system_prompt
        assert "Route Types" in system_prompt
        assert "group" in system_prompt
        assert "link" in system_prompt

        assert any(
            isinstance(message, ToolMessage)
            and message.tool_call_id == "tc_read_routes"
            and "Route Types" in message.content
            and "group" in message.content
            and "link" in message.content
            for message in messages
        )

        return AIMessage(
            content="Loaded route guidance on demand and confirmed that group/page/link are the safe route types in this repo."
        )

    mock_llm = MagicMock()
    mock_llm.bind_tools.return_value = mock_llm
    mock_llm.ainvoke = AsyncMock(side_effect=fake_ainvoke)

    full_context = {
        "project_id": "proj_1",
        "collections": [
            {
                "name": "proj_1_orders",
                "title": "Orders",
                "fields": [{"name": "order_no", "uiSchema": {"title": "Order No"}}],
            }
        ],
    }
    todo_list = {
        "items": [
            {
                "id": "todo-1",
                "content": "Design an orders management page.",
                "role": "data_page",
                "status": "pending",
            }
        ]
    }
    runtime_config = {
        "configurable": {"thread_id": "test-thread"},
        "metadata": {"token": "test-token"},
    }

    with (
        patch("src.graph.subgraphs.data_page_subgraph.ChatOpenAI", return_value=mock_llm),
        patch(
            "src.graph.tools.routing_tools.build_context_with_collections",
            AsyncMock(return_value=full_context),
        ),
        patch("src.graph.tools.routing_tools.load_todolist", return_value=todo_list),
    ):
        raw_response = await call_data_page_manager.ainvoke(
            {
                "todoIds": ["todo-1"],
                "context": {"project_id": "proj_1"},
            },
            config=runtime_config,
        )

    response = json.loads(raw_response)

    assert mock_llm.ainvoke.await_count == 2
    assert response["success"] is True
    assert response["verification"]["status"] == "not_verified"
    assert response["results"][0]["todoId"] == "todo-1"
    assert response["results"][0]["verification"]["performed"] is False
    assert "group/page/link" in response["results"][0]["result"]


@pytest.mark.asyncio
async def test_call_data_page_manager_preloads_relevant_skill_docs_into_system_prompt():
    captured_model_inputs = []

    async def fake_ainvoke(messages, config=None):
        captured_model_inputs.append(messages)
        system_prompt = message_content(messages[0])

        assert "## Preloaded Skill Docs" in system_prompt
        assert "### routes.md" in system_prompt
        assert "### views.md" in system_prompt
        assert "### page-schema-templates.md" in system_prompt
        assert "# Routes" in system_prompt
        assert "# Views" in system_prompt

        return AIMessage(
            content="Created a management page from preloaded route, view, and template docs."
        )

    mock_llm = MagicMock()
    mock_llm.bind_tools.return_value = mock_llm
    mock_llm.ainvoke = AsyncMock(side_effect=fake_ainvoke)

    full_context = {
        "project_id": "proj_1",
        "collections": [
            {
                "name": "proj_1_orders",
                "title": "Orders",
                "fields": [{"name": "order_no", "uiSchema": {"title": "Order No"}}],
            }
        ],
    }
    todo_list = {
        "items": [
            {
                "id": "todo-1",
                "content": "创建一个订单管理页，包含表格、筛选和新建按钮",
                "role": "data_page",
                "status": "pending",
            }
        ]
    }
    runtime_config = {
        "configurable": {"thread_id": "test-thread"},
        "metadata": {"token": "test-token"},
    }

    with (
        patch("src.graph.subgraphs.data_page_subgraph.ChatOpenAI", return_value=mock_llm),
        patch(
            "src.graph.tools.routing_tools.build_context_with_collections",
            AsyncMock(return_value=full_context),
        ),
        patch("src.graph.tools.routing_tools.load_todolist", return_value=todo_list),
    ):
        raw_response = await call_data_page_manager.ainvoke(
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
async def test_call_data_page_manager_runs_deterministic_verification_after_mutation():
    captured_model_inputs = []

    async def fake_ainvoke(messages, config=None):
        captured_model_inputs.append(messages)
        if len(captured_model_inputs) == 1:
            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_create_page",
                        "name": "createPage",
                        "args": {
                            "values": {
                                "type": "page",
                                "title": "订单管理页",
                            }
                        },
                    }
                ],
            )
        return AIMessage(content="已完成页面创建。")

    mock_llm = MagicMock()
    mock_llm.bind_tools.return_value = mock_llm
    mock_llm.ainvoke = AsyncMock(side_effect=fake_ainvoke)

    full_context = {
        "project_id": "proj_1",
        "collections": [
            {
                "name": "proj_1_orders",
                "title": "Orders",
                "fields": [{"name": "order_no", "uiSchema": {"title": "Order No"}}],
            }
        ],
    }
    todo_list = {
        "items": [
            {
                "id": "todo-1",
                "content": "创建订单管理页",
                "role": "data_page",
                "status": "pending",
            }
        ]
    }
    runtime_config = {
        "configurable": {"thread_id": "test-thread"},
        "metadata": {"token": "test-token"},
    }

    with (
        patch("src.graph.subgraphs.data_page_subgraph.ChatOpenAI", return_value=mock_llm),
        patch(
            "src.graph.tools.routing_tools.build_context_with_collections",
            AsyncMock(return_value=full_context),
        ),
        patch("src.graph.tools.routing_tools.load_todolist", return_value=todo_list),
        patch(
            "src.graph.services.page_service.PageService.create_route",
            AsyncMock(return_value={"id": 10, "type": "page", "title": "订单管理页", "schemaUid": "schema_10"}),
        ),
        patch(
            "src.graph.services.page_service.PageService.list_routes",
            AsyncMock(return_value=[{"id": 10, "type": "page", "title": "订单管理页", "schemaUid": "schema_10"}]),
        ),
        patch(
            "src.graph.services.page_service.PageService.get_ui_schema",
            AsyncMock(
                return_value={
                    "data": build_renderable_management_page_schema("schema_10"),
                }
            ),
        ),
    ):
        raw_response = await call_data_page_manager.ainvoke(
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
    assert {target["kind"] for target in response["results"][0]["verification"]["targets"]} == {"page"}


@pytest.mark.asyncio
async def test_call_data_page_manager_rewrites_result_text_when_verification_fails():
    todo_list = {
        "items": [
            {
                "id": "todo-1",
                "content": "创建订单管理页",
                "role": "data_page",
                "status": "pending",
            }
        ]
    }
    runtime_config = {
        "configurable": {"thread_id": "test-thread"},
        "metadata": {"token": "test-token"},
    }

    with (
        patch(
            "src.graph.tools.routing_tools.build_context_with_collections",
            AsyncMock(return_value={"project_id": "proj_1", "collections": [{"name": "orders", "fields": []}]}),
        ),
        patch("src.graph.tools.routing_tools.load_todolist", return_value=todo_list),
        patch(
            "src.graph.tools.routing_tools.invoke_data_page",
            AsyncMock(
                return_value={
                    "taskIds": ["todo-1"],
                    "success": False,
                    "result": "已创建页面入口。",
                    "error": "Deterministic verification partial after data page mutation",
                    "verification": {"performed": True, "status": "partial", "checks": [], "targets": []},
                }
            ),
        ),
    ):
        raw_response = await call_data_page_manager.ainvoke(
            {
                "todoIds": ["todo-1"],
                "context": {"project_id": "proj_1"},
            },
            config=runtime_config,
        )

    response = json.loads(raw_response)
    assert response["success"] is False
    assert response["results"][0]["success"] is False
    assert response["results"][0]["result"].startswith("Data page task did not complete successfully.")
    assert "verification=partial" in response["results"][0]["result"]
