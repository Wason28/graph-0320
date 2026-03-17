from typing import Any, Dict, List, Optional
from .api_service import ApiService
import json

class CollectionService(ApiService):
    def __init__(self, token: Optional[str] = None):
        super().__init__(token)

    async def fetch_collections(self, project_id: str) -> List[Dict[str, Any]]:
        try:
            params = {
                "filter": json.dumps({
                    "name": {
                        "$like": f"{project_id}_%"
                    }
                })
            }
            response = await self.get("/collections:list", params=params)
            if isinstance(response, dict) and 'data' in response:
                return response['data']
            return response if isinstance(response, list) else []
        except Exception as e:
            print(f"Failed to fetch collections for project {project_id}: {e}")
            raise e

    async def fetch_all_collections(self) -> List[Dict[str, Any]]:
        try:
            response = await self.get("/collections:list")
            if isinstance(response, dict) and 'data' in response:
                return response['data']
            return response if isinstance(response, list) else []
        except Exception as e:
            print(f"Failed to fetch all collections: {e}")
            raise e

    async def fetch_collection_data(self, collection_name: str, params: Optional[Dict] = None) -> List[Dict[str, Any]]:
        try:
            response = await self.get(f"/{collection_name}:list", params=params)
            if isinstance(response, dict) and 'data' in response:
                return response['data']
            return response if isinstance(response, list) else []
        except Exception as e:
            print(f"Failed to fetch data for collection {collection_name}: {e}")
            raise e

    async def create_collection(self, params: Dict[str, Any], project_id: Optional[str] = None) -> Dict[str, Any]:
        legacy_name = params.get('collection_name')
        if legacy_name and not params.get('name'):
            params['name'] = legacy_name
        if project_id:
            base_name = params.get('name', '')
            if base_name and not base_name.startswith(f"{project_id}_"):
                params['name'] = f"{project_id}_{base_name}"
                params['baseName'] = base_name
        return await self.post("/collections:create", json=params)

    async def update_collection(self, collection_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        return await self.post(
            "/collections:update",
            json=params,
            params={"filterByTk": collection_name}
        )

    async def delete_collection(self, collection_name: str) -> None:
        await self.delete(
            "/collections:destroy",
            params={"filterByTk": collection_name}
        )
