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
            "title": '{{t("Unnamed")}}',
            "icon": None,
            "schemaUid": "uid-fixed",
            "tabSchemaName": "uid-fixed",
            "hideInMenu": False,
        }
    ]

    assert captured_calls[1][0] == "/uiSchemas:insert"
    inserted_schema = captured_calls[1][1]
    assert inserted_schema["x-component"] == "Page"
    assert inserted_schema["x-uid"] == "uid-fixed"
    assert inserted_schema["_isJSONSchemaObject"] is True
    assert inserted_schema["properties"]["uid-fixed"]["x-component"] == "Grid"
    assert inserted_schema["properties"]["uid-fixed"]["x-initializer"] == "page:addBlock"
    assert inserted_schema["properties"]["uid-fixed"]["x-async"] is True
    assert inserted_schema["properties"]["uid-fixed"]["properties"] == {}


@pytest.mark.asyncio
async def test_list_routes_falls_back_to_accessible_routes_when_direct_list_is_forbidden():
    service = PageService("token")
    service.get = AsyncMock(
        side_effect=[
            httpx.HTTPStatusError(
                "403 Forbidden",
                request=httpx.Request("GET", "http://test/desktopRoutes:list"),
                response=httpx.Response(403, request=httpx.Request("GET", "http://test/desktopRoutes:list")),
            ),
            {"data": [{"id": 10, "title": "订单管理页"}]},
        ]
    )

    routes = await service.list_routes()

    assert routes == [{"id": 10, "title": "订单管理页"}]
    assert service.get.await_args_list[0].args == ("/desktopRoutes:list",)
    assert service.get.await_args_list[1].args == ("/desktopRoutes:listAccessible",)


@pytest.mark.asyncio
async def test_get_route_by_id_prefers_accessible_detail_endpoint():
    service = PageService("token")
    service.get = AsyncMock(return_value={"data": {"id": 10, "type": "page", "schemaUid": "schema_10"}})

    route = await service.get_route_by_id("10")

    assert route == {"id": 10, "type": "page", "schemaUid": "schema_10"}
    service.get.assert_awaited_once_with("/desktopRoutes:getAccessible", params={"filterByTk": "10"})


@pytest.mark.asyncio
async def test_get_route_by_id_falls_back_to_accessible_route_list_when_detail_is_forbidden():
    service = PageService("token")
    service.get = AsyncMock(
        side_effect=[
            httpx.HTTPStatusError(
                "403 Forbidden",
                request=httpx.Request("GET", "http://test/desktopRoutes:getAccessible"),
                response=httpx.Response(
                    403,
                    request=httpx.Request("GET", "http://test/desktopRoutes:getAccessible"),
                ),
            ),
            {"data": [{"id": 10, "type": "page", "schemaUid": "schema_10"}]},
        ]
    )

    route = await service.get_route_by_id("10")

    assert route == {"id": 10, "type": "page", "schemaUid": "schema_10"}
    assert service.get.await_args_list[0].args == ("/desktopRoutes:getAccessible",)
    assert service.get.await_args_list[1].args == ("/desktopRoutes:listAccessible",)


@pytest.mark.asyncio
async def test_get_route_by_id_can_fall_back_to_direct_get_when_accessible_lookup_is_unavailable():
    service = PageService("token")
    service.get = AsyncMock(
        side_effect=[
            httpx.HTTPStatusError(
                "404 Not Found",
                request=httpx.Request("GET", "http://test/desktopRoutes:getAccessible"),
                response=httpx.Response(
                    404,
                    request=httpx.Request("GET", "http://test/desktopRoutes:getAccessible"),
                ),
            ),
            {"data": []},
            {"data": {"id": 10, "type": "page", "schemaUid": "schema_10"}},
        ]
    )

    route = await service.get_route_by_id("10")

    assert route == {"id": 10, "type": "page", "schemaUid": "schema_10"}
    assert service.get.await_args_list[0].args == ("/desktopRoutes:getAccessible",)
    assert service.get.await_args_list[1].args == ("/desktopRoutes:listAccessible",)
    assert service.get.await_args_list[2].args == ("/desktopRoutes:get",)


@pytest.mark.asyncio
async def test_create_route_sanitizes_builder_only_page_schema_fields():
    service = PageService("token")
    generated_uids = [
        "page_uid",
        "tab_uid",
        "tab_name",
        "row_uid",
        "row_name",
        "col_uid",
        "col_name",
        "block_uid",
    ]

    def fake_uid():
        if generated_uids:
            return generated_uids.pop(0)
        return "extra_uid"

    service._generate_uid = fake_uid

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
    row_name = next(iter(page_schema["properties"][tab_name]["properties"].keys()))
    col_name = next(iter(page_schema["properties"][tab_name]["properties"][row_name]["properties"].keys()))
    intro_block = page_schema["properties"][tab_name]["properties"][row_name]["properties"][col_name]["properties"]["intro"]

    assert intro_block["x-uid"] != "placeholder_uid"
    assert intro_block["x-component"] == "Markdown.Void"
    assert intro_block["x-component-props"] == {"content": "hello"}
    assert "x-toolbar" not in intro_block
    assert "x-settings" not in intro_block
    assert "x-initializer" not in intro_block
    assert intro_block["x-async"] is False


@pytest.mark.asyncio
async def test_page_service_uses_nocobase_ui_schema_endpoints():
    service = PageService("token")
    service.get = AsyncMock(return_value={"x-uid": "schema_10"})
    service.post = AsyncMock(return_value={"x-uid": "schema_10"})

    await service.get_ui_schema("schema_10")
    await service.update_ui_schema("schema_10", {"x-component": "Page"})

    assert len(service.get.await_args_list) == 2
    assert service.get.await_args_list[0].args == ("/uiSchemas:getJsonSchema/schema_10",)
    assert service.get.await_args_list[0].kwargs == {"params": None}
    assert service.get.await_args_list[1].args == ("/uiSchemas:getJsonSchema/schema_10",)
    assert service.get.await_args_list[1].kwargs == {"params": None}
    service.post.assert_awaited_once_with(
        "/uiSchemas:patch",
        json={"x-uid": "schema_10", "x-component": "Page"},
    )


@pytest.mark.asyncio
async def test_get_ui_schema_can_request_async_nodes():
    service = PageService("token")
    service.get = AsyncMock(return_value={"x-uid": "schema_10", "properties": {"grid": {"x-uid": "grid_10"}}})

    await service.get_ui_schema("schema_10", include_async_node=True)

    service.get.assert_awaited_once_with(
        "/uiSchemas:getJsonSchema/schema_10",
        params={"includeAsyncNode": True},
    )


@pytest.mark.asyncio
async def test_create_route_uses_full_page_schema_children_when_full_schema_is_provided():
    service = PageService("token")
    captured_calls = []

    async def fake_post(path, json=None, params=None):
        captured_calls.append((path, json, params))
        if path == "/desktopRoutes:create":
            return {"id": 10, **(json or {})}
        return {"ok": True}

    service.post = AsyncMock(side_effect=fake_post)

    full_schema = {
        "type": "void",
        "x-component": "Page",
        "x-uid": "page_uid",
        "x-component-props": {"enablePageTabs": True},
        "properties": {
            "tab_one": {
                "type": "void",
                "title": "Tab One",
                "x-component": "Grid",
                "x-uid": "tab_uid_1",
            },
            "tab_two": {
                "type": "void",
                "x-component": "Grid",
                "x-component-props": {"icon": "TableOutlined"},
                "x-uid": "tab_uid_2",
            },
        },
    }

    await service.create_route({"type": "page", "title": "完整页面", "pageSchema": full_schema})

    assert captured_calls[0][1]["schemaUid"] == "page_uid"
    assert captured_calls[0][1]["enableTabs"] is True
    assert captured_calls[0][1]["children"] == [
        {
            "type": "tabs",
            "title": "Tab One",
            "icon": None,
            "schemaUid": "tab_uid_1",
            "tabSchemaName": "tab_one",
            "hideInMenu": False,
        },
        {
            "type": "tabs",
            "title": '{{t("Unnamed")}}',
            "icon": "TableOutlined",
            "schemaUid": "tab_uid_2",
            "tabSchemaName": "tab_two",
            "hideInMenu": False,
        },
    ]
    inserted_schema = captured_calls[1][1]
    assert inserted_schema["x-uid"] == "page_uid"
    assert inserted_schema["x-component-props"] == {"enablePageTabs": True}
    assert inserted_schema["properties"]["tab_one"]["x-component"] == "Grid"
    assert inserted_schema["properties"]["tab_one"]["x-initializer"] == "page:addBlock"
    assert inserted_schema["properties"]["tab_two"]["x-component-props"] == {"icon": "TableOutlined"}


@pytest.mark.asyncio
async def test_create_route_can_build_official_basic_crud_template():
    service = PageService("token")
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
            "officialTemplate": {
                "name": "basic_crud",
                "collectionName": "orders",
                "dataSource": "main",
                "fields": [
                    {"name": "order_no", "title": "订单号"},
                    {"name": "status", "title": "状态"},
                ],
            },
        }
    )

    inserted_schema = captured_calls[1][1]
    tab = next(iter(inserted_schema["properties"].values()))
    rows = tab["properties"]
    assert len(rows) >= 2
    row_nodes = list(rows.values())
    first_row = row_nodes[0]
    second_row = row_nodes[1]
    first_col = next(iter(first_row["properties"].values()))
    second_col = next(iter(second_row["properties"].values()))
    first_block = next(iter(first_col["properties"].values()))
    second_block = next(iter(second_col["properties"].values()))

    assert first_block["x-decorator"] == "FilterFormBlockProvider"
    filter_form = next(iter(first_block["properties"].values()))
    filter_grid = filter_form["properties"]["grid"]
    filter_field_row = next(iter(filter_grid["properties"].values()))
    filter_field_col = next(iter(filter_field_row["properties"].values()))
    assert filter_field_col["properties"]["order_no"]["x-settings"] == "fieldSettings:FilterFormItem"

    filter_action_bar = next(value for key, value in filter_form["properties"].items() if key != "grid")
    assert len(filter_action_bar["properties"]) == 2
    assert second_block["x-decorator"] == "TableBlockProvider"
    assert second_block["properties"]["table"]["x-component"] == "TableV2"
    assert second_block["properties"]["actions"]["x-initializer"] == "table:configureActions"
    assert second_block["properties"]["table"]["x-initializer"] == "table:configureColumns"
    create_actions = second_block["properties"]["actions"]["properties"]
    assert len(create_actions) == 1
    assert next(iter(create_actions.values()))["x-action"] == "create"

    action_column = second_block["properties"]["table"]["properties"]["actions"]
    assert action_column["x-action-column"] == "actions"
    row_actions = action_column["properties"]["actions"]["properties"]
    assert {action["x-action"] for action in row_actions.values()} == {"view", "update", "destroy"}


@pytest.mark.asyncio
async def test_create_route_returns_unwrapped_route_record_when_api_wraps_data():
    service = PageService("token")

    async def fake_post(path, json=None, params=None):
        if path == "/desktopRoutes:create":
            return {"data": {"id": 10, "title": "订单管理", **(json or {})}}
        return {"ok": True}

    service.post = AsyncMock(side_effect=fake_post)

    result = await service.create_route(
        {
            "type": "page",
            "title": "订单管理",
            "officialTemplate": {
                "name": "table_list",
                "collectionName": "orders",
                "dataSource": "main",
            },
        }
    )

    assert result["id"] == 10
    assert result["title"] == "订单管理"


@pytest.mark.asyncio
async def test_create_route_can_build_official_details_with_pagination_template():
    service = PageService("token")
    captured_calls = []

    async def fake_post(path, json=None, params=None):
        captured_calls.append((path, json, params))
        if path == "/desktopRoutes:create":
            return {"id": 11, **(json or {})}
        return {"ok": True}

    service.post = AsyncMock(side_effect=fake_post)

    await service.create_route(
        {
            "type": "page",
            "title": "订单详情",
            "officialTemplate": {
                "name": "details_with_pagination",
                "collectionName": "orders",
                "dataSource": "main",
                "fields": [
                    {"name": "order_no", "title": "订单号"},
                    {"name": "status", "title": "状态"},
                ],
            },
        }
    )

    inserted_schema = captured_calls[1][1]
    tab = next(iter(inserted_schema["properties"].values()))
    row = next(iter(tab["properties"].values()))
    col = next(iter(row["properties"].values()))
    details_block = next(iter(col["properties"].values()))
    details_form = next(iter(details_block["properties"].values()))

    assert details_block["x-decorator"] == "DetailsBlockProvider"
    assert details_form["x-component"] == "Details"
    assert details_form["properties"]["pagination"]["x-component"] == "Pagination"
    grid = details_form["properties"]["grid"]
    first_row = next(iter(grid["properties"].values()))
    first_col = next(iter(first_row["properties"].values()))
    assert first_col["properties"]["order_no"]["x-collection-field"] == "orders.order_no"


@pytest.mark.asyncio
async def test_create_route_rejects_official_details_standalone_template():
    service = PageService("token")

    with pytest.raises(ValueError, match="not stable as a standalone page"):
        await service.create_route(
            {
                "type": "page",
                "title": "订单详情",
                "officialTemplate": {
                    "name": "details",
                    "collectionName": "orders",
                    "dataSource": "main",
                    "fields": [
                        {"name": "order_no", "title": "订单号", "interface": "input"},
                        {"name": "customer", "title": "客户", "interface": "m2o", "target": "customers"},
                    ],
                },
            }
        )


@pytest.mark.asyncio
async def test_create_route_can_build_official_create_form_template_with_fields():
    service = PageService("token")
    captured_calls = []

    async def fake_post(path, json=None, params=None):
        captured_calls.append((path, json, params))
        if path == "/desktopRoutes:create":
            return {"id": 12, **(json or {})}
        return {"ok": True}

    service.post = AsyncMock(side_effect=fake_post)

    await service.create_route(
        {
            "type": "page",
            "title": "订单新建",
            "officialTemplate": {
                "name": "create_form",
                "collectionName": "orders",
                "dataSource": "main",
                "fields": [
                    {"name": "order_no", "title": "订单号"},
                    {"name": "status", "title": "状态"},
                ],
            },
        }
    )

    inserted_schema = captured_calls[1][1]
    tab = next(iter(inserted_schema["properties"].values()))
    row = next(iter(tab["properties"].values()))
    col = next(iter(row["properties"].values()))
    form_block = next(iter(col["properties"].values()))
    form = next(iter(form_block["properties"].values()))
    grid = form["properties"]["grid"]
    first_row = next(iter(grid["properties"].values()))
    first_col = next(iter(first_row["properties"].values()))

    assert form_block["x-decorator"] == "FormBlockProvider"
    assert form_block["x-settings"] == "blockSettings:createForm"
    assert grid["x-initializer"] == "form:configureFields"
    assert first_col["properties"]["order_no"]["x-collection-field"] == "orders.order_no"


@pytest.mark.asyncio
async def test_create_route_can_build_official_edit_form_template_with_fields():
    service = PageService("token")

    with pytest.raises(ValueError, match="requires record context"):
        await service.create_route(
            {
                "type": "page",
                "title": "订单编辑",
                "officialTemplate": {
                    "name": "edit_form",
                    "collectionName": "orders",
                    "dataSource": "main",
                    "fields": [
                        {"name": "order_no", "title": "订单号"},
                        {"name": "status", "title": "状态"},
                    ],
                },
            }
        )


@pytest.mark.asyncio
async def test_update_ui_schema_inserts_new_property_nodes_instead_of_patching_missing_branches():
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
    service.post = AsyncMock(return_value={"result": "ok"})

    result = await service.update_ui_schema(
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
        "/uiSchemas:insertAdjacent/schema_20",
        params={"position": "beforeEnd"},
        json={
            "schema": {
                "name": "orders_table",
                "type": "void",
                "x-component": "TableV2",
                "x-uid": "table_uid",
            }
        },
    )
    assert result["insertedCount"] == 1


@pytest.mark.asyncio
async def test_update_ui_schema_patches_existing_nodes_and_inserts_new_ones():
    service = PageService("token")
    uid_values = iter(["table_uid"])
    service._generate_uid = lambda: next(uid_values)
    service.get = AsyncMock(
        return_value={
            "x-uid": "schema_21",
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
    service.post = AsyncMock(side_effect=[{"result": "patched"}, {"result": "inserted"}])

    result = await service.update_ui_schema(
        "schema_21",
        {
            "x-component-props": {"title": "Outbound"},
            "properties": {
                "orders_table": {
                    "type": "void",
                    "x-component": "TableV2",
                }
            },
        },
    )

    assert service.post.await_args_list[0].args == ("/uiSchemas:patch",)
    assert service.post.await_args_list[0].kwargs["json"] == {
        "x-uid": "schema_21",
        "x-component-props": {"title": "Outbound"},
    }
    assert service.post.await_args_list[1].args == ("/uiSchemas:insertAdjacent/schema_21",)
    assert service.post.await_args_list[1].kwargs["params"] == {"position": "beforeEnd"}
    assert service.post.await_args_list[1].kwargs["json"] == {
        "schema": {
            "name": "orders_table",
            "type": "void",
            "x-component": "TableV2",
            "x-uid": "table_uid",
        }
    }
    assert result["insertedCount"] == 1


@pytest.mark.asyncio
async def test_update_ui_schema_still_patches_when_current_schema_read_is_forbidden():
    service = PageService("token")
    service.get = AsyncMock(
        side_effect=[
            httpx.HTTPStatusError(
                "403 Forbidden",
                request=httpx.Request("GET", "http://test/uiSchemas:getJsonSchema/schema_30"),
                response=httpx.Response(403, request=httpx.Request("GET", "http://test/uiSchemas:getJsonSchema/schema_30")),
            ),
            {"type": "void", "properties": {}, "x-uid": "schema_30"},
        ]
    )
    service.post = AsyncMock(return_value={"x-uid": "schema_30"})

    await service.update_ui_schema("schema_30", {"x-component": "Page", "properties": {}})

    service.post.assert_awaited_once_with(
        "/uiSchemas:patch",
        json={"x-uid": "schema_30", "x-component": "Page"},
    )


@pytest.mark.asyncio
async def test_update_ui_schema_uses_properties_fallback_to_insert_when_full_schema_read_is_forbidden():
    service = PageService("token")
    uid_values = iter(["table_uid"])
    service._generate_uid = lambda: next(uid_values)
    service.get = AsyncMock(
        side_effect=[
            httpx.HTTPStatusError(
                "403 Forbidden",
                request=httpx.Request("GET", "http://test/uiSchemas:getJsonSchema/schema_31"),
                response=httpx.Response(403, request=httpx.Request("GET", "http://test/uiSchemas:getJsonSchema/schema_31")),
            ),
            {"type": "void", "properties": {}, "x-uid": "schema_31"},
        ]
    )
    service.post = AsyncMock(return_value={"result": "inserted"})

    result = await service.update_ui_schema(
        "schema_31",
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
        "/uiSchemas:insertAdjacent/schema_31",
        params={"position": "beforeEnd"},
        json={
            "schema": {
                "name": "orders_table",
                "type": "void",
                "x-component": "TableV2",
                "x-uid": "table_uid",
            }
        },
    )
    assert result["insertedCount"] == 1
