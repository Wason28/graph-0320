from typing import Any, Dict, List, Optional
from .api_service import ApiService

class FieldService(ApiService):
    def __init__(self, token: Optional[str] = None):
        super().__init__(token)

    async def get_field(self, collection_name: str, field_name: str) -> Dict[str, Any]:
        try:
            response = await self.get(
                f"/collections/{collection_name}/fields:get",
                params={"filterByTk": field_name, "appends": ["reverseField"]},
            )
            if isinstance(response, dict) and "data" in response:
                data = response["data"]
                return data if isinstance(data, dict) else {}
            return response if isinstance(response, dict) else {}
        except Exception as e:
            print(f"Failed to get field {field_name} for collection {collection_name}: {e}")
            raise e

    async def fetch_fields(self, collection_name: str) -> List[Dict[str, Any]]:
        try:
            response = await self.get(f"/collections/{collection_name}/fields:list")
            if isinstance(response, dict) and 'data' in response:
                return response['data']
            return response if isinstance(response, list) else []
        except Exception as e:
            print(f"Failed to fetch fields for collection {collection_name}: {e}")
            raise e

    async def create_field(self, collection_name: str, field_data: Dict[str, Any]) -> Dict[str, Any]:
        return await self.post(f"/collections/{collection_name}/fields:create", json=field_data)

    async def update_field(self, collection_name: str, field_name: str, field_data: Dict[str, Any]) -> Dict[str, Any]:
        return await self.post(
            f"/collections/{collection_name}/fields:update",
            json=field_data,
            params={"filterByTk": field_name},
        )

    async def delete_field(self, collection_name: str, field_name: str) -> Dict[str, Any]:
        # Original code used POST for destroy with filterByTk
        return await self.post(
            f"/collections/{collection_name}/fields:destroy",
            params={"filterByTk": field_name}
        )
