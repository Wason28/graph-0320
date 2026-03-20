import json
import pytest

from src.graph.subgraphs.data_page_subgraph import (
    build_deterministic_verification,
    build_verification_followup_message,
    build_verification_summary,
    build_data_page_system_prompt,
    build_preloaded_skill_docs_section,
    infer_relevant_skill_docs,
    invoke_data_page,
    prepare_input,
)
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage


def build_renderable_management_page_schema(schema_uid: str = "schema_10", collection: str = "orders") -> dict:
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


def test_infer_relevant_skill_docs_for_management_page_request():
    docs = infer_relevant_skill_docs(
        [
            {
                "content": "创建一个订单管理页，包含表格、筛选和新建按钮",
            }
        ]
    )

    assert "routes.md" in docs
    assert "views.md" in docs
    assert "page-schema-templates.md" in docs


def test_infer_relevant_skill_docs_for_existing_page_refinement():
    docs = infer_relevant_skill_docs(
        [
            {
                "content": "修改现有订单页面的字段显隐和动作区布局",
            }
        ]
    )

    assert "ui-schema.md" in docs
    assert "blocks.md" in docs


def test_build_preloaded_skill_docs_section_includes_full_selected_docs():
    section = build_preloaded_skill_docs_section(
        [
            {
                "content": "创建一个订单管理页，包含表格、筛选和新建按钮",
            }
        ]
    )

    assert "## Preloaded Skill Docs" in section
    assert "### routes.md" in section
    assert "### views.md" in section
    assert "### page-schema-templates.md" in section
    assert "# Routes" in section
    assert "# Views" in section


def test_build_data_page_system_prompt_appends_preloaded_docs():
    prompt = build_data_page_system_prompt(
        {"project_id": "proj_1"},
        build_preloaded_skill_docs_section(
            [
                {
                    "content": "创建一个订单管理页，包含表格、筛选和新建按钮",
                }
            ]
        ),
    )

    assert "On-Demand Loading" in prompt
    assert "## Preloaded Skill Docs" in prompt
    assert "### routes.md" in prompt
    assert "### page-schema-templates.md" in prompt
    assert '"完整可用页面" means a route plus a usable business-facing page structure' in prompt
    assert "Do not create a placeholder intro page and present it as a complete management page" in prompt
    assert "Only use page schema names observed in the local `nocobase-main` code/docs" in prompt
    assert "prefer `createPage` with `officialTemplate`" in prompt


def test_build_data_page_verification_followup_message_after_mutation_tools():
    message = build_verification_followup_message(
        [
            HumanMessage(content="创建订单管理页"),
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_create_page", "name": "createPage", "args": {}},
                    {"id": "tc_update_schema", "name": "updateUiSchema", "args": {}},
                ],
            ),
            ToolMessage(content='{"id": 1}', tool_call_id="tc_create_page"),
            ToolMessage(content='{"success": true}', tool_call_id="tc_update_schema"),
        ]
    )

    assert message is not None
    assert "getPage" in message.content
    assert "getUiSchema" in message.content
    assert "include_async_node=true" in message.content


def test_build_data_page_verification_followup_message_requires_get_ui_schema_after_schema_update():
    message = build_verification_followup_message(
        [
            HumanMessage(content="修改订单页面布局"),
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_update_schema", "name": "updateUiSchema", "args": {}},
                ],
            ),
            ToolMessage(content='{"success": true}', tool_call_id="tc_update_schema"),
        ]
    )

    assert message is not None
    assert "你还需要调用 `getUiSchema`" in message.content
    assert "不要反复重试" in message.content


def test_build_data_page_verification_followup_message_skips_after_verification_tools():
    message = build_verification_followup_message(
        [
            HumanMessage(content="创建订单管理页并校验"),
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_create_page", "name": "createPage", "args": {}},
                    {"id": "tc_get_page", "name": "getPage", "args": {}},
                ],
            ),
            ToolMessage(content='{"id": 1}', tool_call_id="tc_create_page"),
            ToolMessage(content='{"id": 1}', tool_call_id="tc_get_page"),
        ]
    )

    assert message is None


def test_build_data_page_verification_summary_collects_checks():
    summary = build_verification_summary(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_get_page", "name": "getPage", "args": {}},
                ],
            ),
            ToolMessage(content='{"id": 1, "schemaUid": "abc"}', tool_call_id="tc_get_page"),
        ]
    )

    assert summary["performed"] is True
    assert summary["status"] == "passed"
    assert summary["checks"][0]["tool"] == "getPage"
    assert summary["checks"][0]["status"] == "passed"
    assert summary["targets"] == []


def test_build_data_page_verification_summary_marks_partial_when_one_check_fails():
    summary = build_verification_summary(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_get_page", "name": "getPage", "args": {}},
                    {"id": "tc_get_schema", "name": "getUiSchema", "args": {}},
                ],
            ),
            ToolMessage(content='{"id": 1, "schemaUid": "abc"}', tool_call_id="tc_get_page"),
            ToolMessage(content='{"error": "schema not found"}', tool_call_id="tc_get_schema"),
        ]
    )

    assert summary["performed"] is True
    assert summary["status"] == "partial"


def test_build_data_page_verification_summary_validates_page_and_schema_targets():
    summary = build_verification_summary(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_create_page", "name": "createPage", "args": {"values": {"title": "订单页"}}},
                ],
            ),
            ToolMessage(content='{"id": 10, "type": "page", "title": "订单页", "schemaUid": "schema_10"}', tool_call_id="tc_create_page"),
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_get_page", "name": "getPage", "args": {"route_id": 10}},
                    {"id": "tc_get_schema", "name": "getUiSchema", "args": {"schema_uid": "schema_10"}},
                ],
            ),
            ToolMessage(content='{"id": 10, "type": "page", "title": "订单页", "schemaUid": "schema_10"}', tool_call_id="tc_get_page"),
            ToolMessage(
                content=json.dumps(build_renderable_management_page_schema("schema_10"), ensure_ascii=False),
                tool_call_id="tc_get_schema",
            ),
        ]
    )

    assert summary["status"] == "passed"
    assert len(summary["targets"]) == 1
    assert {target["kind"] for target in summary["targets"]} == {"page"}


def test_build_data_page_verification_summary_reports_missing_schema_uid():
    summary = build_verification_summary(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_update_page", "name": "updatePage", "args": {"route_id": 20, "values": {"title": "订单页"}}},
                ],
            ),
            ToolMessage(content='{"id": 20, "type": "page", "title": "订单页"}', tool_call_id="tc_update_page"),
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_get_page", "name": "getPage", "args": {"route_id": 20}},
                ],
            ),
            ToolMessage(content='{"id": 20, "type": "page", "title": "订单页"}', tool_call_id="tc_get_page"),
        ]
    )

    assert summary["status"] == "failed"
    assert summary["targets"][0]["kind"] == "page"
    assert any("schemaUid" in error for error in summary["targets"][0]["errors"])


def test_build_data_page_verification_summary_marks_schema_target_not_verified_without_get_ui_schema():
    summary = build_verification_summary(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_update_schema", "name": "updateUiSchema", "args": {"schema_uid": "schema_30", "schema": {}}},
                ],
            ),
            ToolMessage(content='{"success": true}', tool_call_id="tc_update_schema"),
        ]
    )

    assert summary["status"] == "partial"
    assert summary["targets"][0]["kind"] == "ui_schema"
    assert summary["targets"][0]["status"] == "not_verified"


@pytest.mark.asyncio
async def test_data_page_deterministic_verification_uses_page_services():
    messages = [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "id": "tc_create_page",
                    "name": "createPage",
                    "args": {"values": {"type": "page", "title": "订单管理页"}},
                }
            ],
        ),
        ToolMessage(
            content='{"id": 10, "type": "page", "title": "订单管理页", "schemaUid": "schema_10"}',
            tool_call_id="tc_create_page",
        ),
    ]

    from unittest.mock import AsyncMock, patch

    with patch(
        "src.graph.subgraphs.data_page_subgraph.PageService.list_routes",
        AsyncMock(return_value=[{"id": 10, "type": "page", "title": "订单管理页", "schemaUid": "schema_10"}]),
    ) as mock_list_routes:
        with patch(
            "src.graph.subgraphs.data_page_subgraph.PageService.get_ui_schema",
            AsyncMock(
                return_value={
                    "data": build_renderable_management_page_schema("schema_10"),
                }
            ),
        ) as mock_get_ui_schema:
            verification = await build_deterministic_verification(
                messages,
                {"metadata": {"token": "test-token"}},
            )

    mock_list_routes.assert_awaited_once()
    mock_get_ui_schema.assert_awaited_once_with("schema_10", include_async_node=True)
    assert verification["performed"] is True
    assert verification["status"] == "passed"
    assert {target["kind"] for target in verification["targets"]} == {"page"}


@pytest.mark.asyncio
async def test_data_page_deterministic_verification_for_create_page_requires_schema_lookup():
    messages = [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "id": "tc_create_page",
                    "name": "createPage",
                    "args": {"values": {"type": "page", "title": "订单管理页"}},
                }
            ],
        ),
        ToolMessage(
            content='{"id": 10, "type": "page", "title": "订单管理页", "schemaUid": "schema_10"}',
            tool_call_id="tc_create_page",
        ),
    ]

    from unittest.mock import AsyncMock, patch

    with patch(
        "src.graph.subgraphs.data_page_subgraph.PageService.list_routes",
        AsyncMock(return_value=[{"id": 10, "type": "page", "title": "订单管理页", "schemaUid": "schema_10"}]),
    ) as mock_list_routes, patch(
        "src.graph.subgraphs.data_page_subgraph.PageService.get_ui_schema",
        AsyncMock(
            return_value={
                "data": build_renderable_management_page_schema("schema_10"),
            }
        ),
    ) as mock_get_schema:
        verification = await build_deterministic_verification(
            messages,
            {"metadata": {"token": "test-token"}},
        )

    mock_list_routes.assert_awaited_once()
    mock_get_schema.assert_awaited_once_with("schema_10", include_async_node=True)
    assert verification["performed"] is True
    assert verification["status"] == "passed"
    assert {target["kind"] for target in verification["targets"]} == {"page"}


@pytest.mark.asyncio
async def test_data_page_deterministic_verification_uses_accessible_route_list_when_get_page_is_restricted():
    messages = [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "id": "tc_create_page",
                    "name": "createPage",
                    "args": {"values": {"type": "page", "title": "出库管理"}},
                }
            ],
        ),
        ToolMessage(
            content='{"id": 20, "type": "page", "title": "出库管理", "schemaUid": "schema_20"}',
            tool_call_id="tc_create_page",
        ),
    ]

    from unittest.mock import AsyncMock, patch

    with patch(
        "src.graph.subgraphs.data_page_subgraph.PageService.list_routes",
        AsyncMock(return_value=[{"id": 20, "type": "page", "title": "出库管理", "schemaUid": "schema_20"}]),
    ) as mock_list_routes, patch(
        "src.graph.subgraphs.data_page_subgraph.PageService.get_ui_schema",
        AsyncMock(
            return_value={
                "data": build_renderable_management_page_schema("schema_20"),
            }
        ),
    ):
        verification = await build_deterministic_verification(
            messages,
            {"metadata": {"token": "test-token"}},
        )

    mock_list_routes.assert_awaited_once()
    assert verification["status"] == "passed"
    assert verification["checks"][0]["tool"] == "listPages"
    assert verification["checks"][1]["tool"] == "getPage"
    assert verification["checks"][2]["tool"] == "getUiSchema"


@pytest.mark.asyncio
async def test_data_page_deterministic_verification_rejects_markdown_only_management_page():
    messages = [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "id": "tc_create_page",
                    "name": "createPage",
                    "args": {"values": {"type": "page", "title": "订单管理页", "pageSchema": {"properties": {}}}},
                }
            ],
        ),
        ToolMessage(
            content='{"id": 30, "type": "page", "title": "订单管理页", "schemaUid": "schema_30"}',
            tool_call_id="tc_create_page",
        ),
    ]

    from unittest.mock import AsyncMock, patch

    with patch(
        "src.graph.subgraphs.data_page_subgraph.PageService.list_routes",
        AsyncMock(return_value=[{"id": 30, "type": "page", "title": "订单管理页", "schemaUid": "schema_30"}]),
    ), patch(
        "src.graph.subgraphs.data_page_subgraph.PageService.get_ui_schema",
        AsyncMock(
            return_value={
                "data": {
                    "x-uid": "schema_30",
                    "x-component": "Page",
                    "properties": {
                        "tab_1": {
                            "x-uid": "tab_1",
                            "x-component": "Grid",
                            "properties": {
                                "intro": {
                                    "x-uid": "intro_1",
                                    "x-component": "Markdown.Void",
                                }
                            },
                        }
                    },
                }
            }
        ),
    ):
        verification = await build_deterministic_verification(
            messages,
            {"metadata": {"token": "test-token"}},
        )

    assert verification["status"] == "failed"
    assert "page schema has no business data components" in verification["targets"][0]["errors"]


@pytest.mark.asyncio
async def test_data_page_deterministic_verification_rejects_unsupported_block_component():
    messages = [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "id": "tc_create_page",
                    "name": "createPage",
                    "args": {"values": {"type": "page", "title": "商品管理页", "pageSchema": {"properties": {}}}},
                }
            ],
        ),
        ToolMessage(
            content='{"id": 31, "type": "page", "title": "商品管理页", "schemaUid": "schema_31"}',
            tool_call_id="tc_create_page",
        ),
    ]

    from unittest.mock import AsyncMock, patch

    with patch(
        "src.graph.subgraphs.data_page_subgraph.PageService.list_routes",
        AsyncMock(return_value=[{"id": 31, "type": "page", "title": "商品管理页", "schemaUid": "schema_31"}]),
    ), patch(
        "src.graph.subgraphs.data_page_subgraph.PageService.get_ui_schema",
        AsyncMock(
            return_value={
                "data": {
                    "x-uid": "schema_31",
                    "x-component": "Page",
                    "properties": {
                        "tab_1": {
                            "x-uid": "tab_1",
                            "x-component": "Grid",
                            "properties": {
                                "products_table": {
                                    "x-uid": "block_31",
                                    "x-component": "CollectionTable",
                                }
                            },
                        }
                    },
                }
            }
        ),
    ):
        verification = await build_deterministic_verification(
            messages,
            {"metadata": {"token": "test-token"}},
        )

    assert verification["status"] == "failed"
    assert "unsupported x-component `CollectionTable`" in verification["targets"][0]["errors"]


@pytest.mark.asyncio
async def test_data_page_deterministic_verification_rejects_provider_used_as_component():
    messages = [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "id": "tc_create_page",
                    "name": "createPage",
                    "args": {"values": {"type": "page", "title": "订单管理页", "pageSchema": {"properties": {}}}},
                }
            ],
        ),
        ToolMessage(
            content='{"id": 32, "type": "page", "title": "订单管理页", "schemaUid": "schema_32"}',
            tool_call_id="tc_create_page",
        ),
    ]

    from unittest.mock import AsyncMock, patch

    with patch(
        "src.graph.subgraphs.data_page_subgraph.PageService.list_routes",
        AsyncMock(return_value=[{"id": 32, "type": "page", "title": "订单管理页", "schemaUid": "schema_32"}]),
    ), patch(
        "src.graph.subgraphs.data_page_subgraph.PageService.get_ui_schema",
        AsyncMock(
            return_value={
                "data": {
                    "x-uid": "schema_32",
                    "x-component": "Page",
                    "properties": {
                        "tab_1": {
                            "x-uid": "tab_1",
                            "x-component": "Grid",
                            "properties": {
                                "orders_table": {
                                    "x-uid": "block_32",
                                    "x-component": "DataBlockProvider",
                                    "x-decorator": "CardItem",
                                    "properties": {
                                        "table": {
                                            "x-uid": "table_32",
                                            "x-component": "TableV2",
                                        }
                                    },
                                }
                            },
                        }
                    },
                }
            }
        ),
    ):
        verification = await build_deterministic_verification(
            messages,
            {"metadata": {"token": "test-token"}},
        )

    assert verification["status"] == "failed"
    assert "`DataBlockProvider` must be used as x-decorator, not x-component" in verification["targets"][0]["errors"]


@pytest.mark.asyncio
async def test_invoke_data_page_marks_result_unsuccessful_when_verification_is_partial():
    from unittest.mock import AsyncMock, patch

    graph_result = {
        "messages": [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_create_page",
                        "name": "createPage",
                        "args": {"values": {"type": "page", "title": "页面设计说明"}},
                    }
                ],
            ),
            ToolMessage(
                content='{"id": 10, "type": "page", "title": "页面设计说明", "schemaUid": "schema_10"}',
                tool_call_id="tc_create_page",
            ),
        ],
        "output": {
            "taskIds": ["todo-1"],
            "success": True,
            "result": "已创建页面。",
            "error": None,
        },
    }
    verification = {
        "performed": True,
        "status": "partial",
        "checks": [],
        "targets": [{"kind": "ui_schema", "schemaUid": "schema_10", "status": "failed", "errors": ["schema error"]}],
    }

    with patch(
        "src.graph.subgraphs.data_page_subgraph.graph.ainvoke",
        AsyncMock(return_value=graph_result),
    ), patch(
        "src.graph.subgraphs.data_page_subgraph.build_deterministic_verification",
        AsyncMock(return_value=verification),
    ):
        result = await invoke_data_page(
            [{"id": "todo-1", "content": "创建页面设计说明页", "role": "data_page", "status": "pending"}],
            {"project_id": "proj_1", "collections": [{"name": "orders", "fields": []}]},
            {},
            runtime_config={"metadata": {"token": "test-token"}},
        )

    assert result["success"] is False
    assert result["verification"]["status"] == "partial"
    assert "Deterministic verification partial" in result["error"]


@pytest.mark.asyncio
async def test_data_page_prepare_input_accepts_string_parent_task_info():
    result = await prepare_input(
        {
            "input": {
                "currentTodos": [
                    {
                        "id": "todo-1",
                        "content": "设计订单管理页面",
                        "role": "data_page",
                        "status": "pending",
                    }
                ],
                "context": {"project_id": "proj_1", "collections": []},
                "additionalContext": {
                    "parentTaskInfo": "先完成订单模块页面规划",
                    "previousResults": {"dataFlow": "已设计订单审批流程"},
                },
            },
            "messages": [],
            "tool_results": [],
            "preloaded_skill_docs": "",
            "output": {"taskIds": [], "success": False, "result": "", "error": "", "verification": {}},
        }
    )

    prompt = result["messages"][0].content
    assert "父任务：先完成订单模块页面规划" in prompt
    assert "数据流程设计结果：已设计订单审批流程" in prompt
