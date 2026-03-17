import httpx
import logging
from typing import Any, Optional, Dict
from src.config import config

logger = logging.getLogger("api")

class ApiService:
    def __init__(self, token: Optional[str] = None):
        self.base_url = config.nocobase.BASE_URL
        self.timeout = config.nocobase.TIMEOUT / 1000
        self.token = token
        self.headers = {
            "Content-Type": "application/json",
        }
        if token:
            self.headers["Authorization"] = f"Bearer {token}"
            
    async def request(self, method: str, url: str, params: Optional[Dict] = None, json: Optional[Dict] = None) -> Any:
        logger.debug(f"API request: {method} {url} params={params} json={json}")
        async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
            try:
                response = await client.request(method, url, params=params, json=json, headers=self.headers)
                response.raise_for_status()
                data = response.json()
                logger.debug(f"API response: {response.status_code} {data}")
                return data
            except httpx.HTTPStatusError as e:
                logger.error(f"API request failed with status {e.response.status_code}: {e.response.text}")
                raise
            except Exception as e:
                logger.error(f"API request failed: {e}")
                raise

    async def get(self, url: str, params: Optional[Dict] = None) -> Any:
        return await self.request("GET", url, params=params)

    async def post(self, url: str, json: Optional[Dict] = None, params: Optional[Dict] = None) -> Any:
        return await self.request("POST", url, params=params, json=json)
        
    async def put(self, url: str, json: Optional[Dict] = None, params: Optional[Dict] = None) -> Any:
        return await self.request("PUT", url, params=params, json=json)
        
    async def delete(self, url: str, params: Optional[Dict] = None) -> Any:
        return await self.request("DELETE", url, params=params)
