from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from src.graph.nodes.coordinator import coordinator_node


@pytest.mark.asyncio
async def test_coordinator_auto_routes_data_flow_requests_to_manager():
    state = {
        "messages": [HumanMessage(content="请帮我设计一个订单完成后自动扣减库存的工作流")],
        "context": {"project_id": "proj_1"},
    }
    runtime_config = {
        "configurable": {"thread_id": "thread-1"},
        "metadata": {"project_id": "proj_1"},
    }
    fake_todo = {"id": "todo-1", "content": state["messages"][0].content, "role": "data_flow"}

    with (
        patch("src.graph.nodes.coordinator.add_todo_items", return_value=[fake_todo]) as mock_add_todo_items,
        patch("src.graph.nodes.coordinator.ChatOpenAI") as mock_chat_openai,
    ):
        result = await coordinator_node(state, runtime_config)

    mock_chat_openai.assert_not_called()
    mock_add_todo_items.assert_called_once_with(
        "thread-1",
        [{"content": state["messages"][0].content, "role": "data_flow"}],
    )

    assert result["currentNode"] == "coordinator_node"
    assert len(result["messages"]) == 1

    message = result["messages"][0]
    assert isinstance(message, AIMessage)
    assert message.content == ""
    assert len(message.tool_calls) == 1

    tool_call = message.tool_calls[0]
    assert tool_call["name"] == "call_data_flow_manager"
    assert tool_call["args"] == {
        "todoIds": ["todo-1"],
        "context": {"project_id": "proj_1"},
    }
    assert isinstance(tool_call["id"], str)
    assert tool_call["id"].startswith("autogen_tc_")


@pytest.mark.asyncio
async def test_coordinator_auto_routes_product_design_requests_to_manager():
    state = {
        "messages": [HumanMessage(content="请先做这个系统的产品设计和需求分析，拆出核心模块")],
        "context": {"project_id": "proj_1"},
    }
    runtime_config = {
        "configurable": {"thread_id": "thread-1"},
        "metadata": {"project_id": "proj_1"},
    }
    fake_todo = {"id": "todo-pd-1", "content": state["messages"][0].content, "role": "product_design"}

    with (
        patch("src.graph.nodes.coordinator.add_todo_items", return_value=[fake_todo]) as mock_add_todo_items,
        patch("src.graph.nodes.coordinator.ChatOpenAI") as mock_chat_openai,
    ):
        result = await coordinator_node(state, runtime_config)

    mock_chat_openai.assert_not_called()
    mock_add_todo_items.assert_called_once_with(
        "thread-1",
        [{"content": state["messages"][0].content, "role": "product_design"}],
    )

    tool_call = result["messages"][0].tool_calls[0]
    assert tool_call["name"] == "call_product_design_manager"
    assert tool_call["args"] == {
        "todoIds": ["todo-pd-1"],
        "context": {"project_id": "proj_1"},
    }


@pytest.mark.asyncio
async def test_coordinator_does_not_auto_route_vague_data_flow_requests():
    state = {
        "messages": [HumanMessage(content="重新创建一个流程")],
        "context": {"project_id": "proj_1"},
    }
    runtime_config = {
        "configurable": {"thread_id": "thread-1"},
        "metadata": {"project_id": "proj_1"},
    }

    mock_instance = MagicMock()
    mock_instance.bind_tools.return_value = mock_instance
    mock_instance.ainvoke = AsyncMock(return_value=AIMessage(content="请补充这条流程要监听什么以及执行什么动作。"))

    with (
        patch("src.graph.nodes.coordinator.add_todo_items") as mock_add_todo_items,
        patch("src.graph.nodes.coordinator.ChatOpenAI", return_value=mock_instance) as mock_chat_openai,
    ):
        result = await coordinator_node(state, runtime_config)

    mock_add_todo_items.assert_not_called()
    mock_chat_openai.assert_called_once()
    assert result["currentNode"] == "coordinator_node"
    assert result["messages"][0].content == "请补充这条流程要监听什么以及执行什么动作。"


@pytest.mark.asyncio
async def test_coordinator_keeps_project_list_requests_in_parent_graph():
    state = {
        "messages": [HumanMessage(content="项目列表")],
        "context": {"project_id": "proj_1"},
    }
    runtime_config = {
        "configurable": {"thread_id": "thread-1"},
        "metadata": {"project_id": "proj_1"},
    }

    mock_instance = MagicMock()
    mock_instance.bind_tools.return_value = mock_instance
    mock_instance.ainvoke = AsyncMock(
        return_value=AIMessage(
            content="",
            tool_calls=[{"id": "tc_list_projects", "name": "list_projects", "args": {}}],
        )
    )

    with (
        patch("src.graph.nodes.coordinator.add_todo_items") as mock_add_todo_items,
        patch("src.graph.nodes.coordinator.ChatOpenAI", return_value=mock_instance) as mock_chat_openai,
    ):
        result = await coordinator_node(state, runtime_config)

    mock_add_todo_items.assert_not_called()
    mock_chat_openai.assert_called_once()
    assert result["currentNode"] == "coordinator_node"
    assert result["messages"][0].tool_calls[0]["name"] == "list_projects"


@pytest.mark.asyncio
async def test_coordinator_does_not_auto_route_vague_data_page_requests():
    state = {
        "messages": [HumanMessage(content="设计页面")],
        "context": {"project_id": "proj_1"},
    }
    runtime_config = {
        "configurable": {"thread_id": "thread-1"},
        "metadata": {"project_id": "proj_1"},
    }

    mock_instance = MagicMock()
    mock_instance.bind_tools.return_value = mock_instance
    mock_instance.ainvoke = AsyncMock(return_value=AIMessage(content="请先说明要设计哪个页面，以及列表/表单/详情等目标。"))

    with (
        patch("src.graph.nodes.coordinator.add_todo_items") as mock_add_todo_items,
        patch("src.graph.nodes.coordinator.ChatOpenAI", return_value=mock_instance) as mock_chat_openai,
    ):
        result = await coordinator_node(state, runtime_config)

    mock_add_todo_items.assert_not_called()
    mock_chat_openai.assert_called_once()
    assert result["currentNode"] == "coordinator_node"
    assert result["messages"][0].content == "请先说明要设计哪个页面，以及列表/表单/详情等目标。"


@pytest.mark.asyncio
async def test_coordinator_does_not_misread_numeric_option_as_project_selection_when_prompt_is_not_project_choice():
    state = {
        "messages": [
            HumanMessage(content="设计页面"),
            AIMessage(content="我推荐你选 `1`。\n1. 整理菜单/页面清单\n2. 细化首批核心页面结构"),
            HumanMessage(content="1"),
        ],
        "context": {"project_id": "wms_system_v2"},
        "projectSelectionPending": True,
        "pendingProjectSuggestions": [
            {"project_id": "crm_system", "name": "crm_system", "title": "CRM系统"},
            {"project_id": "erp_system", "name": "erp_system", "title": "ERP系统"},
        ],
        "pendingProjectSelectionSource": "可以从这些新项目方向里选一个：\n- `crm_system` - CRM系统\n- `erp_system` - ERP系统",
    }
    runtime_config = {
        "configurable": {"thread_id": "thread-1"},
        "metadata": {"project_id": "wms_system_v2"},
    }

    mock_instance = MagicMock()
    mock_instance.bind_tools.return_value = mock_instance
    mock_instance.ainvoke = AsyncMock(return_value=AIMessage(content="已按页面方案的第 1 项继续整理页面清单。"))

    with (
        patch("src.graph.nodes.coordinator.add_todo_items") as mock_add_todo_items,
        patch("src.graph.nodes.coordinator.ChatOpenAI", return_value=mock_instance) as mock_chat_openai,
    ):
        result = await coordinator_node(state, runtime_config)

    mock_add_todo_items.assert_not_called()
    mock_chat_openai.assert_called_once()
    assert result["currentNode"] == "coordinator_node"
    assert result["messages"][0].content == "已按页面方案的第 1 项继续整理页面清单。"


@pytest.mark.asyncio
async def test_coordinator_still_auto_routes_explicit_current_project_data_flow_requests():
    state = {
        "messages": [HumanMessage(content="在当前项目创建数据流程：订单完成后自动扣减库存")],
        "context": {"project_id": "proj_1"},
    }
    runtime_config = {
        "configurable": {"thread_id": "thread-1"},
        "metadata": {"project_id": "proj_1"},
    }
    fake_todo = {"id": "todo-1", "content": state["messages"][0].content, "role": "data_flow"}

    with (
        patch("src.graph.nodes.coordinator.add_todo_items", return_value=[fake_todo]) as mock_add_todo_items,
        patch("src.graph.nodes.coordinator.ChatOpenAI") as mock_chat_openai,
    ):
        result = await coordinator_node(state, runtime_config)

    mock_chat_openai.assert_not_called()
    mock_add_todo_items.assert_called_once_with(
        "thread-1",
        [{"content": state["messages"][0].content, "role": "data_flow"}],
    )
    assert result["messages"][0].tool_calls[0]["name"] == "call_data_flow_manager"


@pytest.mark.asyncio
async def test_coordinator_auto_routes_short_enable_follow_up_after_data_flow_manager_context():
    state = {
        "messages": [
            HumanMessage(content="帮我创建一个订单归档流程"),
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc_data_flow_1",
                        "name": "call_data_flow_manager",
                        "args": {
                            "todoIds": ["todo-previous"],
                            "context": {"project_id": "proj_1"},
                        },
                    }
                ],
            ),
            ToolMessage(
                content='{"success": true, "results": [{"result": "已创建流程 101，当前状态 disabled"}]}',
                tool_call_id="tc_data_flow_1",
            ),
            HumanMessage(content="启用"),
        ],
        "context": {"project_id": "proj_1"},
    }
    runtime_config = {
        "configurable": {"thread_id": "thread-1"},
        "metadata": {"project_id": "proj_1"},
    }
    fake_todo = {"id": "todo-enable-1", "content": "启用", "role": "data_flow"}

    with (
        patch("src.graph.nodes.coordinator.add_todo_items", return_value=[fake_todo]) as mock_add_todo_items,
        patch("src.graph.nodes.coordinator.ChatOpenAI") as mock_chat_openai,
    ):
        result = await coordinator_node(state, runtime_config)

    mock_chat_openai.assert_not_called()
    mock_add_todo_items.assert_called_once_with(
        "thread-1",
        [{"content": "启用", "role": "data_flow"}],
    )
    assert result["messages"][0].tool_calls[0]["name"] == "call_data_flow_manager"
    assert result["messages"][0].tool_calls[0]["args"] == {
        "todoIds": ["todo-enable-1"],
        "context": {"project_id": "proj_1"},
    }


@pytest.mark.asyncio
async def test_coordinator_auto_routes_short_disable_follow_up_after_flow_id_history():
    state = {
        "messages": [
            HumanMessage(content="上一个流程已经建好了"),
            AIMessage(content="当前待处理流程 ID 是 354005048688640，现在状态 disabled。"),
            HumanMessage(content="禁用"),
        ],
        "context": {"project_id": "proj_1"},
    }
    runtime_config = {
        "configurable": {"thread_id": "thread-1"},
        "metadata": {"project_id": "proj_1"},
    }
    fake_todo = {"id": "todo-disable-1", "content": "禁用", "role": "data_flow"}

    with (
        patch("src.graph.nodes.coordinator.add_todo_items", return_value=[fake_todo]) as mock_add_todo_items,
        patch("src.graph.nodes.coordinator.ChatOpenAI") as mock_chat_openai,
    ):
        result = await coordinator_node(state, runtime_config)

    mock_chat_openai.assert_not_called()
    mock_add_todo_items.assert_called_once_with(
        "thread-1",
        [{"content": "禁用", "role": "data_flow"}],
    )
    assert result["messages"][0].tool_calls[0]["name"] == "call_data_flow_manager"


@pytest.mark.asyncio
async def test_coordinator_does_not_auto_route_short_project_selection_followup():
    state = {
        "messages": [
            AIMessage(
                content=(
                    "可以从这些新项目方向里选一个：`crm_system`、`oa_approval_system`、"
                    "`property_management_system`。如果你愿意，我可以下一步直接帮你创建项目。"
                )
            ),
            HumanMessage(content="客户关系吧"),
        ],
        "context": {"project_id": "wms_system_v2"},
    }
    runtime_config = {
        "configurable": {"thread_id": "thread-1"},
        "metadata": {"project_id": "wms_system_v2"},
    }

    mock_instance = MagicMock()
    mock_instance.bind_tools.return_value = mock_instance
    mock_instance.ainvoke = AsyncMock(return_value=AIMessage(content="我将先创建新项目并切换过去。"))

    with (
        patch("src.graph.nodes.coordinator.add_todo_items") as mock_add_todo_items,
        patch("src.graph.nodes.coordinator.ChatOpenAI", return_value=mock_instance) as mock_chat_openai,
    ):
        result = await coordinator_node(state, runtime_config)

    mock_add_todo_items.assert_not_called()
    mock_chat_openai.assert_called_once()
    assert result["currentNode"] == "coordinator_node"
    assert result["messages"][0].content == "我将先创建新项目并切换过去。"


@pytest.mark.asyncio
async def test_coordinator_marks_project_selection_pending_when_suggesting_new_projects():
    state = {
        "messages": [HumanMessage(content="创建一个什么新项目呢，给点建议")],
        "context": {"project_id": "wms_system_v2"},
    }
    runtime_config = {
        "configurable": {"thread_id": "thread-1"},
        "metadata": {"project_id": "wms_system_v2"},
    }

    mock_instance = MagicMock()
    mock_instance.bind_tools.return_value = mock_instance
    mock_instance.ainvoke = AsyncMock(
        return_value=AIMessage(
            content=(
                "可以从这些新项目方向里选一个：\n"
                "- `crm_system` - 客户关系管理系统\n"
                "- `oa_approval_system` - OA审批系统\n"
            )
        )
    )

    with patch("src.graph.nodes.coordinator.ChatOpenAI", return_value=mock_instance):
        result = await coordinator_node(state, runtime_config)

    assert result["projectSelectionPending"] is True
    assert result["pendingProjectSuggestions"] == [
        {
            "project_id": "crm_system",
            "name": "crm_system",
            "title": "客户关系管理系统",
        },
        {
            "project_id": "oa_approval_system",
            "name": "oa_approval_system",
            "title": "OA审批系统",
        },
    ]
    assert result["pendingProjectSelectionSource"] == (
        "可以从这些新项目方向里选一个：\n"
        "- `crm_system` - 客户关系管理系统\n"
        "- `oa_approval_system` - OA审批系统\n"
    )


@pytest.mark.asyncio
async def test_coordinator_turns_project_selection_followup_into_create_and_set_project():
    state = {
        "messages": [
            AIMessage(content="可以从这些新项目方向里选一个。"),
            HumanMessage(content="客户关系吧"),
        ],
        "context": {"project_id": "wms_system_v2"},
        "projectSelectionPending": True,
        "pendingProjectSuggestions": [
            {
                "project_id": "crm_system",
                "name": "crm_system",
                "title": "客户关系管理系统",
            },
            {
                "project_id": "oa_approval_system",
                "name": "oa_approval_system",
                "title": "OA审批系统",
            },
        ],
        "pendingProjectSelectionSource": "可以从这些新项目方向里选一个。",
    }
    runtime_config = {
        "configurable": {"thread_id": "thread-1"},
        "metadata": {"project_id": "wms_system_v2"},
    }

    with (
        patch("src.graph.nodes.coordinator.add_todo_items") as mock_add_todo_items,
        patch("src.graph.nodes.coordinator.ChatOpenAI") as mock_chat_openai,
    ):
        result = await coordinator_node(state, runtime_config)

    mock_add_todo_items.assert_not_called()
    mock_chat_openai.assert_not_called()
    message = result["messages"][0]
    assert isinstance(message, AIMessage)
    assert [call["name"] for call in message.tool_calls] == ["create_project", "set_current_project"]
    assert message.tool_calls[0]["args"]["values"]["project_id"] == "crm_system"
    assert message.tool_calls[1]["args"]["project_id"] == "crm_system"
    assert result["projectSelectionPending"] is False
    assert result["pendingProjectSuggestions"] == []
    assert result["pendingProjectSelectionSource"] is None
