import pytest

from src.graph.subgraphs.data_structure_subgraph import (
    build_deterministic_verification,
    build_verification_followup_message,
    build_verification_summary,
    build_data_structure_system_prompt,
    build_preloaded_skill_docs_section,
    infer_relevant_skill_docs,
)
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage


def test_infer_relevant_skill_docs_for_entities_fields_and_relations():
    docs = infer_relevant_skill_docs(
        [
            {
                "content": "设计订单和客户两个实体，定义金额和下单时间字段，并建立一对多关系",
            }
        ]
    )

    assert "collection-modeling.md" in docs
    assert "field-types.md" in docs
    assert "associations.md" in docs


def test_infer_relevant_skill_docs_for_special_collection_and_validation():
    docs = infer_relevant_skill_docs(
        [
            {
                "content": "需要一个树形分类集合，并要求编码唯一、名称必填",
            }
        ]
    )

    assert "collection-types.md" in docs
    assert "validation.md" in docs


def test_build_preloaded_skill_docs_section_includes_full_selected_docs():
    section = build_preloaded_skill_docs_section(
        [
            {
                "content": "设计订单和客户两个实体，定义金额和下单时间字段，并建立一对多关系",
            }
        ]
    )

    assert "## Preloaded Skill Docs" in section
    assert "### collection-modeling.md" in section
    assert "### field-types.md" in section
    assert "### associations.md" in section
    assert "# Collection Modeling" in section
    assert "# Associations" in section


def test_build_data_structure_system_prompt_appends_preloaded_docs():
    prompt = build_data_structure_system_prompt(
        {"project_id": "proj_1"},
        build_preloaded_skill_docs_section(
            [
                {
                    "content": "设计订单和客户两个实体，定义金额和下单时间字段，并建立一对多关系",
                }
            ]
        ),
    )

    assert "On-Demand Loading" in prompt
    assert "## Preloaded Skill Docs" in prompt
    assert "### collection-modeling.md" in prompt
    assert "### associations.md" in prompt
    assert "Before creating fields for a collection, call `listFields` first" in prompt


def test_build_verification_followup_message_after_mutation_tools():
    message = build_verification_followup_message(
        [
            HumanMessage(content="请创建订单表并添加状态字段"),
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_create_collection", "name": "create_collection", "args": {}},
                    {"id": "tc_create_field", "name": "createField", "args": {}},
                ],
            ),
            ToolMessage(content='{"success": true}', tool_call_id="tc_create_collection"),
            ToolMessage(content='{"success": true}', tool_call_id="tc_create_field"),
        ]
    )

    assert message is not None
    assert "listCollections" in message.content
    assert "listFields" in message.content


def test_build_verification_followup_message_skips_after_verification_tools():
    message = build_verification_followup_message(
        [
            HumanMessage(content="请创建订单表并校验"),
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_create_collection", "name": "create_collection", "args": {}},
                    {"id": "tc_list_fields", "name": "listFields", "args": {}},
                ],
            ),
            ToolMessage(content='{"success": true}', tool_call_id="tc_create_collection"),
            ToolMessage(content='{"data": []}', tool_call_id="tc_list_fields"),
        ]
    )

    assert message is None


def test_build_data_structure_verification_summary_collects_checks():
    summary = build_verification_summary(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_list_collections", "name": "listCollections", "args": {}},
                ],
            ),
            ToolMessage(content='[{"name": "proj_1_orders"}]', tool_call_id="tc_list_collections"),
        ]
    )

    assert summary["performed"] is True
    assert summary["status"] == "passed"
    assert summary["checks"][0]["tool"] == "listCollections"
    assert summary["checks"][0]["status"] == "passed"
    assert summary["targets"] == []


def test_build_data_structure_verification_summary_marks_partial_when_some_checks_fail():
    summary = build_verification_summary(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_list_collections", "name": "listCollections", "args": {}},
                    {"id": "tc_list_fields", "name": "listFields", "args": {}},
                ],
            ),
            ToolMessage(content='[{"name": "proj_1_orders"}]', tool_call_id="tc_list_collections"),
            ToolMessage(content='{"error": "collection not found"}', tool_call_id="tc_list_fields"),
        ]
    )

    assert summary["performed"] is True
    assert summary["status"] == "partial"


def test_build_data_structure_verification_summary_validates_created_field_against_list_fields():
    summary = build_verification_summary(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_create_field",
                        "name": "createField",
                        "args": {"collectionName": "proj_1_orders", "name": "status"},
                    }
                ],
            ),
            ToolMessage(content='{"name": "status"}', tool_call_id="tc_create_field"),
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_list_fields",
                        "name": "listFields",
                        "args": {"collectionName": "proj_1_orders"},
                    }
                ],
            ),
            ToolMessage(
                content='[{"name": "status"}, {"name": "order_no"}]',
                tool_call_id="tc_list_fields",
            ),
        ]
    )

    assert summary["status"] == "passed"
    assert summary["targets"][0]["kind"] == "field"
    assert summary["targets"][0]["fieldName"] == "status"
    assert summary["targets"][0]["status"] == "passed"
    assert summary["targets"][0]["observed"]["exists"] is True


def test_build_data_structure_verification_summary_validates_deleted_collection_absence():
    summary = build_verification_summary(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_delete_collection",
                        "name": "delete_collection",
                        "args": {"name": "proj_1_orders"},
                    }
                ],
            ),
            ToolMessage(content='{"success": true}', tool_call_id="tc_delete_collection"),
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_list_collections",
                        "name": "listCollections",
                        "args": {"projectId": "proj_1"},
                    }
                ],
            ),
            ToolMessage(content='[{"name": "proj_1_customers"}]', tool_call_id="tc_list_collections"),
        ]
    )

    assert summary["status"] == "passed"
    assert summary["targets"][0]["kind"] == "collection"
    assert summary["targets"][0]["action"] == "delete"
    assert summary["targets"][0]["status"] == "passed"
    assert summary["targets"][0]["observed"]["exists"] is False


def test_build_data_structure_verification_summary_fails_when_deleted_field_still_exists():
    summary = build_verification_summary(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_delete_field",
                        "name": "deleteField",
                        "args": {"collectionName": "proj_1_orders", "fieldName": "status"},
                    }
                ],
            ),
            ToolMessage(content='{"result": true}', tool_call_id="tc_delete_field"),
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_list_fields",
                        "name": "listFields",
                        "args": {"collectionName": "proj_1_orders"},
                    }
                ],
            ),
            ToolMessage(
                content='[{"name": "status"}, {"name": "order_no"}]',
                tool_call_id="tc_list_fields",
            ),
        ]
    )

    assert summary["status"] == "failed"
    assert summary["targets"][0]["kind"] == "field"
    assert summary["targets"][0]["action"] == "delete"
    assert summary["targets"][0]["status"] == "failed"
    assert summary["targets"][0]["observed"]["exists"] is True


def test_build_data_structure_verification_summary_marks_not_verified_without_matching_check():
    summary = build_verification_summary(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_update_field",
                        "name": "updateField",
                        "args": {"collectionName": "proj_1_orders", "fieldName": "status"},
                    }
                ],
            ),
            ToolMessage(content='{"result": true}', tool_call_id="tc_update_field"),
        ]
    )

    assert summary["status"] == "partial"
    assert summary["targets"][0]["action"] == "update"
    assert summary["targets"][0]["status"] == "not_verified"


@pytest.mark.asyncio
async def test_data_structure_deterministic_verification_uses_services():
    messages = [
        AIMessage(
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
        ),
        ToolMessage(content='{"name": "status"}', tool_call_id="tc_create_field"),
    ]

    from unittest.mock import AsyncMock, patch

    with patch(
        "src.graph.subgraphs.data_structure_subgraph.FieldService.fetch_fields",
        AsyncMock(return_value=[{"name": "status"}]),
    ) as mock_fetch_fields:
        verification = await build_deterministic_verification(
            messages,
            {"metadata": {"token": "test-token"}},
        )

    mock_fetch_fields.assert_awaited_once_with("proj_1_orders")
    assert verification["performed"] is True
    assert verification["status"] == "passed"
    assert verification["targets"][0]["fieldName"] == "status"


@pytest.mark.asyncio
async def test_data_structure_deterministic_verification_marks_failed_when_list_fields_errors():
    messages = [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "id": "tc_delete_field",
                    "name": "deleteField",
                    "args": {
                        "collectionName": "proj_1_orders",
                        "fieldName": "status",
                    },
                }
            ],
        ),
        ToolMessage(content='{"result": true}', tool_call_id="tc_delete_field"),
    ]

    from unittest.mock import AsyncMock, patch

    with patch(
        "src.graph.subgraphs.data_structure_subgraph.FieldService.fetch_fields",
        AsyncMock(side_effect=RuntimeError("collection not found")),
    ):
        verification = await build_deterministic_verification(
            messages,
            {"metadata": {"token": "test-token"}},
        )

    assert verification["performed"] is True
    assert verification["status"] == "failed"
    assert verification["checks"][0]["status"] == "failed"
    assert verification["targets"][0]["status"] == "failed"
    assert "collection not found" in verification["targets"][0]["errors"][0]


@pytest.mark.asyncio
async def test_data_structure_deterministic_verification_checks_relation_target_on_update():
    messages = [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "id": "tc_update_field",
                    "name": "updateField",
                    "args": {
                        "collectionName": "erp_system_employees",
                        "fieldName": "user",
                        "target": "erp_system_users",
                        "type": "belongsTo",
                    },
                }
            ],
        ),
        ToolMessage(
            content='{"result": {"ok": true}, "after": {"name": "user", "target": "users"}, "expectedChanges": {"target": "erp_system_users", "type": "belongsTo"}}',
            tool_call_id="tc_update_field",
        ),
    ]

    from unittest.mock import AsyncMock, patch

    with patch(
        "src.graph.subgraphs.data_structure_subgraph.FieldService.fetch_fields",
        AsyncMock(return_value=[{"name": "user", "type": "belongsTo", "target": "users"}]),
    ), patch(
        "src.graph.subgraphs.data_structure_subgraph.FieldService.get_field",
        AsyncMock(return_value={"name": "user", "type": "belongsTo", "target": "users"}),
    ):
        verification = await build_deterministic_verification(
            messages,
            {"metadata": {"token": "test-token"}},
        )

    assert verification["performed"] is True
    assert verification["status"] == "failed"
    assert verification["targets"][0]["status"] == "failed"
    assert verification["targets"][0]["reason"] == "getField_mismatch"
    assert verification["targets"][0]["observed"]["mismatches"]["target"] == {
        "expected": "erp_system_users",
        "actual": "users",
    }
