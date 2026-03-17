from typing import Any, Dict, List, Optional
from .api_service import ApiService
import json

class FlowService(ApiService):
    def __init__(self, token: Optional[str] = None):
        super().__init__(token)

    async def create_flow(self, params: Dict[str, Any], project_id: Optional[str] = None) -> Dict[str, Any]:
        if project_id:
            base_key = params.get('key', '')
            if base_key and not base_key.startswith(f"{project_id}_"):
                params['key'] = f"{project_id}_{base_key}"
            elif not base_key:
                from ..utils.uid_utils import uid
                params['key'] = f"{project_id}_{uid(8)}"
        return await self.post("/workflows:create", json=params)

    async def update_flow(self, flow_id: int, params: Dict[str, Any]) -> Dict[str, Any]:
        return await self.post(
            "/workflows:update",
            json=params,
            params={"filterByTk": flow_id}
        )

    async def get_flows(self, project_id: str, page: int = 1, page_size: int = 50) -> List[Dict[str, Any]]:
        params = {
            "filter": json.dumps({
                "key": {
                    "$like": f"{project_id}_%"
                }
            }),
            "page": page,
            "pageSize": page_size,
            "sort": "-createdAt"
        }
        response = await self.get("/workflows:list", params=params)
        if isinstance(response, dict) and 'data' in response:
            return response['data']
        return response if isinstance(response, list) else []

    async def get_flow(self, flow_id: int) -> Dict[str, Any]:
        params = {
            "filterByTk": flow_id,
            "appends": ["nodes"]
        }
        return await self.get("/workflows:get", params=params)

    async def create_node(self, flow_id: int, params: Dict[str, Any]) -> Dict[str, Any]:
        return await self.post(f"/workflows/{flow_id}/nodes:create", json=params)

    async def update_node(self, flow_id: int, node_id: int, params: Dict[str, Any]) -> Dict[str, Any]:
        return await self.post(
            f"/workflows/{flow_id}/nodes:update",
            json=params,
            params={"filterByTk": node_id}
        )

    async def delete_node(self, flow_id: int, node_id: int) -> None:
        await self.delete(
            f"/workflows/{flow_id}/nodes:destroy",
            params={"filterByTk": node_id}
        )

    async def execute_flow(self, flow_id: int, context: Optional[Dict[str, Any]] = None) -> Any:
        return await self.post(f"/workflows/{flow_id}/execute", json=context or {})

    async def get_flow_executions(self, flow_id: int, limit: int = 10, offset: int = 0) -> List[Dict[str, Any]]:
        params = {"limit": limit, "offset": offset}
        response = await self.get(f"/workflows/{flow_id}/executions:list", params=params)
        if isinstance(response, dict) and 'data' in response:
            return response['data']
        return response if isinstance(response, list) else []

    async def delete_flow(self, flow_id: int) -> None:
        await self.delete(
            "/workflows:destroy",
            params={"filterByTk": flow_id}
        )
