import json
from unittest.mock import AsyncMock, patch

import pytest

from src.graph.services.flow_service import FlowService
from src.graph.tools.flow_tools import create_flow, execute_flow


@pytest.mark.asyncio
async def test_flow_service_execute_flow_uses_nocobase_workflows_execute_action():
    service = FlowService("token")

    with patch.object(service, "post", AsyncMock(return_value={"ok": True})) as mock_post:
        result = await service.execute_flow(12, {"foo": "bar"}, auto_revision=True)

    assert result == {"ok": True}
    mock_post.assert_awaited_once_with(
        "/workflows:execute",
        params={"filterByTk": 12, "autoRevision": 1},
        json={"values": {"foo": "bar"}},
    )


@pytest.mark.asyncio
async def test_flow_service_get_flow_executions_uses_executions_list_resource():
    service = FlowService("token")

    with patch.object(service, "get", AsyncMock(return_value={"data": [{"id": 1}]})) as mock_get:
        result = await service.get_flow_executions(12, limit=20, offset=40)

    assert result == [{"id": 1}]
    mock_get.assert_awaited_once_with(
        "/executions:list",
        params={
            "filter": json.dumps({"workflowId": 12}),
            "sort": "-id",
            "page": 3,
            "pageSize": 20,
        },
    )


@pytest.mark.asyncio
async def test_execute_flow_tool_passes_auto_revision_to_service():
    with patch("src.graph.tools.flow_tools.FlowService") as MockService:
        service = MockService.return_value
        service.get_flow = AsyncMock(return_value={"data": {"id": 9, "type": "schedule", "enabled": True}})
        service.execute_flow = AsyncMock(return_value={"execution": {"id": 99, "status": 0}})

        raw = await execute_flow.ainvoke(
            {
                "flowId": 9,
                "context": {"orderId": "A-1"},
                "autoRevision": True,
            },
            config={"metadata": {"token": "token"}},
        )

    payload = json.loads(raw)
    assert payload["execution"]["id"] == 99
    service.get_flow.assert_awaited_once_with(9)
    service.execute_flow.assert_awaited_once_with(9, {"orderId": "A-1"}, True)


@pytest.mark.asyncio
async def test_execute_flow_tool_rejects_collection_workflow_with_actionable_hint():
    with patch("src.graph.tools.flow_tools.FlowService") as MockService:
        service = MockService.return_value
        service.get_flow = AsyncMock(
            return_value={
                "data": {
                    "id": 354126249394176,
                    "type": "collection",
                    "enabled": True,
                    "config": {"collection": "erp_system_sales_orders"},
                }
            }
        )
        service.execute_flow = AsyncMock()

        raw = await execute_flow.ainvoke(
            {
                "flowId": 354126249394176,
                "context": {"data": {"id": 1}},
            },
            config={"metadata": {"token": "token"}},
        )

    payload = json.loads(raw)
    assert payload["success"] is False
    assert payload["reason"] == "manual_execution_not_supported_for_collection_workflow"
    assert payload["flowType"] == "collection"
    assert payload["collection"] == "erp_system_sales_orders"
    service.get_flow.assert_awaited_once_with(354126249394176)
    service.execute_flow.assert_not_called()


@pytest.mark.asyncio
async def test_create_flow_returns_actual_flow_key_from_service_result():
    with patch("src.graph.tools.flow_tools.FlowService") as MockService:
        service = MockService.return_value
        service.create_flow = AsyncMock(return_value={"id": 101, "key": "proj_1_abcd1234"})

        raw = await create_flow.ainvoke(
            {
                "projectId": "proj_1",
                "values": {
                    "title": "测试流程",
                    "type": "schedule",
                    "config": {"mode": 0},
                },
            },
            config={"metadata": {"token": "token"}},
        )

    payload = json.loads(raw)
    assert payload["flowId"] == 101
    assert payload["flowKey"] == "proj_1_abcd1234"
