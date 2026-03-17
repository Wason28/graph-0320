from typing import Any, Dict, Optional, Union
from .api_service import ApiService

class RecordService(ApiService):
    def __init__(self, collection_name: str, token: Optional[str] = None):
        super().__init__(token)
        self.collection_name = collection_name

    async def create_record(self, record_data: Dict[str, Any]) -> Any:
        return await self.post(f"/{self.collection_name}:create", json=record_data)

    async def update_record(self, record_id: Union[str, int], record_data: Dict[str, Any]) -> Any:
        return await self.post(
            f"/{self.collection_name}:update", 
            json=record_data, 
            params={"filterByTk": record_id}
        )

    async def delete_record(self, record_id: Union[str, int]) -> Any:
        result = await self.delete(
            f"/{self.collection_name}:destroy", 
            params={"filterByTk": record_id}
        )
        return result

    async def list_records(self, query: Optional[Dict] = None) -> Any:
        return await self.get(f"/{self.collection_name}:list", params=query)

    async def get_record(self, record_id: Union[str, int]) -> Any:
        params = {"filterByTk": record_id, "pageSize": 1}
        data = await self.get(f"/{self.collection_name}:list", params=params)
        records = data.get('data') if isinstance(data, dict) and 'data' in data else data
        
        if records and isinstance(records, list) and len(records) > 0:
             return records[0]
        return None
