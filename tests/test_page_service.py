from unittest.mock import AsyncMock

import pytest
import httpx

from src.graph.services.page_service import PageService


@pytest.mark.asyncio
async def test_create_route_matches_nocobase_page_route_shape():
    service = PageService("token")
    service._generate_uid = lambda: "uid-fixed"

    captured_calls = []

    async def fake_post(path, json=None, params=None):
        captured_calls.append((path, json, params))
        if path == "/desktopRoutes:create":
            return {"id": 10, **(json or {})}
        return {"ok": True}

    service.post = AsyncMock(side_effect=fake_post)

    await service.create_route(
        {
            "type": "page",
            "title": "订单管理",
            "pageSchema": {"properties": {}},
        }
    )

    assert captured_calls[0][0] == "/desktopRoutes:create"
    assert captured_calls[0][1]["schemaUid"] == "uid-fixed"
    assert captured_calls[0][1]["enableTabs"] is False
    assert captured_calls[0][1]["children"] == [
        {
            "type": "tabs",
            "schemaUid": "uid-fixed",
            "tabSchemaName": "uid-fixed",
            "hidden": True,
        }
    ]

    assert captured_calls[1][0] == "/uiSchemas:insert"
    assert captured_calls[1][1] == {
        "type": "void",
        "x-component": "Page",
        "x-uid": "uid-fixed",
        "properties": {
            "uid-fixed": {
                "type": "void",
                "x-component": "Grid",
                "x-initializer": "page:addBlock",
                "x-uid": "uid-fixed",
                "x-async": True,
                "properties": {},
            }
        },
    }


@pytest.mark.asyncio
async def test_create_route_sanitizes_builder_only_page_schema_fields():
    service = PageService("token")
    uid_values = iter(["page_uid", "tab_uid", "tab_name", "block_uid"])
    service._generate_uid = lambda: next(uid_values)

    captured_calls = []

    async def fake_post(path, json=None, params=None):
        captured_calls.append((path, json, params))
        if path == "/desktopRoutes:create":
            return {"id": 10, **(json or {})}
        return {"ok": True}

    service.post = AsyncMock(side_effect=fake_post)

    await service.create_route(
        {
            "type": "page",
            "title": "页面设计说明",
            "pageSchema": {
                "properties": {
                    "intro": {
                        "type": "void",
                        "x-component": "Markdown.Void",
                        "x-uid": "placeholder_uid",
                        "x-toolbar": "BlockSchemaToolbar",
                        "x-settings": "blockSettings:markdown",
                        "x-initializer": "page:addBlock",
                        "x-async": True,
                        "x-component-props": {"content": "hello"},
                    }
                }
            },
        }
    )

    page_schema = captured_calls[1][1]
    tab_name = next(iter(page_schema["properties"].keys()))
    intro_block = page_schema["properties"][tab_name]["properties"]["intro"]

    assert intro_block["x-uid"] == "block_uid"
    assert intro_block["x-component"] == "Markdown.Void"
    assert intro_block["x-component-props"] == {"content": "hello"}
    assert "x-toolbar" not in intro_block
    assert "x-settings" not in intro_block
    assert "x-initializer" not in intro_block
    assert "x-async" not in intro_block


@pytest.mark.asyncio
async def test_page_service_uses_nocobase_ui_schema_endpoints():
    service = PageService("token")
    service.get = AsyncMock(return_value={"x-uid": "schema_10"})
    service.post = AsyncMock(return_value={"x-uid": "schema_10"})

    await service.get_ui_schema("schema_10")
    await service.update_ui_schema("schema_10", {"x-component": "Page"})

    assert len(service.get.await_args_list) == 2
    assert service.get.await_args_list[0].args == ("/uiSchemas:getJsonSchema/schema_10",)
    assert service.get.await_args_list[1].args == ("/uiSchemas:getJsonSchema/schema_10",)
    service.post.assert_awaited_once_with(
        "/uiSchemas:patch",
        json={"x-uid": "schema_10", "x-component": "Page"},
    )


@pytest.mark.asyncio
async def test_update_ui_schema_merges_existing_schema_and_generates_missing_nested_uids():
    service = PageService("token")
    uid_values = iter(["table_uid"])
    service._generate_uid = lambda: next(uid_values)
    service.get = AsyncMock(
        return_value={
            "x-uid": "schema_20",
            "x-component": "Page",
            "properties": {
                "grid_1": {
                    "x-uid": "grid_uid",
                    "x-component": "Grid",
                    "properties": {},
                }
            },
        }
    )
    service.post = AsyncMock(return_value={"x-uid": "schema_20"})

    await service.update_ui_schema(
        "schema_20",
        {
            "properties": {
                "orders_table": {
                    "type": "void",
                    "x-component": "TableV2",
                }
            }
        },
    )

    service.post.assert_awaited_once_with(
        "/uiSchemas:patch",
        json={
            "x-uid": "schema_20",
            "x-component": "Page",
            "properties": {
                "grid_1": {
                    "x-uid": "grid_uid",
                    "x-component": "Grid",
                    "properties": {},
                },
                "orders_table": {
                    "type": "void",
                    "x-component": "TableV2",
                    "x-uid": "table_uid",
                },
            },
        },
    )


@pytest.mark.asyncio
async def test_update_ui_schema_still_patches_when_current_schema_read_is_forbidden():
    service = PageService("token")
    service.get = AsyncMock(side_effect=httpx.HTTPStatusError(
        "403 Forbidden",
        request=httpx.Request("GET", "http://test/uiSchemas:getJsonSchema/schema_30"),
        response=httpx.Response(403, request=httpx.Request("GET", "http://test/uiSchemas:getJsonSchema/schema_30")),
    ))
    service.post = AsyncMock(return_value={"x-uid": "schema_30"})

    await service.update_ui_schema("schema_30", {"x-component": "Page", "properties": {}})

    service.post.assert_awaited_once_with(
        "/uiSchemas:patch",
        json={"x-uid": "schema_30", "x-component": "Page", "properties": {}},
    )
