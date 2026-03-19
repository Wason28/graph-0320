from unittest.mock import AsyncMock, call, patch

import pytest

from src.graph.services.collection_service import CollectionService
from src.graph.services.field_service import FieldService
from src.graph.services.flow_service import FlowService
from src.graph.services.page_service import PageService
from src.graph.services.project_service import ProjectService
from src.graph.services.record_service import RecordService


@pytest.mark.asyncio
async def test_field_service_uses_nocobase_field_resource_actions():
    service = FieldService("token")
    service.get = AsyncMock(side_effect=[{"data": [{"name": "status"}]}, {"data": {"name": "status"}}])
    service.post = AsyncMock(return_value={"ok": True})

    fields = await service.fetch_fields("demo_orders")
    field = await service.get_field("demo_orders", "status")
    result = await service.update_field("demo_orders", "status", {"interface": "input"})

    assert fields == [{"name": "status"}]
    assert field == {"name": "status"}
    assert result == {"ok": True}
    assert service.get.await_args_list == [
        call("/collections/demo_orders/fields:list"),
        call(
            "/collections/demo_orders/fields:get",
            params={"filterByTk": "status", "appends": ["reverseField"]},
        ),
    ]
    service.post.assert_awaited_once_with(
        "/collections/demo_orders/fields:update",
        json={"interface": "input"},
        params={"filterByTk": "status"},
    )


@pytest.mark.asyncio
async def test_collection_and_page_destroy_use_post_actions():
    collection_service = CollectionService("token")
    collection_service.post = AsyncMock(return_value={"ok": True})

    page_service = PageService("token")
    page_service.post = AsyncMock(return_value={"ok": True})

    await collection_service.delete_collection("demo_orders")
    await page_service.delete_route("route_1")

    collection_service.post.assert_awaited_once_with(
        "/collections:destroy",
        params={"filterByTk": "demo_orders"},
    )
    page_service.post.assert_awaited_once_with(
        "/desktopRoutes:destroy",
        params={"filterByTk": "route_1"},
    )


@pytest.mark.asyncio
async def test_flow_service_uses_nocobase_node_and_destroy_actions():
    service = FlowService("token")

    with patch.object(service, "post", AsyncMock(return_value={"ok": True})) as mock_post:
        update_result = await service.update_node(101, 1001, {"title": "Update node"})
        await service.delete_node(101, 1001)
        await service.delete_flow(101)

    assert update_result == {"ok": True}
    assert mock_post.await_args_list == [
        call(
            "/flow_nodes:update",
            json={"title": "Update node"},
            params={"filterByTk": 1001},
        ),
        call(
            "/flow_nodes:destroy",
            params={"filterByTk": 1001},
        ),
        call(
            "/workflows:destroy",
            params={"filterByTk": 101},
        ),
    ]


@pytest.mark.asyncio
async def test_record_service_uses_nocobase_get_and_destroy_actions():
    service = RecordService("demo_orders", "token")
    service.get = AsyncMock(return_value={"data": {"id": 9, "order_no": "SO-1"}})
    service.post = AsyncMock(return_value={"ok": True})

    record = await service.get_record(9)
    deleted = await service.delete_record(9)

    assert record == {"id": 9, "order_no": "SO-1"}
    assert deleted == {"ok": True}
    service.get.assert_awaited_once_with(
        "/demo_orders:get",
        params={"filterByTk": 9},
    )
    service.post.assert_awaited_once_with(
        "/demo_orders:destroy",
        params={"filterByTk": 9},
    )


@pytest.mark.asyncio
async def test_project_service_cascade_deletes_use_post_actions():
    service = ProjectService("token")

    with patch.object(service, "post", AsyncMock(return_value={"ok": True})) as mock_post:
        await service.delete_by_project_id("proj_1")
        await service.delete_collection("proj_1_orders")
        await service.delete_flow(101)
        await service.delete_route(202)

    assert mock_post.await_args_list == [
        call(
            "/system_projects:destroy",
            params={"filterByTk": "proj_1", "filterByField": "project_id"},
        ),
        call(
            "/collections:destroy",
            params={"filterByTk": "proj_1_orders"},
        ),
        call(
            "/workflows:destroy",
            params={"filterByTk": 101},
        ),
        call(
            "/desktopRoutes:destroy",
            params={"filterByTk": 202},
        ),
    ]
