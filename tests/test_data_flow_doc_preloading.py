import pytest

from src.graph.subgraphs.data_flow_subgraph import (
    build_deterministic_verification,
    build_verification_followup_message,
    build_verification_summary,
    build_data_flow_system_prompt,
    build_preloaded_skill_docs_section,
    data_flow_node,
    infer_relevant_skill_docs,
)
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage


def test_infer_relevant_skill_docs_for_schedule_and_update():
    docs = infer_relevant_skill_docs(
        [
            {
                "content": "设计一个由时间触发器和更新节点两个节点组成的数据流程",
            }
        ]
    )

    assert "nodes/triggers.md" in docs
    assert "nodes/data-operations.md" in docs


def test_infer_relevant_skill_docs_for_condition_and_request():
    docs = infer_relevant_skill_docs(
        [
            {
                "content": "设计一个包含条件分支和HTTP请求通知的数据流程",
            }
        ]
    )

    assert "nodes/control-flow.md" in docs
    assert "nodes/communication.md" in docs


def test_infer_relevant_skill_docs_from_semantic_business_request():
    docs = infer_relevant_skill_docs(
        [
            {
                "content": "每天凌晨检查已完成订单，并把归档标记写回订单记录",
            }
        ]
    )

    assert "nodes/triggers.md" in docs
    assert "nodes/data-operations.md" in docs
    assert "best-practices.md" in docs


def test_infer_relevant_skill_docs_from_parent_and_previous_results():
    docs = infer_relevant_skill_docs(
        [{"content": "完善订单自动化流程"}],
        {
            "parentTaskInfo": {
                "content": "客户下单后需要调用物流接口，并在异常时走人工审核",
            },
            "previousResults": {
                "dataStructure": "订单表包含 status、logistics_no、archived_at 字段",
            },
        },
    )

    assert "nodes/triggers.md" in docs
    assert "nodes/communication.md" in docs
    assert "nodes/advanced.md" in docs
    assert "best-practices.md" in docs


def test_infer_relevant_skill_docs_falls_back_to_overview_when_semantics_are_ambiguous():
    docs = infer_relevant_skill_docs(
        [
            {
                "content": "我不确定该用什么节点，先列出这个工作流可用的节点类型",
            }
        ]
    )

    assert docs[0] == "nodes/overview.md"


def test_build_preloaded_skill_docs_section_includes_full_selected_docs():
    section = build_preloaded_skill_docs_section(
        [
            {
                "content": "设计一个由时间触发器和更新节点两个节点组成的数据流程",
            }
        ]
    )

    assert "## Preloaded Skill Docs" in section
    assert "### nodes/triggers.md" in section
    assert "### nodes/data-operations.md" in section
    assert "Schedule Event Trigger" in section
    assert "## 2. Update Node" in section


def test_build_data_flow_system_prompt_appends_preloaded_docs():
    prompt = build_data_flow_system_prompt(
        {"project_id": "proj_1"},
        build_preloaded_skill_docs_section(
            [
                {
                    "content": "设计一个由时间触发器和更新节点两个节点组成的数据流程",
                }
            ]
        ),
    )

    assert "On-Demand Loading" in prompt
    assert "## Preloaded Skill Docs" in prompt
    assert "### nodes/triggers.md" in prompt
    assert "### nodes/data-operations.md" in prompt


def test_build_data_flow_verification_followup_message_after_mutation_tools():
    message = build_verification_followup_message(
        [
            HumanMessage(content="创建一个工作流"),
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_create_flow", "name": "create_flow", "args": {}},
                    {"id": "tc_create_node", "name": "create_node", "args": {}},
                ],
            ),
            ToolMessage(content='{"flowId": 1}', tool_call_id="tc_create_flow"),
            ToolMessage(content='{"id": 2}', tool_call_id="tc_create_node"),
        ]
    )

    assert message is not None
    assert "get_flow" in message.content
    assert "list_flows" in message.content


def test_build_data_flow_verification_followup_message_skips_after_verification_tools():
    message = build_verification_followup_message(
        [
            HumanMessage(content="创建一个工作流并校验"),
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_create_flow", "name": "create_flow", "args": {}},
                    {"id": "tc_get_flow", "name": "get_flow", "args": {}},
                ],
            ),
            ToolMessage(content='{"flowId": 1}', tool_call_id="tc_create_flow"),
            ToolMessage(content='{"id": 1}', tool_call_id="tc_get_flow"),
        ]
    )

    assert message is None


def test_build_data_flow_verification_summary_collects_checks():
    summary = build_verification_summary(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_get_flow", "name": "get_flow", "args": {}},
                ],
            ),
            ToolMessage(content='{"id": 1, "nodes": []}', tool_call_id="tc_get_flow"),
        ]
    )

    assert summary["performed"] is True
    assert summary["status"] == "passed"
    assert summary["checks"][0]["tool"] == "get_flow"
    assert summary["checks"][0]["status"] == "passed"
    assert summary["targets"] == []


def test_build_data_flow_verification_summary_marks_failed_when_all_checks_fail():
    summary = build_verification_summary(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_get_flow", "name": "get_flow", "args": {}},
                ],
            ),
            ToolMessage(content='{"error": "workflow not found"}', tool_call_id="tc_get_flow"),
        ]
    )

    assert summary["performed"] is True
    assert summary["status"] == "failed"


def test_build_data_flow_verification_summary_validates_flow_trigger_and_nodes():
    summary = build_verification_summary(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_create_flow", "name": "create_flow", "args": {"projectId": "proj_1", "values": {"title": "订单归档"}}},
                    {"id": "tc_create_node", "name": "create_node", "args": {"flowId": 101, "values": {"type": "update"}}},
                ],
            ),
            ToolMessage(content='{"flowId": 101}', tool_call_id="tc_create_flow"),
            ToolMessage(content='{"id": 1001}', tool_call_id="tc_create_node"),
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_get_flow", "name": "get_flow", "args": {"flowId": 101}},
                ],
            ),
            ToolMessage(
                content='{"id": 101, "type": "schedule", "config": {"mode": 0, "startsOn": "2026-01-01T00:00:00.000Z", "repeat": null, "endsOn": null, "limit": null}, "nodes": [{"id": 1001, "type": "update", "title": "更新订单", "upstreamId": null}]}',
                tool_call_id="tc_get_flow",
            ),
        ]
    )

    assert summary["status"] == "passed"
    assert summary["targets"][0]["flowId"] == 101
    assert summary["targets"][0]["status"] == "passed"
    assert summary["targets"][0]["observed"]["nodeCount"] == 1


def test_build_data_flow_verification_summary_reports_missing_node_config():
    summary = build_verification_summary(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_update_node", "name": "update_node", "args": {"flowId": 202, "nodeId": 3001, "values": {"type": "condition"}}},
                ],
            ),
            ToolMessage(content='{"id": 3001}', tool_call_id="tc_update_node"),
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_get_flow", "name": "get_flow", "args": {"flowId": 202}},
                ],
            ),
            ToolMessage(
                content='{"id": 202, "type": "schedule", "config": {"mode": 0, "startsOn": "2026-01-01T00:00:00.000Z", "repeat": null, "endsOn": null, "limit": null}, "nodes": [{"id": 3001, "type": "condition", "title": "条件判断", "upstreamId": null, "config": {"rejectOnFalse": false}}]}',
                tool_call_id="tc_get_flow",
            ),
        ]
    )

    assert summary["status"] == "failed"
    assert summary["targets"][0]["status"] == "failed"
    assert any("YES branch" in error for error in summary["targets"][0]["errors"])
    assert any("NO branch" in error for error in summary["targets"][0]["errors"])


def test_build_data_flow_verification_summary_reports_incomplete_schedule_trigger():
    summary = build_verification_summary(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_create_flow", "name": "create_flow", "args": {"projectId": "proj_1", "values": {"title": "定时任务"}}},
                ],
            ),
            ToolMessage(content='{"flowId": 303}', tool_call_id="tc_create_flow"),
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc_get_flow", "name": "get_flow", "args": {"flowId": 303}},
                ],
            ),
            ToolMessage(
                content='{"id": 303, "type": "schedule", "config": {"mode": 0}, "nodes": [{"id": 4001, "type": "update", "title": "更新", "upstreamId": null}]}',
                tool_call_id="tc_get_flow",
            ),
        ]
    )

    assert summary["status"] == "failed"
    assert any("schedule trigger missing repeat" in error for error in summary["targets"][0]["errors"])


@pytest.mark.asyncio
async def test_data_flow_deterministic_verification_uses_get_flow_service():
    messages = [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "id": "tc_create_flow",
                    "name": "create_flow",
                    "args": {
                        "projectId": "proj_1",
                        "values": {"title": "订单归档流程", "type": "schedule"},
                    },
                }
            ],
        ),
        ToolMessage(content='{"flowId": 101}', tool_call_id="tc_create_flow"),
    ]

    from unittest.mock import AsyncMock, patch

    with patch(
        "src.graph.subgraphs.data_flow_subgraph.FlowService.get_flow",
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
    ) as mock_get_flow:
        verification = await build_deterministic_verification(
            messages,
            {"metadata": {"token": "test-token"}},
        )

    mock_get_flow.assert_awaited_once_with(101)
    assert verification["performed"] is True
    assert verification["status"] == "passed"
    assert verification["targets"][0]["flowId"] == 101


@pytest.mark.asyncio
async def test_data_flow_deterministic_verification_marks_failed_when_get_flow_errors():
    messages = [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "id": "tc_create_flow",
                    "name": "create_flow",
                    "args": {
                        "projectId": "proj_1",
                        "values": {"title": "订单归档流程", "type": "schedule"},
                    },
                }
            ],
        ),
        ToolMessage(content='{"flowId": 101}', tool_call_id="tc_create_flow"),
    ]

    from unittest.mock import AsyncMock, patch

    with patch(
        "src.graph.subgraphs.data_flow_subgraph.FlowService.get_flow",
        AsyncMock(side_effect=RuntimeError("workflow not found")),
    ):
        verification = await build_deterministic_verification(
            messages,
            {"metadata": {"token": "test-token"}},
        )

    assert verification["performed"] is True
    assert verification["status"] == "failed"
    assert verification["checks"][0]["status"] == "failed"
    assert verification["targets"][0]["status"] == "failed"
    assert "workflow not found" in verification["targets"][0]["errors"][0]


@pytest.mark.asyncio
async def test_data_flow_node_does_not_append_llm_verification_followup_after_tool_results():
    captured_messages = []

    async def fake_ainvoke(messages, config=None):
        captured_messages.extend(messages)
        assert not any(
            isinstance(message, HumanMessage) and "你刚完成了数据流程变更" in str(message.content)
            for message in messages
        )
        return AIMessage(content="流程已处理完成。")

    from unittest.mock import AsyncMock, MagicMock, patch

    mock_llm = MagicMock()
    mock_llm.bind_tools.return_value = mock_llm
    mock_llm.ainvoke = AsyncMock(side_effect=fake_ainvoke)

    state = {
        "input": {
            "currentTodos": [{"id": "todo-1", "content": "创建定时流程", "role": "data_flow", "status": "pending"}],
            "context": {"project_id": "proj_1", "collections": []},
            "additionalContext": {},
        },
        "messages": [
            AIMessage(
                content="",
                tool_calls=[{"id": "tc_create_flow", "name": "create_flow", "args": {"projectId": "proj_1", "values": {"title": "测试流程"}}}],
            ),
            ToolMessage(content='{"flowId": 101}', tool_call_id="tc_create_flow"),
        ],
        "tool_results": [],
        "preloaded_skill_docs": "",
        "output": {"taskIds": [], "success": False, "result": "", "error": "", "verification": {}},
    }

    with patch("src.graph.subgraphs.data_flow_subgraph.get_model", return_value=mock_llm):
        result = await data_flow_node(state)

    assert result["output"]["success"] is True
    assert result["output"]["result"] == "流程已处理完成。"
