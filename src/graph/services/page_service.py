from typing import Any, Dict, List, Optional, Tuple
from copy import deepcopy
from .api_service import ApiService
import json
from ..utils.uid_utils import uid
from ..utils.nocobase_page_official import (
    build_basic_crud_page_schema,
    build_create_form_block_schema,
    build_details_block_schema,
    build_edit_form_block_schema,
    build_filter_form_block_schema,
    build_table_block_schema,
)
import httpx

class PageService(ApiService):
    def __init__(self, token: Optional[str] = None):
        super().__init__(token)

    def _generate_uid(self) -> str:
        return uid()

    def _build_official_template_page_schema(self, template: Any) -> Dict[str, Any]:
        if not isinstance(template, dict):
            return {}

        name = template.get("name")
        collection_name = template.get("collectionName") or template.get("collection")
        data_source = template.get("dataSource") or "main"
        fields = template.get("fields")
        if not isinstance(fields, list):
            fields = None

        if name == "edit_form":
            raise ValueError(
                "officialTemplate.edit_form requires record context and is not safe as a standalone page; "
                "use basic_crud row editing, a details page action, or another record-context container instead."
            )

        if name == "details":
            raise ValueError(
                "officialTemplate.details is not stable as a standalone page in this repo; "
                "use details_with_pagination or keep details inside a verified record-context container instead."
            )

        if name == "basic_crud" and collection_name:
            include_filter = template.get("includeFilter", True) is not False
            return build_basic_crud_page_schema(
                collection_name,
                fields=fields,
                data_source=data_source,
                include_filter=include_filter,
            )

        if name == "table_list" and collection_name:
            block_name = template.get("blockName") or "table_block"
            return {
                "properties": {
                    block_name: build_table_block_schema(
                        collection_name,
                        data_source=data_source,
                        fields=fields,
                        include_action_column=template.get("includeActionColumn", True) is not False,
                    )
                }
            }

        if name == "filter_form" and collection_name:
            block_name = template.get("blockName") or "filter_form_block"
            return {
                "properties": {
                    block_name: build_filter_form_block_schema(
                        collection_name,
                        data_source=data_source,
                        fields=fields,
                    )
                }
            }

        if name == "create_form" and collection_name:
            block_name = template.get("blockName") or "create_form_block"
            return {
                "properties": {
                    block_name: build_create_form_block_schema(
                        collection_name,
                        data_source=data_source,
                        fields=fields,
                    )
                }
            }

        if name == "edit_form" and collection_name:
            block_name = template.get("blockName") or "edit_form_block"
            return {
                "properties": {
                    block_name: build_edit_form_block_schema(
                        collection_name,
                        data_source=data_source,
                        fields=fields,
                    )
                }
            }

        if name == "details_with_pagination" and collection_name:
            block_name = template.get("blockName") or "details_block"
            return {
                "properties": {
                    block_name: build_details_block_schema(
                        collection_name,
                        data_source=data_source,
                        fields=fields,
                        with_pagination=True,
                    )
                }
            }

        return {}

    def _normalize_page_schema_properties(self, properties: Any) -> Dict[str, Any]:
        if not isinstance(properties, dict):
            return {}

        keys_to_strip = {
            "x-toolbar",
            "x-settings",
            "x-initializer",
            "x-async",
        }

        def normalize(value: Any) -> Any:
            if isinstance(value, list):
                return [normalize(item) for item in value]
            if not isinstance(value, dict):
                return value

            normalized: Dict[str, Any] = {}
            for key, item in value.items():
                if key in keys_to_strip:
                    continue
                if key == "x-uid":
                    normalized[key] = self._generate_uid()
                    continue
                normalized[key] = normalize(item)

            if "x-component" in normalized and "x-uid" not in normalized:
                normalized["x-uid"] = self._generate_uid()

            return normalized

        normalized_root = normalize(properties)
        return normalized_root if isinstance(normalized_root, dict) else {}

    def _ensure_json_schema_node(
        self,
        node: Any,
        *,
        default_type: str = "void",
        default_index: Optional[int] = None,
    ) -> Dict[str, Any]:
        normalized = deepcopy(node) if isinstance(node, dict) else {}
        normalized.setdefault("_isJSONSchemaObject", True)
        normalized.setdefault("version", "2.0")
        normalized.setdefault("type", default_type)
        normalized.setdefault("x-uid", self._generate_uid())
        normalized.setdefault("x-async", False)
        if default_index is not None:
            normalized.setdefault("x-index", default_index)
        return normalized

    def _canonicalize_collection_table_field(
        self,
        name: str,
        field_node: Any,
        *,
        collection: Optional[str],
        default_index: int,
    ) -> Dict[str, Any]:
        existing = deepcopy(field_node) if isinstance(field_node, dict) else {}
        if existing.get("x-component") == "CollectionField":
            field_schema = existing
            column_title = field_schema.get("title")
        else:
            nested_properties = existing.get("properties")
            field_schema = {}
            if isinstance(nested_properties, dict):
                for child in nested_properties.values():
                    if isinstance(child, dict) and child.get("x-component") == "CollectionField":
                        field_schema = deepcopy(child)
                        break
            column_title = existing.get("title") or field_schema.get("title")

        collection_field = field_schema.get("x-collection-field")
        if not collection_field and collection:
            collection_field = f"{collection}.{name}"

        field_component_props = field_schema.get("x-component-props")
        if not isinstance(field_component_props, dict):
            field_component_props = {}
        field_component_props.setdefault("style", {"width": "100%"})
        field_component_props.setdefault("ellipsis", True)

        field_payload = self._ensure_json_schema_node(
            field_schema,
            default_type=str(field_schema.get("type") or "string"),
            default_index=1,
        )
        field_payload["x-component"] = "CollectionField"
        if collection_field:
            field_payload["x-collection-field"] = collection_field
        if column_title:
            field_payload["title"] = column_title
        field_payload["x-component-props"] = field_component_props
        field_payload["x-read-pretty"] = True
        field_payload["x-decorator"] = None
        field_payload["x-decorator-props"] = {"labelStyle": {"display": "none"}}

        column_source = (
            existing
            if existing.get("x-component") == "TableV2.Column" or existing.get("x-decorator") == "TableV2.Column.Decorator"
            else {}
        )
        column_payload = self._ensure_json_schema_node(column_source, default_index=default_index)
        column_payload["x-component"] = "TableV2.Column"
        column_payload["x-decorator"] = "TableV2.Column.Decorator"
        column_payload["x-designer"] = "TableV2.Column.Designer"
        column_payload["x-toolbar"] = "TableColumnSchemaToolbar"
        column_payload["x-settings"] = "fieldSettings:TableColumn"
        if column_title:
            column_payload["title"] = column_title
        column_payload["properties"] = {
            name: field_payload,
        }
        return column_payload

    def _canonicalize_table_schema(
        self,
        table_node: Any,
        *,
        collection: Optional[str],
        default_index: int,
    ) -> Dict[str, Any]:
        existing = deepcopy(table_node) if isinstance(table_node, dict) else {}
        table_payload = self._ensure_json_schema_node(existing, default_type="array", default_index=default_index)
        table_payload["x-component"] = "TableV2"
        table_payload["x-initializer"] = "table:configureColumns"
        table_payload["x-use-component-props"] = "useTableBlockProps"

        component_props = table_payload.get("x-component-props")
        if not isinstance(component_props, dict):
            component_props = {}
        component_props.setdefault("rowKey", "id")
        component_props.setdefault("rowSelection", {"type": "checkbox"})
        component_props.pop("useProps", None)
        table_payload["x-component-props"] = component_props

        raw_properties = table_payload.get("properties")
        if not isinstance(raw_properties, dict):
            raw_properties = {}

        canonical_properties: Dict[str, Any] = {}
        next_index = 1
        for name, child in raw_properties.items():
            if not isinstance(child, dict):
                continue
            child_component = child.get("x-component")
            child_decorator = child.get("x-decorator")
            if child_component == "TableV2.Column" and child.get("x-action-column"):
                action_column = self._ensure_json_schema_node(child, default_index=next_index)
                action_column.setdefault("x-toolbar", "TableColumnSchemaToolbar")
                action_column.setdefault("x-settings", "fieldSettings:TableColumn")
                action_column.setdefault("x-toolbar-props", {"initializer": "table:configureItemActions"})
                canonical_properties[name] = action_column
                next_index += 1
                continue
            if child_component == "CollectionField" or child_component == "TableV2.Column" or child_decorator == "TableV2.Column.Decorator":
                canonical_properties[name] = self._canonicalize_collection_table_field(
                    name,
                    child,
                    collection=collection,
                    default_index=next_index,
                )
                next_index += 1
                continue

        table_payload["properties"] = canonical_properties
        return table_payload

    def _canonicalize_action_bar_schema(self, action_bar_node: Any, *, default_index: int) -> Dict[str, Any]:
        existing = deepcopy(action_bar_node) if isinstance(action_bar_node, dict) else {}
        action_bar_payload = self._ensure_json_schema_node(existing, default_index=default_index)
        action_bar_payload["x-component"] = "ActionBar"
        action_bar_payload["x-initializer"] = "table:configureActions"

        component_props = action_bar_payload.get("x-component-props")
        if not isinstance(component_props, dict):
            component_props = {}
        component_props.setdefault("style", {"marginBottom": "var(--nb-spacing)"})
        action_bar_payload["x-component-props"] = component_props
        raw_properties = existing.get("properties")
        canonical_properties: Dict[str, Any] = {}
        if isinstance(raw_properties, dict):
            for index, (name, child) in enumerate(raw_properties.items(), start=1):
                canonical_properties[name] = self._ensure_json_schema_node(child, default_index=index)
        action_bar_payload["properties"] = canonical_properties
        return action_bar_payload

    def _canonicalize_table_block_schema(self, block_node: Any, *, default_index: int) -> Dict[str, Any]:
        existing = deepcopy(block_node) if isinstance(block_node, dict) else {}
        block_payload = self._ensure_json_schema_node(existing, default_index=default_index)
        block_payload["x-component"] = "CardItem"
        block_payload["x-decorator"] = "TableBlockProvider"
        block_payload["x-designer"] = "TableBlockDesigner"
        block_payload["x-use-decorator-props"] = "useTableBlockDecoratorProps"
        block_payload.setdefault("x-filter-targets", [])

        decorator_props = block_payload.get("x-decorator-props")
        if not isinstance(decorator_props, dict):
            decorator_props = {}
        collection = decorator_props.get("collection") or decorator_props.get("resource")
        resource = decorator_props.get("resource") or collection
        if collection:
            decorator_props["collection"] = collection
        if resource:
            decorator_props["resource"] = resource
        decorator_props.setdefault("action", "list")
        decorator_props.setdefault("params", {"pageSize": 20})
        decorator_props.setdefault("rowKey", "id")
        decorator_props.setdefault("showIndex", True)
        decorator_props.setdefault("dragSort", False)
        decorator_props.setdefault("disableTemplate", False)
        block_payload["x-decorator-props"] = decorator_props
        if resource and not block_payload.get("x-acl-action"):
            block_payload["x-acl-action"] = f"{resource}:list"

        properties = existing.get("properties")
        if not isinstance(properties, dict):
            properties = {}
        actions_node = properties.get("actions", {})
        table_node = properties.get("table", {})
        if not isinstance(table_node, dict):
            for child in properties.values():
                if isinstance(child, dict) and child.get("x-component") == "TableV2":
                    table_node = child
                    break

        block_payload["properties"] = {
            "actions": self._canonicalize_action_bar_schema(actions_node, default_index=1),
            "table": self._canonicalize_table_schema(
                table_node,
                collection=collection,
                default_index=2,
            ),
        }
        return block_payload

    def _canonicalize_grid_column_schema(self, column_node: Any, *, default_index: int) -> Dict[str, Any]:
        existing = deepcopy(column_node) if isinstance(column_node, dict) else {}
        column_payload = self._ensure_json_schema_node(existing, default_index=default_index)
        column_payload["x-component"] = "Grid.Col"

        raw_properties = existing.get("properties")
        if not isinstance(raw_properties, dict):
            raw_properties = {}

        canonical_properties: Dict[str, Any] = {}
        next_index = 1
        for name, child in raw_properties.items():
            if not isinstance(child, dict):
                continue
            if child.get("x-decorator") == "TableBlockProvider":
                canonical_properties[name] = self._canonicalize_table_block_schema(child, default_index=next_index)
            else:
                canonical_properties[name] = self._ensure_json_schema_node(child, default_index=next_index)
            next_index += 1

        column_payload["properties"] = canonical_properties
        return column_payload

    def _canonicalize_grid_row_schema(
        self,
        row_node: Any,
        *,
        default_index: int,
        wrapped_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        existing = deepcopy(row_node) if isinstance(row_node, dict) else {}
        row_source = existing if wrapped_name is None else {}
        row_payload = self._ensure_json_schema_node(row_source, default_index=default_index)
        row_payload["x-component"] = "Grid.Row"

        raw_properties = existing.get("properties")
        if not isinstance(raw_properties, dict):
            raw_properties = {}

        canonical_properties: Dict[str, Any] = {}
        next_index = 1

        if wrapped_name is not None:
            canonical_properties[self._generate_uid()] = self._canonicalize_grid_column_schema(
                {"properties": {wrapped_name: existing}},
                default_index=1,
            )
        else:
            for name, child in raw_properties.items():
                if not isinstance(child, dict):
                    continue
                if child.get("x-component") == "Grid.Col":
                    canonical_properties[name] = self._canonicalize_grid_column_schema(child, default_index=next_index)
                else:
                    canonical_properties[self._generate_uid()] = self._canonicalize_grid_column_schema(
                        {"properties": {name: child}},
                        default_index=next_index,
                    )
                next_index += 1

        row_payload["properties"] = canonical_properties
        return row_payload

    def _canonicalize_page_schema(self, page_schema: Dict[str, Any]) -> Dict[str, Any]:
        canonical_page = self._ensure_json_schema_node(page_schema)
        canonical_page["x-component"] = "Page"

        properties = canonical_page.get("properties")
        if not isinstance(properties, dict):
            properties = {}

        canonical_tabs: Dict[str, Any] = {}
        next_index = 1
        for name, child in properties.items():
            if not isinstance(child, dict):
                continue
            tab_payload = self._ensure_json_schema_node(child, default_index=next_index)
            tab_payload["x-component"] = "Grid"
            tab_payload.setdefault("x-initializer", "page:addBlock")

            raw_tab_properties = child.get("properties")
            if not isinstance(raw_tab_properties, dict):
                raw_tab_properties = {}

            canonical_rows: Dict[str, Any] = {}
            row_index = 1
            for child_name, grandchild in raw_tab_properties.items():
                if not isinstance(grandchild, dict):
                    continue
                if grandchild.get("x-component") == "Grid.Row":
                    canonical_rows[child_name] = self._canonicalize_grid_row_schema(
                        grandchild,
                        default_index=row_index,
                    )
                else:
                    canonical_rows[self._generate_uid()] = self._canonicalize_grid_row_schema(
                        grandchild,
                        default_index=row_index,
                        wrapped_name=child_name,
                    )
                row_index += 1

            tab_payload["properties"] = canonical_rows
            canonical_tabs[name] = tab_payload
            next_index += 1

        canonical_page["properties"] = canonical_tabs
        return canonical_page

    def _schema_to_routes(self, schema: Any) -> List[Dict[str, Any]]:
        if not isinstance(schema, dict):
            return []

        properties = schema.get("properties")
        if not isinstance(properties, dict):
            return []

        routes: List[Dict[str, Any]] = []
        for key, item in properties.items():
            if not isinstance(item, dict):
                continue
            schema_uid = item.get("x-uid")
            if not schema_uid:
                continue
            component_props = item.get("x-component-props")
            if not isinstance(component_props, dict):
                component_props = {}
            routes.append(
                {
                    "type": "tabs",
                    "title": item.get("title") or '{{t("Unnamed")}}',
                    "icon": component_props.get("icon"),
                    "schemaUid": schema_uid,
                    "tabSchemaName": key,
                    "hideInMenu": False,
                }
            )

        return routes

    def _build_page_menu_schema(
        self,
        page_schema: Dict[str, Any],
        *,
        preserve_builder_keys: bool = False,
    ) -> Dict[str, Any]:
        if page_schema.get("x-component") == "Page":
            normalized_page_schema = dict(page_schema)
            if "x-uid" not in normalized_page_schema:
                normalized_page_schema["x-uid"] = self._generate_uid()
            return self._canonicalize_page_schema(normalized_page_schema)

        page_schema_uid = self._generate_uid()
        tab_schema_uid = self._generate_uid()
        tab_schema_name = self._generate_uid()
        raw_properties = page_schema.get("properties", {})
        page_properties = (
            deepcopy(raw_properties)
            if preserve_builder_keys and isinstance(raw_properties, dict)
            else self._normalize_page_schema_properties(raw_properties)
        )

        return self._canonicalize_page_schema({
            "type": "void",
            "x-component": "Page",
            "x-uid": page_schema_uid,
            "properties": {
                tab_schema_name: {
                    "type": "void",
                    "x-component": "Grid",
                    "x-initializer": "page:addBlock",
                    "x-uid": tab_schema_uid,
                    "x-async": True,
                    "properties": page_properties,
                }
            },
        })

    def _normalize_ui_schema_patch(self, schema_uid: str, schema: Any) -> Dict[str, Any]:
        if not isinstance(schema, dict):
            return {"x-uid": schema_uid}

        def normalize(value: Any, *, fallback_uid: Optional[str] = None) -> Any:
            if isinstance(value, list):
                return [normalize(item) for item in value]
            if not isinstance(value, dict):
                return value

            normalized: Dict[str, Any] = {}
            for key, item in value.items():
                normalized[key] = normalize(item)

            component = normalized.get("x-component")
            if fallback_uid and "x-uid" not in normalized:
                normalized["x-uid"] = fallback_uid
            elif component and "x-uid" not in normalized:
                normalized["x-uid"] = self._generate_uid()

            return normalized

        return normalize(schema, fallback_uid=schema_uid)

    def _deep_merge_schema(self, current: Any, patch: Any) -> Any:
        if isinstance(current, dict) and isinstance(patch, dict):
            merged: Dict[str, Any] = dict(current)
            for key, value in patch.items():
                if key in merged:
                    merged[key] = self._deep_merge_schema(merged[key], value)
                else:
                    merged[key] = value
            return merged

        if isinstance(patch, list):
            return patch

        return patch

    def _extract_route_record(self, payload: Any) -> Dict[str, Any]:
        if isinstance(payload, dict):
            data = payload.get("data")
            if isinstance(data, dict):
                return data
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict):
                        return item
                return {}
            return payload
        return {}

    def _prepare_insert_schema(self, name: str, schema: Any) -> Dict[str, Any]:
        normalized = dict(schema) if isinstance(schema, dict) else {}
        normalized["name"] = name
        if "x-uid" not in normalized:
            normalized["x-uid"] = self._generate_uid()
        return normalized

    def _split_existing_schema_patch(
        self,
        current: Any,
        patch: Any,
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        if not isinstance(patch, dict):
            return {}, []

        current_node = current if isinstance(current, dict) else {}
        existing_patch: Dict[str, Any] = {}
        inserts: List[Dict[str, Any]] = []

        for key, value in patch.items():
            if key == "properties":
                continue
            existing_patch[key] = value

        patch_properties = patch.get("properties")
        current_properties = current_node.get("properties")
        if not isinstance(current_properties, dict):
            current_properties = {}

        if isinstance(patch_properties, dict):
            existing_properties: Dict[str, Any] = {}
            parent_uid = current_node.get("x-uid")

            for name, child_patch in patch_properties.items():
                current_child = current_properties.get(name)
                if isinstance(current_child, dict):
                    child_existing_patch, child_inserts = self._split_existing_schema_patch(current_child, child_patch)
                    if child_existing_patch:
                        existing_properties[name] = child_existing_patch
                    inserts.extend(child_inserts)
                    continue

                if parent_uid and isinstance(child_patch, dict):
                    inserts.append(
                        {
                            "parent_uid": str(parent_uid),
                            "schema": self._prepare_insert_schema(name, child_patch),
                        }
                    )

            if existing_properties:
                existing_patch["properties"] = existing_properties

        return existing_patch, inserts

    def _has_meaningful_patch(self, patch: Dict[str, Any], schema_uid: str) -> bool:
        return any(key != "x-uid" for key in patch.keys()) or patch.get("x-uid") != schema_uid

    async def list_routes(self) -> List[Dict[str, Any]]:
        try:
            params = {"pageSize": 1000}
            response = await self.get("/desktopRoutes:list", params=params)
            if isinstance(response, dict) and 'data' in response:
                return response['data']
            return response if isinstance(response, list) else []
        except httpx.HTTPStatusError as e:
            if e.response is not None and e.response.status_code == 403:
                return await self._list_accessible_routes()
            print(f"Failed to list routes: {e}")
            raise
        except Exception as e:
            print(f"Failed to list routes: {e}")
            raise e

    async def get_route_by_id(self, route_id: str) -> Dict[str, Any]:
        params = {"filterByTk": route_id}
        accessible_error: Optional[Exception] = None

        try:
            response = await self.get("/desktopRoutes:getAccessible", params=params)
            route = self._extract_route_record(response)
            if route:
                return route
        except httpx.HTTPStatusError as e:
            accessible_error = e
            if e.response is None or e.response.status_code not in {400, 403, 404}:
                print(f"Failed to get accessible route {route_id}: {e}")
                raise
        except Exception as e:
            print(f"Failed to get accessible route {route_id}: {e}")
            raise e

        try:
            routes = await self._list_accessible_routes()
            route = self._find_route_by_id(routes, route_id)
            if route is not None:
                return route
        except Exception as e:
            if accessible_error is None:
                accessible_error = e

        try:
            response = await self.get("/desktopRoutes:get", params=params)
            route = self._extract_route_record(response)
            if route:
                return route
        except Exception as e:
            print(f"Failed to get route {route_id}: {e}")
            if accessible_error is not None:
                raise accessible_error
            raise e

        if accessible_error is not None:
            print(f"Failed to get route {route_id}: {accessible_error}")
            raise accessible_error

        return {}

    async def _list_accessible_routes(self) -> List[Dict[str, Any]]:
        params = {"tree": True, "sort": "sort", "pageSize": 1000}
        response = await self.get("/desktopRoutes:listAccessible", params=params)
        if isinstance(response, dict) and "data" in response:
            data = response["data"]
            return data if isinstance(data, list) else []
        return response if isinstance(response, list) else []

    def _find_route_by_id(self, routes: List[Dict[str, Any]], route_id: str) -> Optional[Dict[str, Any]]:
        target = str(route_id)
        stack = list(routes or [])
        while stack:
            node = stack.pop()
            if not isinstance(node, dict):
                continue
            node_id = node.get("id")
            if node_id is not None and str(node_id) == target:
                return node
            children = node.get("children")
            if isinstance(children, list):
                stack.extend(children)
        return None

    async def create_route(self, values: Dict[str, Any]) -> Dict[str, Any]:
        try:
            route_type = values.get("type", "page")
            title = values.get("title", "Untitled")
            parent_id = values.get("parentId")
            icon = values.get("icon")
            hide_in_menu = values.get("hideInMenu", False)
            project_id = values.get("projectId")
            options = values.get("options", {})
            if not isinstance(options, dict):
                options = {}
            if project_id and "projectId" not in options:
                options["projectId"] = project_id
            
            route_data = {
                "type": route_type,
                "title": title,
                "hideInMenu": hide_in_menu,
            }
            
            if parent_id:
                route_data["parentId"] = parent_id
            if icon:
                route_data["icon"] = icon
            if options:
                route_data["options"] = options
            
            if route_type == "page":
                official_template = values.get("officialTemplate")
                page_schema = self._build_official_template_page_schema(official_template)
                if not page_schema:
                    page_schema = values.get("pageSchema", {})
                if not isinstance(page_schema, dict):
                    page_schema = {}
                ui_schema = self._build_page_menu_schema(
                    page_schema,
                    preserve_builder_keys=bool(official_template),
                )

                route_data["schemaUid"] = ui_schema["x-uid"]
                route_data["enableTabs"] = bool(
                    isinstance(ui_schema.get("x-component-props"), dict)
                    and ui_schema["x-component-props"].get("enablePageTabs")
                )
                route_data["enableHeader"] = True
                route_data["displayTitle"] = True
                route_data["children"] = self._schema_to_routes(ui_schema)

                response = await self.post("/desktopRoutes:create", json=route_data)
                await self.post("/uiSchemas:insert", json=ui_schema)
                return self._extract_route_record(response)
            
            elif route_type == "link":
                if "href" not in options:
                    route_data.pop("options", None)
            
            elif route_type == "group":
                pass
            
            response = await self.post("/desktopRoutes:create", json=route_data)
            return self._extract_route_record(response)
        except Exception as e:
            print(f"Failed to create route: {e}")
            raise e

    async def update_route(self, route_id: str, values: Dict[str, Any]) -> Dict[str, Any]:
        try:
            response = await self.post(
                "/desktopRoutes:update",
                json=values,
                params={"filterByTk": route_id}
            )
            return response
        except Exception as e:
            print(f"Failed to update route {route_id}: {e}")
            raise e

    async def delete_route(self, route_id: str) -> None:
        try:
            await self.post(
                "/desktopRoutes:destroy",
                params={"filterByTk": route_id}
            )
        except Exception as e:
            print(f"Failed to delete route {route_id}: {e}")
            raise e

    async def get_ui_schema(self, schema_uid: str, include_async_node: bool = False) -> Dict[str, Any]:
        try:
            params = {"includeAsyncNode": True} if include_async_node else None
            response = await self.get(f"/uiSchemas:getJsonSchema/{schema_uid}", params=params)
            return response
        except Exception as e:
            print(f"Failed to get ui schema {schema_uid}: {e}")
            raise e

    async def get_ui_schema_properties(self, schema_uid: str) -> Dict[str, Any]:
        try:
            response = await self.get(f"/uiSchemas:getProperties/{schema_uid}")
            if isinstance(response, dict):
                response.setdefault("x-uid", schema_uid)
            return response
        except Exception as e:
            print(f"Failed to get ui schema properties {schema_uid}: {e}")
            raise e

    async def insert_ui_schema_adjacent(
        self,
        schema_uid: str,
        schema: Dict[str, Any],
        *,
        position: str = "beforeEnd",
        wrap: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        try:
            payload: Dict[str, Any] = {"schema": schema}
            if isinstance(wrap, dict):
                payload["wrap"] = wrap
            return await self.post(
                f"/uiSchemas:insertAdjacent/{schema_uid}",
                params={"position": position},
                json=payload,
            )
        except Exception as e:
            print(f"Failed to insert ui schema adjacent to {schema_uid}: {e}")
            raise e

    async def update_ui_schema(self, schema_uid: str, schema: Dict[str, Any]) -> Dict[str, Any]:
        try:
            normalized_patch = self._normalize_ui_schema_patch(schema_uid, schema)

            current_schema: Dict[str, Any] = {}
            try:
                existing = await self.get_ui_schema(schema_uid)
                if isinstance(existing, dict):
                    current_schema = existing
            except httpx.HTTPStatusError as exc:
                if exc.response is None or exc.response.status_code != 403:
                    raise
                try:
                    existing_properties = await self.get_ui_schema_properties(schema_uid)
                    if isinstance(existing_properties, dict):
                        current_schema = existing_properties
                except httpx.HTTPStatusError as properties_exc:
                    if properties_exc.response is None or properties_exc.response.status_code != 403:
                        raise

            if not current_schema:
                schema_data = self._deep_merge_schema(current_schema, normalized_patch)
                if not isinstance(schema_data, dict):
                    schema_data = {"x-uid": schema_uid}
                schema_data["x-uid"] = schema_uid
                return await self.post("/uiSchemas:patch", json=schema_data)

            current_schema["x-uid"] = schema_uid
            patch_for_existing, inserts = self._split_existing_schema_patch(current_schema, normalized_patch)

            response: Dict[str, Any] = {"x-uid": schema_uid, "result": "ok", "insertedCount": 0}

            if self._has_meaningful_patch(patch_for_existing, schema_uid):
                patch_for_existing["x-uid"] = schema_uid
                patch_response = await self.post("/uiSchemas:patch", json=patch_for_existing)
                if isinstance(patch_response, dict):
                    response.update(patch_response)

            for insert in inserts:
                await self.insert_ui_schema_adjacent(insert["parent_uid"], insert["schema"], position="beforeEnd")
                response["insertedCount"] = response.get("insertedCount", 0) + 1

            return response
        except Exception as e:
            print(f"Failed to update ui schema {schema_uid}: {e}")
            raise e
