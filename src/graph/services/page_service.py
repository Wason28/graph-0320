from typing import Any, Dict, List, Optional
from .api_service import ApiService
import json
from ..utils.uid_utils import uid
import httpx

class PageService(ApiService):
    def __init__(self, token: Optional[str] = None):
        super().__init__(token)

    def _generate_uid(self) -> str:
        return uid()

    async def list_routes(self) -> List[Dict[str, Any]]:
        try:
            params = {"pageSize": 1000}
            response = await self.get("/desktopRoutes:list", params=params)
            if isinstance(response, dict) and 'data' in response:
                return response['data']
            return response if isinstance(response, list) else []
        except Exception as e:
            print(f"Failed to list routes: {e}")
            raise e

    async def get_route_by_id(self, route_id: str) -> Dict[str, Any]:
        try:
            params = {"filterByTk": route_id}
            response = await self.get("/desktopRoutes:get", params=params)
            return response
        except httpx.HTTPStatusError as e:
            if e.response is not None and e.response.status_code == 403:
                routes = await self._list_accessible_routes()
                route = self._find_route_by_id(routes, route_id)
                if route is not None:
                    return route
            print(f"Failed to get route {route_id}: {e}")
            raise
        except Exception as e:
            print(f"Failed to get route {route_id}: {e}")
            raise e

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
                page_schema_uid = self._generate_uid()
                tab_schema_uid = self._generate_uid()
                tab_schema_name = self._generate_uid()
                
                route_data["schemaUid"] = page_schema_uid
                route_data["enableTabs"] = False
                route_data["enableHeader"] = True
                route_data["displayTitle"] = True
                
                page_schema = values.get("pageSchema", {})
                tab_properties = page_schema.get("properties", {})
                
                ui_schema = {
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
                            "properties": tab_properties
                        }
                    }
                }
                
                await self.post("/uiSchemas:insert", json=ui_schema)
                
                route_data["children"] = [{
                    "type": "tabs",
                    "title": "Unnamed",
                    "schemaUid": tab_schema_uid,
                    "tabSchemaName": tab_schema_name,
                    "hideInMenu": False,
                }]
            
            elif route_type == "link":
                if "href" not in options:
                    route_data.pop("options", None)
            
            elif route_type == "group":
                pass
            
            response = await self.post("/desktopRoutes:create", json=route_data)
            return response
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
            await self.delete(
                "/desktopRoutes:destroy",
                params={"filterByTk": route_id}
            )
        except Exception as e:
            print(f"Failed to delete route {route_id}: {e}")
            raise e

    async def get_ui_schema(self, schema_uid: str) -> Dict[str, Any]:
        try:
            params = {"filterByTk": schema_uid}
            response = await self.get("/uiSchemas:getJsonSchema", params=params)
            return response
        except Exception as e:
            print(f"Failed to get ui schema {schema_uid}: {e}")
            raise e

    async def update_ui_schema(self, schema_uid: str, schema: Dict[str, Any]) -> Dict[str, Any]:
        try:
            schema_data = {
                "x-uid": schema_uid,
                **schema
            }
            response = await self.post("/uiSchemas:update", json=schema_data)
            return response
        except Exception as e:
            print(f"Failed to update ui schema {schema_uid}: {e}")
            raise e
