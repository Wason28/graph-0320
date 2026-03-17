from typing import Any, Dict, Optional, Union, List
from .record_service import RecordService
from .api_service import ApiService
import json
import logging

logger = logging.getLogger("project_service")

class ProjectService(RecordService):
    PRIMARY_KEY = "project_id"
    
    def __init__(self, token: Optional[str] = None):
        super().__init__("system_projects", token)

    async def get_by_project_id(self, project_id: Union[str, int]) -> Any:
        try:
            params = {
                "filter": json.dumps({
                    self.PRIMARY_KEY: project_id
                }),
                "pageSize": 1
            }
            data = await self.get(f"/{self.collection_name}:list", params=params)
            
            records = data.get('data') if isinstance(data, dict) and 'data' in data else data
            
            if records and isinstance(records, list) and len(records) > 0:
                return records[0]
            else:
                logger.info(f"project_id {project_id} does not exist")
                return None
        except Exception as e:
            logger.error(f"Failed to get project by project_id {project_id}: {e}")
            raise e

    async def update_by_project_id(self, project_id: Union[str, int], values: Dict[str, Any]) -> Any:
        return await self.post(
            f"/{self.collection_name}:update", 
            json=values,
            params={"filterByTk": project_id, "filterByField": self.PRIMARY_KEY}
        )

    async def delete_by_project_id(self, project_id: Union[str, int]) -> Any:
        result = await self.delete(
            f"/{self.collection_name}:destroy", 
            params={"filterByTk": project_id, "filterByField": self.PRIMARY_KEY}
        )
        return result

    async def get_collections_by_project(self, project_id: str) -> List[Dict[str, Any]]:
        try:
            params = {
                "filter": json.dumps({
                    "name": {
                        "$like": f"{project_id}_%"
                    }
                }),
                "pageSize": 1000
            }
            response = await self.get("/collections:list", params=params)
            if isinstance(response, dict) and 'data' in response:
                return response['data']
            return response if isinstance(response, list) else []
        except Exception as e:
            logger.error(f"Failed to get collections for project {project_id}: {e}")
            return []

    async def delete_collection(self, collection_name: str) -> bool:
        try:
            await self.delete(f"/collections:destroy", params={"filterByTk": collection_name})
            logger.info(f"Deleted collection: {collection_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete collection {collection_name}: {e}")
            return False

    async def get_flows_by_project(self, project_id: str) -> List[Dict[str, Any]]:
        try:
            params = {
                "filter": json.dumps({
                    "key": {
                        "$like": f"{project_id}_%"
                    }
                }),
                "pageSize": 1000
            }
            response = await self.get("/workflows:list", params=params)
            if isinstance(response, dict) and 'data' in response:
                return response['data']
            return response if isinstance(response, list) else []
        except Exception as e:
            logger.error(f"Failed to get flows for project {project_id}: {e}")
            return []

    async def delete_flow(self, flow_id: int) -> bool:
        try:
            await self.delete("/workflows:destroy", params={"filterByTk": flow_id})
            logger.info(f"Deleted flow: {flow_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete flow {flow_id}: {e}")
            return False

    async def get_routes_by_project(self, project_id: str) -> List[Dict[str, Any]]:
        try:
            params = {
                "tree": True,
                "pageSize": 1000
            }
            response = await self.get("/desktopRoutes:list", params=params)
            routes = response['data'] if isinstance(response, dict) and 'data' in response else response if isinstance(response, list) else []
            if not isinstance(routes, list):
                return []
            flattened = self._flatten_routes(routes)
            project_routes: List[Dict[str, Any]] = []
            for route in flattened:
                options = route.get("options")
                if isinstance(options, dict) and options.get("projectId") == project_id:
                    project_routes.append(route)
                    continue
                title = route.get("title")
                if isinstance(title, str) and title.startswith(f"{project_id}_"):
                    project_routes.append(route)
            return project_routes
        except Exception as e:
            logger.error(f"Failed to get routes for project {project_id}: {e}")
            return []

    def _flatten_routes(self, routes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        flat: List[Dict[str, Any]] = []
        stack = list(routes)
        while stack:
            route = stack.pop()
            if not isinstance(route, dict):
                continue
            flat.append(route)
            children = route.get("children")
            if isinstance(children, list):
                stack.extend(children)
        return flat

    async def delete_route(self, route_id: int) -> bool:
        try:
            await self.delete("/desktopRoutes:destroy", params={"filterByTk": route_id})
            logger.info(f"Deleted route: {route_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete route {route_id}: {e}")
            return False

    async def delete_project_cascade(self, project_id: str) -> Dict[str, Any]:
        result = {
            "success": True,
            "project_id": project_id,
            "deleted_collections": [],
            "deleted_flows": [],
            "deleted_routes": [],
            "errors": []
        }
        
        collections = await self.get_collections_by_project(project_id)
        for collection in collections:
            collection_name = collection.get("name")
            if collection_name:
                success = await self.delete_collection(collection_name)
                if success:
                    result["deleted_collections"].append(collection_name)
                else:
                    result["errors"].append(f"Failed to delete collection: {collection_name}")
        
        flows = await self.get_flows_by_project(project_id)
        for flow in flows:
            flow_id = flow.get("id")
            if flow_id:
                success = await self.delete_flow(flow_id)
                if success:
                    result["deleted_flows"].append(flow_id)
                else:
                    result["errors"].append(f"Failed to delete flow: {flow_id}")
        
        routes = await self.get_routes_by_project(project_id)
        for route in routes:
            route_id = route.get("id")
            if route_id:
                success = await self.delete_route(route_id)
                if success:
                    result["deleted_routes"].append(route_id)
                else:
                    result["errors"].append(f"Failed to delete route: {route_id}")
        
        try:
            await self.delete_by_project_id(project_id)
            logger.info(f"Deleted project: {project_id}")
        except Exception as e:
            result["success"] = False
            result["errors"].append(f"Failed to delete project: {str(e)}")
        
        if result["errors"]:
            result["success"] = False
        
        return result
